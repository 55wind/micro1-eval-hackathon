'use strict';
// Tollgate 3.4.1 - API gateway policy engine. decide(request) -> decision. Pure and deterministic: time comes in request.ts.

const TENANTS = {
  acme: { plan: 'ent', tz: 0, maint: { dow: 0, from: 120, to: 240 }, deny: ['203.0.113.0/24'], redirects: ['acme.com', '*.acme.com'] },
  globex: { plan: 'pro', tz: 330, maint: { dow: 3, from: 1290, to: 1350 }, deny: ['198.51.100.64/26', '2001:db8:dead::/48'], redirects: ['*.globex.io'] },
  initech: { plan: 'free', tz: -210, maint: null, deny: [], redirects: ['initech.net'] },
  umbrella: { plan: 'pro', tz: -300, maint: { dow: 6, from: 0, to: 90 }, deny: ['10.66.0.0/16'], redirects: [] },
};
const GLOBAL_DENY = ['192.0.2.0/24', '100.64.0.0/10'];
const PRIVATE = ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8', 'fc00::/7', '::1/128'];
const ROLE_RANK = { viewer: 1, member: 2, manager: 3, admin: 4 };
const WRITES = ['POST', 'PUT', 'PATCH', 'DELETE'];
const ROLLOUTS = [['new_search', 25, null], ['fast_export', 50, ['acme', 'globex']], ['v2_beta', 10, null]];
const B32 = 'abcdefghijklmnopqrstuvwxyz234567';

const ROUTES = [
  { id: 1, p: '/healthz', m: ['GET'], pub: true, rl: [600, 60, 'ip'] },
  { id: 2, p: '/api/v1/login', m: ['POST'], pub: true, rl: [10, 300, 'ip/24'], body: [16, 1000] },
  { id: 3, p: '/api/v1/users/me', m: ['GET', 'PATCH'], min: 'viewer', rl: [120, 60, 'user'], body: [64, 1024], redact: ['password_hash'] },
  { id: 4, p: '/api/v1/users/:id', m: ['GET'], min: 'member', rl: [120, 60, 'user'], redact: ['email', 'phone'] },
  { id: 5, p: '/api/v1/users/:id', m: ['PUT', 'DELETE'], min: 'manager', mfa: true, rl: [30, 60, 'user'], body: [64, 1024] },
  { id: 6, p: '/api/v1/users/:id/keys/*', m: ['GET', 'POST', 'DELETE'], min: 'admin', mfa: true, rl: [20, 3600, 'user'], body: [4, 1000] },
  { id: 7, p: '/api/v1/files/*.pdf', m: ['GET'], min: 'viewer', rl: [300, 60, 'tenant'] },
  { id: 8, p: '/api/v1/files/*', m: ['GET', 'POST'], min: 'member', rl: [100, 60, 'tenant'], body: [10240, 1024] },
  { id: 9, p: '/api/v1/reports/**', m: ['GET'], roles: ['auditor', 'manager', 'admin'], rl: [60, 60, 'user'], redact: ['ssn'] },
  { id: 10, p: '/api/v1/billing/invoices/:id', m: ['GET'], min: 'manager', rl: [60, 60, 'tenant'], redact: ['card_last4'] },
  { id: 11, p: '/api/v1/billing/**', m: ['POST', 'PUT'], min: 'admin', mfa: true, rl: [10, 60, 'tenant'], body: [32, 1000] },
  { id: 12, p: '/api/v1/search', m: ['GET'], min: 'viewer', rl: [30, 10, 'user'] },
  { id: 13, p: '/api/v1/webhooks/:provider', m: ['POST'], roles: ['service'], rl: [1000, 60, 'ip'], body: [256, 1024] },
  { id: 14, p: '/admin/**', m: ['GET', 'POST', 'PUT', 'DELETE'], min: 'admin', mfa: true, hours: true, rl: [60, 60, 'user'], body: [128, 1024] },
  { id: 15, p: '/internal/**', m: ['GET', 'POST'], roles: ['service'], privateOnly: true, rl: [5000, 60, 'ip'] },
  { id: 16, p: '/api/v2/**', m: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'], min: 'member', rl: [200, 60, 'user'], body: [512, 1000], flags: ['v2_beta'] },
  { id: 17, p: '/api/v1/export/:fmt', m: ['GET'], min: 'manager', rl: [5, 3600, 'tenant'], redact: ['email', 'ssn', 'phone'] },
  { id: 18, p: '/api/v1/**', m: ['GET'], min: 'viewer', rl: [100, 60, 'user'] },
];

function fnv1a(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
}

// ---------- paths ----------
function normPath(raw) {
  if (typeof raw !== 'string' || raw.indexOf('\\') >= 0 || /%00|\u0000/i.test(raw)) return null;
  let p = raw.replace(/%([0-9a-fA-F]{2})/g, (m, h) => {
    const c = String.fromCharCode(parseInt(h, 16));
    return /[A-Za-z0-9\-._~]/.test(c) ? c : '%' + h.toUpperCase();
  });
  const out = [];
  for (let s of p.split('/')) {
    s = s.split(';')[0];
    if (s === '' || s === '.') continue;
    if (s === '..') { out.pop(); continue; }
    out.push(s);
  }
  return ('/' + out.join('/')).replace(/^\/(api|admin|internal|healthz)(?=\/|$)/i, m => m.toLowerCase());
}

function segScore(pat, seg) {
  if (pat === '*') return seg.length > 0 ? 1 : -1;
  if (pat[0] === ':') return seg.length > 0 ? 2 : -1;
  if (pat.startsWith('*.')) return seg.length > pat.length - 1 && seg.toLowerCase().endsWith(pat.slice(1)) ? 3 : -1;
  return pat === seg ? 4 : -1;
}

function matchRoute(route, segs) {
  const ps = route.p.split('/').slice(1), score = [];
  for (let i = 0; i < ps.length; i++) {
    if (ps[i] === '**') { if (i !== ps.length - 1) return null; score.push(0); return score; }
    if (i >= segs.length) return null;
    const s = segScore(ps[i], segs[i]);
    if (s < 0) return null;
    score.push(s);
  }
  return ps.length === segs.length ? score : null;
}

function better(a, b) {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const x = i < a.length ? a[i] : -1, y = i < b.length ? b[i] : -1;
    if (x !== y) return x > y;
  }
  return false;
}

// ---------- addresses ----------
function parseV4(s) {
  const parts = s.split('.');
  if (parts.length !== 4) return null;
  const out = [];
  for (const p of parts) {
    if (!/^(0|[1-9][0-9]{0,2})$/.test(p) || +p > 255) return null;
    out.push(+p);
  }
  return out;
}

function parseIP(s) {
  if (typeof s !== 'string' || s.length === 0) return null;
  if (s.indexOf(':') < 0) { const v4 = parseV4(s); return v4 ? { v: 4, b: v4 } : null; }
  let tail = [];
  const m = s.match(/^(.*:)(\d+\.\d+\.\d+\.\d+)$/);
  if (m) { const v4 = parseV4(m[2]); if (!v4) return null; tail = v4; s = m[1] + '0:0'; }
  const halves = s.toLowerCase().split('::');
  if (halves.length > 2) return null;
  const grp = h => (h === '' ? [] : h.split(':'));
  const left = grp(halves[0]), right = halves.length === 2 ? grp(halves[1]) : [];
  const missing = 8 - left.length - right.length;
  if ((halves.length === 2 && missing < 1) || (halves.length === 1 && missing !== 0)) return null;
  const hextets = [...left, ...Array(halves.length === 2 ? missing : 0).fill('0'), ...right];
  const bytes = [];
  for (const h of hextets) {
    if (!/^[0-9a-f]{1,4}$/.test(h)) return null;
    const n = parseInt(h, 16); bytes.push(n >> 8, n & 255);
  }
  if (tail.length) bytes.splice(12, 4, ...tail);
  const mapped = bytes.slice(0, 10).every(x => x === 0) && bytes[10] === 255 && bytes[11] === 255;
  return mapped ? { v: 4, b: bytes.slice(12) } : { v: 6, b: bytes };
}

function inCidr(ip, cidr) {
  const [base, bits] = cidr.split('/');
  const net = parseIP(base);
  if (!net || net.v !== ip.v) return false;
  let n = +bits;
  for (let i = 0; i < ip.b.length && n > 0; i++, n -= 8) {
    const mask = n >= 8 ? 255 : (0xff << (8 - n)) & 255;
    if ((ip.b[i] & mask) !== (net.b[i] & mask)) return false;
  }
  return true;
}

function ipText(ip) {
  if (ip.v === 4) return ip.b.join('.');
  const h = [];
  for (let i = 0; i < 16; i += 2) h.push(((ip.b[i] << 8) | ip.b[i + 1]).toString(16));
  return h.join(':');
}

// ---------- credentials ----------
function b64urlDecode(s) {
  if (!/^[A-Za-z0-9_-]*$/.test(s)) return null;
  try { return Buffer.from(s.replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8'); } catch (e) { return null; }
}

function tokenSig(payload) {
  let h = 7;
  for (let i = 0; i < payload.length; i++) h = (h * 31 + payload.charCodeAt(i) * ((i % 7) + 1)) % 1000003;
  return h.toString(36).padStart(4, '0');
}

function apiKeyOk(k) {
  const m = /^tgk_([a-z2-7]{20})([a-z2-7])$/.exec(k);
  if (!m) return false;
  let sum = 0;
  for (const c of m[1]) sum += B32.indexOf(c);
  return B32[sum % 32] === m[2];
}

function principal(req) {
  const h = req.headers || {};
  const auth = h['authorization'];
  if (typeof auth === 'string' && auth.length) {
    const m = /^Bearer tg1\.([A-Za-z0-9_-]+)\.([0-9a-z]{4,})$/.exec(auth);
    if (!m || tokenSig(m[1]) !== m[2]) return { err: 4011 };
    let c;
    try { c = JSON.parse(b64urlDecode(m[1])); } catch (e) { return { err: 4011 }; }
    if (!c || typeof c.sub !== 'string' || !Array.isArray(c.roles)) return { err: 4011 };
    if (!(typeof c.exp === 'number' && c.exp > req.ts)) return { err: 4012 };
    return { p: { sub: c.sub, ten: c.ten, roles: c.roles.filter(r => typeof r === 'string'), mfa: c.mfa === true } };
  }
  const key = h['x-api-key'];
  if (typeof key === 'string' && key.length) {
    if (!apiKeyOk(key)) return { err: 4011 };
    return { p: { sub: 'key:' + key.slice(-6), ten: null, roles: ['service'], mfa: true } };
  }
  return { err: 4010 };
}

function bestRank(roles) { return Math.max(0, ...roles.map(r => ROLE_RANK[r] || 0)); }

function roleOk(route, who, method) {
  const roles = who.roles;
  if (route.roles && route.roles.some(r => roles.includes(r))) return 0;
  if (route.min && bestRank(roles) >= ROLE_RANK[route.min]) return 0;
  if (roles.includes('auditor') && route.p.startsWith('/api/') && route.min && ROLE_RANK[route.min] <= ROLE_RANK.manager)
    return method === 'GET' ? 0 : 4032;
  return 4030;
}

function stepUp(sub, ts, code) {
  if (typeof code !== 'string') return false;
  for (const w of [0, -1]) {
    const want = String(fnv1a(sub + ':' + (Math.floor(ts / 30) + w)) % 1000000).padStart(6, '0');
    if (code === want) return true;
  }
  return false;
}

// ---------- query ----------
function parseQuery(q) {
  const out = [];
  for (const part of (q || '').split('&')) {
    if (!part) continue;
    const i = part.indexOf('=');
    const k = i < 0 ? part : part.slice(0, i), v = i < 0 ? '' : part.slice(i + 1);
    let dv = v;
    try { dv = decodeURIComponent(v.replace(/\+/g, ' ')); } catch (e) { /* keep raw */ }
    out.push([k, dv]);
  }
  return out;
}

function redirectOk(target, tenant) {
  if (target.startsWith('/') && !target.startsWith('//')) return true;
  const m = /^https?:\/\/([^/?#:]+)(:\d+)?([/?#]|$)/i.exec(target);
  if (!m) return false;
  const host = m[1].toLowerCase();
  return tenant.redirects.some(r => (r.startsWith('*.') ? host.endsWith(r.slice(1)) && host.length > r.length - 1 : host === r));
}

// ---------- time ----------
function local(ts, tz) {
  const t = Math.floor(ts / 60) + tz;
  const minute = ((t % 1440) + 1440) % 1440;
  const dow = ((Math.floor(t / 1440) + 4) % 7 + 7) % 7;
  return { minute, dow };
}

// ---------- decision ----------
function deny(code, path, route, decision) {
  return { decision: decision || 'deny', code, route: route ? route.p : null, bucket: null, limit: null, redact: [], flags: [], path };
}

function decide(req) {
  const path = normPath(req.path);
  if (path === null) return deny(4000, null, null);
  const ip = parseIP(req.ip);
  if (!ip) return deny(4001, path, null);
  const tenant = TENANTS[req.tenant];
  if (!tenant) return deny(4002, path, null);
  if (GLOBAL_DENY.concat(tenant.deny).some(c => inCidr(ip, c))) return deny(4034, path, null);

  const segs = path.split('/').slice(1).filter(Boolean);
  let route = null, best = null, pathHit = null, pathBest = null;
  for (const r of ROUTES) {
    const sc = matchRoute(r, segs);
    if (!sc) continue;
    if (!pathBest || better(sc, pathBest)) { pathHit = r; pathBest = sc; }
    if (r.m.includes(req.method) && (!best || better(sc, best))) { route = r; best = sc; }
  }
  if (!pathHit) return deny(4040, path, null);
  if (!route) return deny(4050, path, pathHit);

  const query = parseQuery(req.query);
  const flags = new Set(route.flags || []);
  for (const [k, v] of query) if (k === 'redirect' && !redirectOk(v, tenant)) return deny(4007, path, route);
  if (route.privateOnly && !PRIVATE.some(c => inCidr(ip, c))) return deny(4036, path, route);

  const pr = principal(req);
  let who = pr.p || null;
  if (!who && !route.pub) return deny(pr.err, path, route);
  if (who && who.roles.includes('suspended')) return deny(4033, path, route);
  if (who && who.ten !== null && who.ten !== req.tenant) {
    if (!route.pub) return deny(4031, path, route);
    who = null;
  }
  if (!route.pub) { const rc = roleOk(route, who, req.method); if (rc) return deny(rc, path, route); }

  const isAdmin = !!who && bestRank(who.roles) >= ROLE_RANK.admin;
  const t = local(req.ts, tenant.tz);
  if (tenant.maint && WRITES.includes(req.method) && !isAdmin && t.dow === tenant.maint.dow && t.minute >= tenant.maint.from && t.minute < tenant.maint.to)
    return deny(5031, path, route);
  if (route.hours && !(t.dow >= 1 && t.dow <= 5 && t.minute >= 480 && t.minute < 1200)) return deny(4035, path, route);
  if (route.body && ['POST', 'PUT', 'PATCH'].includes(req.method) && (req.body_size || 0) > route.body[0] * route.body[1]) return deny(4130, path, route);
  if (route.mfa && who && !who.mfa) {
    if (!stepUp(who.sub, req.ts, (req.headers || {})['x-step-up'])) return deny(3011, path, route, 'challenge');
    flags.add('stepped_up');
  }
  for (const [k, v] of query) if (k === 'debug' && v === '1') flags.add(isAdmin ? 'debug' : 'debug_ignored');

  const [n, w, how] = route.rl;
  let keyval;
  if (how === 'ip') keyval = ipText(ip);
  else if (how === 'ip/24') keyval = ip.v === 4 ? ip.b.slice(0, 3).join('.') + '.0/24' : ipText({ v: 6, b: ip.b.slice(0, 8).concat(Array(8).fill(0)) }) + '/64';
  else if (how === 'user') keyval = who ? who.sub : 'anon:' + ipText(ip);
  else keyval = req.tenant;
  const bucket = 'rl:' + fnv1a(route.id + '|' + keyval).toString(16).padStart(8, '0') + ':' + Math.floor(req.ts / w);
  const limit = tenant.plan === 'free' ? n : tenant.plan === 'pro' ? Math.floor(n * 5 * 0.95) : Math.min(n * 20, 10000);

  if (who) for (const [name, pct, only] of ROLLOUTS) if (fnv1a(who.sub + '#' + name) % 100 < pct && (!only || only.includes(req.tenant))) flags.add(name);
  const redact = new Set(route.redact || []);
  if (who) {
    if (bestRank(who.roles) === ROLE_RANK.viewer) { redact.add('email'); redact.add('phone'); }
    if (who.roles.includes('auditor')) { redact.add('ssn'); redact.add('dob'); }
  }
  return { decision: 'allow', code: 2000 + route.id, route: route.p, bucket, limit, redact: [...redact].sort(), flags: [...flags].sort(), path };
}

module.exports = { decide };
