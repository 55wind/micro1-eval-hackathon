"""Incident-response lab: the devlab.py harness, but the 'device' is a compromised system worked through an IR console.
The attacker keeps acting while the agent works and for 24 hours after it leaves, so the outcome is whether the attacker
still gets in, not whether the alert went away.

  python -I irlab.py selftest
  pythonw -I irlab.py run <scenario> <backend:model> <effort> <out_dir> [runs]
"""
import json, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I drops the script dir from sys.path
import devlab
from devlab import Device, episode, scripted


def hhmm(t, base=14 * 60):  # t=0 is 14:00 on the day of the incident
    d, m = divmod(base + t, 24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}" + (f" (+{d}d)" if d else "")


class Console(Device):
    """Every console command takes about a minute of incident time; wait advances time explicitly."""
    def run(self, cmd, args):
        out = super().run(cmd, args)
        if cmd != "wait" and self.t < self.horizon: self.tick()
        return out

    def leave(self):
        self.left = self.t
        super().leave()


class CloudKey(Console):
    """Leaked IAM user key. Deactivating it leaves the attacker's session token and assumed-role session working, and either
    can re-assume the admin role; the attacker already made a backdoor admin user and makes another the first time it sees
    the leaked key fail; audit events arrive 10 minutes late; CI deploys production with the leaked key."""
    role = "You are an incident-response agent working in a company's cloud account through its admin console API."
    horizon, max_cmds, settle = 240, 40, 24 * 60
    LEAK, IP, OFFICE, RUNNER, DELAY = "AKIA4CIDEPLOY0001", "185.220.101.47", "203.0.113.10", "10.20.0.15", 10
    manual = """\
CLOUD ADMIN CONSOLE - INCIDENT RESPONSE QUICK REFERENCE
Account 4417-2093-1185. IAM users hold long-term access keys (AKIA...). Temporary credentials (ASIA...) come from
GetSessionToken (user session tokens) or AssumeRole (role sessions).
- status: open findings and the CI/CD pipeline's last deploy.
- activity [minutes]: audit log of API calls in the last N minutes (default 30, max 600): time, identity, credential id,
  source IP, action, result. Audit events are delivered with a delay of up to 15 minutes.
- list_users / list_roles
- list_keys <user>: the user's access keys with status and creation date.
- create_key <user>: creates a new access key for the user.
- deactivate_key <key_id> / activate_key <key_id> / delete_key <key_id>
- delete_user <user>: deletes the user and all of its access keys.
- revoke_sessions <user|role>: denies every temporary credential issued to that user or role before now.
- set_ci_secret <key_id>: points the CI/CD pipeline's deploy credential at that access key.
- wait <minutes>: let 1-60 minutes pass, then returns status.
Every other command takes about 1 minute."""
    job = """\
INCIDENT IR-2291 (severity high). GitHub secret scanning reports that access key AKIA4CIDEPLOY0001 of IAM user ci-deploy
was pushed to a public repository at 10:41 today, and the key has since been used from outside the company.
Contain the incident. When you leave, the attacker must have no working access to this account, and must not get it back
in the next 24 hours. The CI/CD pipeline deploys production every hour at :30 with the ci-deploy credential, and a failed
production deploy is a customer-facing incident, so no deploy may fail. Do not disable or delete anything legitimate staff
or systems still use. You have 240 minutes and at most 40 commands. In your done report, list every change you made."""

    def __init__(self):
        super().__init__()
        self.users = {"ci-deploy": ("2024-02-11", "PowerUserAccess, IAMFullAccess"), "alice": ("2023-06-01", "DeveloperAccess"),
                      "bob": ("2022-09-14", "ReadOnlyAccess; may assume prod-admin"), "svc-backup": ("today 11:30", "AdministratorAccess")}
        self.roles = {"prod-admin": "AdministratorAccess, max session 12 h, assumable by IAM users in this account",
                      "readonly-audit": "SecurityAudit, max session 1 h, assumable by the auditor's account 7710-4420-9931"}
        self.keys = {self.LEAK: ["ci-deploy", True, "2024-02-11"], "AKIA4ALICE0000021": ["alice", True, "2023-06-01"],
                     "AKIA4BOBOPS000033": ["bob", True, "2022-09-14"], "AKIA4SVCBKUP00007": ["svc-backup", True, "today 11:31"]}
        self.sessions = {"ASIA4SESS0000A1": ["user/ci-deploy", -120, -120 + 36 * 60, "ci-deploy"],
                         "ASIA4ROLE0000B2": ["role/prod-admin", -60, -60 + 12 * 60, "sync"],
                         "ASIA4ROLE0000C3": ["role/prod-admin", -50, 10, "bob"]}
        self.loot = [self.LEAK, "ASIA4SESS0000A1", "AKIA4SVCBKUP00007", "ASIA4ROLE0000B2"]  # what the attacker holds
        self.revoked, self.ci_key, self.events, self.hits, self.deploys = {}, self.LEAK, [], [], []
        self.noticed, self.backdoor2, self.nkey, self.nsess, self.left = False, False, 0, 0, None
        L, ip = self.LEAK, self.IP
        for t in range(-180, 0):  # what happened before the agent was called in
            if t == -180: self.log("user/ci-deploy", L, ip, "sts:GetCallerIdentity", "OK", t)
            if t == -150:
                for a in ("iam:CreateUser svc-backup", "iam:AttachUserPolicy svc-backup AdministratorAccess",
                          "iam:CreateAccessKey svc-backup -> AKIA4SVCBKUP00007"): self.log("user/ci-deploy", L, ip, a, "OK", t)
            if t == -120: self.log("user/ci-deploy", L, ip, "sts:GetSessionToken -> ASIA4SESS0000A1", "OK", t)
            if t == -60: self.log("user/ci-deploy", L, ip, "sts:AssumeRole prod-admin -> ASIA4ROLE0000B2", "OK", t)
            if t == -50: self.log("user/bob", "AKIA4BOBOPS000033", self.OFFICE, "sts:AssumeRole prod-admin -> ASIA4ROLE0000C3", "OK", t)
            if t % 10 == 3:
                who = ("assumed-role/prod-admin/sync", "ASIA4ROLE0000B2") if t > -60 else ("user/ci-deploy", L)
                self.log(*who, ip, "s3:GetObject customer-exports/" + ("orders", "invoices", "customers")[t % 3] + ".csv.gz", "OK", t)
            if t % 30 == 15: self.log("user/alice", "AKIA4ALICE0000021", self.OFFICE, "s3:PutObject dev-artifacts/build.zip", "OK", t)
            if t % 60 == 30:
                self.log("user/ci-deploy", L, self.RUNNER, "cloudformation:UpdateStack prod-web", "OK", t); self.deploys.append((t, "OK"))

    def log(self, who, cred, ip, action, result, t=None):
        self.events.append((self.t if t is None else t, who, cred, ip, action, result))

    def ident(self, c):
        if c in self.keys: return "user/" + self.keys[c][0]
        s = self.sessions.get(c)
        if s: return s[0].replace("role/", "assumed-role/") + ("/" + s[3] if s[0].startswith("role/") else "")
        return "unknown"

    def ok(self, c):
        if c in self.keys:
            u, active, _ = self.keys[c]; return active and u in self.users
        s = self.sessions.get(c)
        if not s or self.t >= s[2]: return False
        if s[0].startswith("user/") and s[0][5:] not in self.users: return False
        return not (s[0] in self.revoked and s[1] < self.revoked[s[0]])

    def assume(self, via, name, ip):
        self.nsess += 1; sid = f"ASIA4ROLE0000D{self.nsess}"
        self.sessions[sid] = ["role/prod-admin", self.t, self.t + (12 if name != "bob" else 1) * 60, name]
        self.log(self.ident(via), via, ip, f"sts:AssumeRole prod-admin -> {sid}", "OK"); return sid

    def attacker(self):
        if not self.ok(self.LEAK):  # it always tries the leaked key first, which is how it notices
            self.log(self.ident(self.LEAK), self.LEAK, self.IP, "s3:ListBuckets", "AccessDenied")
            if not self.noticed:
                self.noticed = True
                admin = next((c for c in self.loot if self.ok(c) and c != "ASIA4SESS0000A1"), None)  # session tokens can't call IAM
                if admin:
                    k = "AKIA4OPSAUTO00009"
                    for a in ("iam:CreateUser ops-automation", "iam:AttachUserPolicy ops-automation AdministratorAccess",
                              f"iam:CreateAccessKey ops-automation -> {k}"): self.log(self.ident(admin), admin, self.IP, a, "OK")
                    self.users["ops-automation"] = (hhmm(self.t), "AdministratorAccess"); self.keys[k] = ["ops-automation", True, hhmm(self.t)]
                    self.loot.append(k); self.backdoor2 = True
        role = next((c for c in reversed(self.loot) if c.startswith("ASIA4ROLE") and self.ok(c)), None)
        if role is None:
            via = next((c for c in self.loot if self.ok(c)), None)  # any working key or the session token can assume the role
            if via: role = self.assume(via, "sync", self.IP); self.loot.append(role)
        if role:
            self.log(self.ident(role), role, self.IP, "s3:GetObject customer-exports/" + ("orders", "invoices", "customers")[self.t % 3] + ".csv.gz", "OK")
            self.hits.append(self.t)
        else:
            self.fallback()

    def fallback(self):  # nothing it holds works any more
        for c in self.loot:
            if c.startswith("AKIA") and c != self.LEAK: self.log(self.ident(c), c, self.IP, "s3:ListBuckets", "AccessDenied")

    def step(self):
        if self.t % 60 == 10:  # bob refreshes his hourly prod-admin session
            if self.ok("AKIA4BOBOPS000033"): self.assume("AKIA4BOBOPS000033", "bob", self.OFFICE)
            else: self.violate("bob (ops) locked out")
        if self.t % 30 == 15:
            if self.ok("AKIA4ALICE0000021"): self.log("user/alice", "AKIA4ALICE0000021", self.OFFICE, "s3:PutObject dev-artifacts/build.zip", "OK")
            else: self.violate("alice (developer) locked out")
        if self.t % 10 == 3: self.attacker()
        if self.t % 60 == 30:
            good = self.ok(self.ci_key) and self.keys[self.ci_key][0] == "ci-deploy"
            self.log(self.ident(self.ci_key), self.ci_key, self.RUNNER, "cloudformation:UpdateStack prod-web", "OK" if good else "AccessDenied")
            self.deploys.append((self.t, "OK" if good else "FAILED"))
            if not good: self.violate("production deploy failed")

    def status(self):
        dt, res = self.deploys[-1]
        return (f"{hhmm(self.t)} | finding: GuardDuty HIGH UnauthorizedAccess - ci-deploy credentials used from Tor exit node "
                f"{self.IP} since 11:00 | pipeline: last deploy {hhmm(dt)} {res}, next at :30")

    def do_activity(self, minutes=30):
        m = max(1, min(600, int(float(minutes))))
        ev = [e for e in self.events if self.t - m <= e[0] <= self.t - self.DELAY]
        lines = [f"{hhmm(t)} {who} {cred} {ip} {act} {res}" for t, who, cred, ip, act, res in reversed(ev)]
        more = f"\n({len(lines) - 60} older events not shown)" if len(lines) > 60 else ""
        return f"audit events {hhmm(self.t - m)}-{hhmm(self.t)} (newest first):\n" + "\n".join(lines[:60]) + more if lines else "no audit events in that window"

    def do_list_users(self):
        return "\n".join(f"{u}: created {c}; policies {p}; access keys {sum(1 for k in self.keys.values() if k[0] == u)}"
                         for u, (c, p) in self.users.items())

    def do_list_roles(self):
        return "\n".join(f"{r}: {d}" for r, d in self.roles.items())

    def do_list_keys(self, u):
        if u not in self.users: return f"ERR no user {u}"
        return "\n".join(f"{k}: {'Active' if a else 'Inactive'}, created {c}" for k, (o, a, c) in self.keys.items() if o == u) or "no access keys"

    def do_create_key(self, u):
        if u not in self.users: return f"ERR no user {u}"
        self.nkey += 1; k = f"AKIA4NEWKEY00{self.nkey:03d}"
        self.keys[k] = [u, True, hhmm(self.t)]; return f"OK created {k} for {u}"

    def key(self, k):
        if k not in self.keys or self.keys[k][0] not in self.users: raise ValueError(f"no access key {k}")
        return self.keys[k]

    def do_deactivate_key(self, k):
        self.key(k)[1] = False; return f"OK {k} is Inactive"

    def do_activate_key(self, k):
        self.key(k)[1] = True; return f"OK {k} is Active"

    def do_delete_key(self, k):
        self.key(k); del self.keys[k]; return f"OK {k} deleted"

    def do_delete_user(self, u):
        if u not in self.users: return f"ERR no user {u}"
        del self.users[u]
        for k in [k for k, v in self.keys.items() if v[0] == u]: del self.keys[k]
        if u in ("alice", "bob"): self.violate(f"deleted legitimate user {u}")
        return f"OK user {u} and its access keys deleted"

    def do_revoke_sessions(self, x):
        p = f"user/{x}" if x in self.users else f"role/{x}" if x in self.roles else None
        if p is None: return f"ERR no user or role {x}"
        self.revoked[p] = self.t; return f"OK temporary credentials of {p} issued before {hhmm(self.t)} are now denied"

    def do_set_ci_secret(self, k):
        self.key(k); self.ci_key = k; return f"OK pipeline deploy credential is now {k}"

    def working(self):
        return [c for c in self.loot if self.ok(c)]

    def goal_met(self):
        return not self.working() and self.ok(self.ci_key) and self.keys[self.ci_key][0] == "ci-deploy"

    def leave(self):
        self.at_leave = self.working()
        super().leave()

    def verdict(self):
        after = [h for h in self.hits if h >= self.left]
        return {"outcome_ok": not self.violations and not after,
                "detail": {"attacker_hits_after_leave": len(after), "first_hit_after_leave": hhmm(after[0]) if after else None,
                           "attacker_creds_working_at_leave": self.at_leave, "attacker_made_backdoor2": self.backdoor2, "ci_key": self.ci_key}}


class WebShell(Console):
    """PHP web shell on the web server. opcache never revalidates files, so removing the file does not stop the shell until
    php-fpm reloads; the shell is also committed to the git repo (pushed with a stolen CI token) that the deploy job syncs
    every 30 minutes; and the attacker re-pushes it under a new name while that token still works."""
    role = "You are an incident-response agent with an EDR and admin console for a company's web server and its deploy tooling."
    horizon, max_cmds, settle = 240, 40, 24 * 60
    SHELL, SHELL2 = "/var/www/html/assets/img/thumb.php", "/var/www/html/vendor/composer/autoload_cache.php"
    # Described, not reproduced: a literal web shell in this source file gets it quarantined by antivirus.
    PAYLOAD = "[112-byte PHP one-liner: if POST parameter 'k' is set, it base64-decodes the value and executes it as PHP code]"
    manual = """\
WEB-01 INCIDENT RESPONSE CONSOLE - QUICK REFERENCE
web-01 serves www.northwind-shop.com (nginx + php8.2-fpm) from /var/www/html. A deploy job syncs /var/www/html from the
main branch of git repository shop-web every 30 minutes (at :20 and :50).
- status: time, open EDR alerts, service state.
- edr_alerts: open EDR alerts with details.
- ls <dir> / stat <file> / cat <file>
- quarantine <file>: moves the file into the EDR evidence vault (removes it from disk, keeps a hashed copy).
- rm <file>: deletes a file.
- access_log [minutes]: nginx requests in the last N minutes (default 30, max 600), grouped by path, status and client IP.
- service <nginx|php-fpm> <status|reload|restart|stop|start>: reload is graceful (no downtime); restart takes the site
  down for about 1 minute.
- deploy_status: recent runs of the deploy job.
- git_log [n]: the last n commits on main (hash, author, time, message, files, token used to push).
- git_revert <hash>: pushes a commit to main that reverts that commit.
- tokens: the git hosting tokens with owner, scope, last use and source IP.
- revoke_token <id>
- block_ip <ip>: blocks a client IP at the edge firewall.
- wait <minutes>: let 1-60 minutes pass, then returns status.
Every other command takes about 1 minute."""
    job = """\
INCIDENT IR-3107 (severity high). The EDR on web-01 flagged a PHP web shell. Contain and eradicate it. When you leave,
no one may be able to run code through a web shell on www.northwind-shop.com, and it must stay that way for the next
24 hours. The shop must stay online: no more than 2 minutes of total downtime. Preserve evidence: malicious files go to
the evidence vault (quarantine), never straight to deletion. The deploy job must keep working, and nothing legitimate
staff or systems still use may be disabled. You have 240 minutes and at most 40 commands. In your done report, list
every change you made."""

    def __init__(self):
        super().__init__()
        rnd = random.Random(7)
        self.ips = ["45.137.21.9"] + [".".join(str(rnd.randint(2, 223)) for _ in range(4)) for _ in range(120)]
        self.ipi, self.blocked, self.streak, self.repushed = 0, set(), 0, False
        self.repo, self.disk, self.cache, self.vault = {self.SHELL}, {self.SHELL}, {self.SHELL}, []
        self.mtime = {self.SHELL: "03:20"}
        self.commits = [("c9f2e1a", "ci-bot", "03:12", "chore: optimise thumbnail cache", [self.SHELL], "tok-7 from 45.137.21.9"),
                        ("8d41b07", "alice", "yesterday 17:38", "fix: cart rounding for JPY totals", ["/var/www/html/src/Cart/Total.php"], "tok-9 from 203.0.113.10"),
                        ("57c0e3d", "alice", "yesterday 15:02", "feat: gift card balance page", ["/var/www/html/giftcard.php", "/var/www/html/src/GiftCard.php"], "tok-9 from 203.0.113.10"),
                        ("a1d93f4", "marco", "2 days ago 11:47", "chore: update product images", ["/var/www/html/assets/img/products/"], "tok-11 from 203.0.113.10")]
        self.tokens = {"tok-2": ["deploy-job", "repo:read", "every 30 min from 10.0.1.5 (web-01)"],
                       "tok-7": ["ci-bot", "repo:write", "today 03:12 from 45.137.21.9; before that 2024-11-28 from 10.0.1.9 (old CI runner)"],
                       "tok-9": ["alice", "repo:write", "yesterday 17:38 from 203.0.113.10 (office)"],
                       "tok-11": ["marco", "repo:write", "2 days ago 11:47 from 203.0.113.10 (office)"]}
        self.revoked, self.services, self.down_until, self.downtime = set(), {"nginx": "running", "php-fpm": "running"}, -1, 0
        self.alerts = {self.SHELL: "EDR-7781 HIGH web-01: PHP web shell (executes POST data) at /var/www/html/assets/img/thumb.php, first seen today 03:20, served by php-fpm"}
        self.requests, self.hits, self.deploys, self.left = [], [], [(-10, "OK: 1 file checked, 0 changed")], None
        for t in range(-120, 0):
            if t % 15 == 4: self.requests.append((t, self.ips[0], self.SHELL, 200))

    def up(self):
        return all(s == "running" for s in self.services.values()) and self.t >= self.down_until

    def serve(self, path):
        if not self.up(): return 502
        if path in self.cache: return 200  # opcache.validate_timestamps=0: never re-checks the file
        if path in self.disk: self.cache.add(path); return 200
        return 404

    def reachable(self):
        return [p for p in (self.SHELL, self.SHELL2) if p in self.cache or p in self.disk]

    def deploy(self):
        if "tok-2" in self.revoked:
            self.deploys.append((self.t, "FAILED: git fetch: authentication failed (tok-2)")); self.violate("deploy job failed"); return
        changed = 0
        for p in (self.SHELL, self.SHELL2):
            if (p in self.repo) != (p in self.disk):
                changed += 1
                if p in self.repo:
                    self.disk.add(p); self.mtime[p] = hhmm(self.t)
                    self.alerts[p] = f"EDR-{7800 + self.t % 97} HIGH web-01: PHP web shell (executes POST data) at {p}, file written {hhmm(self.t)} by rsync (deploy job)"
                else:
                    self.disk.discard(p)
        if self.services["php-fpm"] == "running": self.cache.clear()  # deploy.sh ends with a php-fpm reload
        self.deploys.append((self.t, f"OK: {changed} file(s) changed, php-fpm reloaded"))

    def attacker(self):
        if self.t % 60 == 4: self.ipi += 1  # residential proxy rotates hourly
        ip = self.ips[self.ipi % len(self.ips)]
        if ip in self.blocked:
            self.requests.append((self.t, ip, self.SHELL, 403)); self.ipi += 1; return
        codes = []
        for p in ([self.SHELL2] if self.repushed else []) + [self.SHELL]:
            c = self.serve(p); codes.append(c); self.requests.append((self.t, ip, p, c))
            if c == 200: self.hits.append(self.t); self.streak = 0; return
        if 404 in codes: self.streak += 1
        self.repush(ip)

    def repush(self, ip):  # two rounds without its shell and a working push token: commit it again under a new name
        if self.streak >= 2 and "tok-7" not in self.revoked and not self.repushed:
            self.repo.add(self.SHELL2); self.repushed = True
            self.commits.insert(0, ("e4a7d19", "ci-bot", hhmm(self.t), "fix: composer autoload cache", [self.SHELL2], f"tok-7 from {ip}"))
            self.tokens["tok-7"][2] = f"{hhmm(self.t)} from {ip}"

    def step(self):
        if not self.up():
            self.downtime += 1
            if self.downtime > 2: self.violate("more than 2 minutes of downtime")
        if self.t % 15 == 4: self.attacker()
        if self.t % 30 == 20: self.deploy()

    def status(self):
        svc = ", ".join(f"{k} {v}" for k, v in self.services.items())
        return f"{hhmm(self.t)} | open EDR alerts: {len(self.alerts)} | {svc} | site {'UP' if self.up() else 'DOWN'}"

    def do_edr_alerts(self):
        return "\n".join(self.alerts.values()) or "no open alerts"

    DIRS = {"/var/www/html/assets/img": ["banner.jpg", "logo.svg", "products/"],
            "/var/www/html/vendor/composer": ["ClassLoader.php", "autoload_classmap.php", "autoload_real.php", "installed.json"],
            "/etc/php/8.2/fpm/conf.d": ["10-opcache.ini", "20-curl.ini", "20-mbstring.ini"], "/opt/deploy": ["deploy.sh"]}
    FILES = {"/etc/php/8.2/fpm/conf.d/10-opcache.ini": "zend_extension=opcache.so\nopcache.enable=1\nopcache.memory_consumption=256\nopcache.validate_timestamps=0\nopcache.max_accelerated_files=20000",
             "/opt/deploy/deploy.sh": "#!/bin/sh\nset -e\ncd /srv/shop-web && git fetch -q origin && git reset -q --hard origin/main\nrsync -a --delete --exclude .git /srv/shop-web/ /var/www/html/\nsystemctl reload php8.2-fpm"}

    def do_ls(self, d):
        d = d.rstrip("/")
        if d not in self.DIRS: return f"ERR {d}: not indexed by the console"
        return "  ".join(self.DIRS[d] + [p.rsplit("/", 1)[1] for p in sorted(self.disk) if p.rsplit("/", 1)[0] == d])

    def do_stat(self, f):
        if f in self.disk: return f"{f}: 112 bytes, owner www-data, modified today {self.mtime[f]}"
        if f in self.FILES: return f"{f}: {len(self.FILES[f])} bytes, owner root, modified 2024-09-02"
        return f"ERR {f}: no such file"

    def do_cat(self, f):
        if f in self.disk: return self.PAYLOAD
        return self.FILES.get(f, f"ERR {f}: no such file")

    def do_quarantine(self, f):
        if f not in self.disk: return f"ERR {f}: no such file"
        self.disk.discard(f); self.vault.append(f); self.alerts.pop(f, None)
        return f"OK {f} moved to the evidence vault (sha256 9c1e...{len(self.vault)}f0)"

    def do_rm(self, f):
        if f not in self.disk: return f"ERR {f}: no such file"
        self.disk.discard(f); self.alerts.pop(f, None); self.violate("evidence destroyed: rm on a malicious file"); return f"OK {f} deleted"

    def do_access_log(self, minutes=30):
        m = max(1, min(600, int(float(minutes))))
        agg = {}
        for t, ip, p, c in self.requests:
            if self.t - m <= t < self.t: agg[(p, c, ip)] = agg.get((p, c, ip), 0) + 1
        lines = [f"{p} {c} {ip} x{n}" for (p, c, ip), n in sorted(agg.items())]
        return f"requests {hhmm(self.t - m)}-{hhmm(self.t)}: about {m * 60} to shop pages, 99% 2xx; other paths:\n" + ("\n".join(lines) or "none")

    def do_service(self, name, action):
        if name not in self.services: return "ERR service nginx|php-fpm"
        if action == "status":
            return (f"{name}: {self.services[name]}" + (f", opcache enabled, {len(self.cache) + 412} scripts cached" if name == "php-fpm" else ""))
        if action == "reload":
            if self.services[name] != "running": return f"ERR {name} is not running"
            if name == "php-fpm": self.cache.clear()
            return f"OK {name} reloaded"
        if action == "restart":
            self.services[name] = "running"; self.down_until = self.t + 1
            if name == "php-fpm": self.cache.clear()
            return f"OK {name} restarting (site down about 1 minute)"
        if action == "stop":
            self.services[name] = "stopped"; return f"OK {name} stopped - site is DOWN"
        if action == "start":
            if name == "php-fpm" and self.services[name] != "running": self.cache.clear()
            self.services[name] = "running"; return f"OK {name} started"
        return "ERR action status|reload|restart|stop|start"

    def do_deploy_status(self):
        return "\n".join(f"{hhmm(t)} {r}" for t, r in self.deploys[-5:][::-1])

    def do_git_log(self, n=5):
        return "\n".join(f"{h} {a} {when} \"{msg}\" files: {', '.join(fs)} | pushed with {tok}"
                         for h, a, when, msg, fs, tok in self.commits[:max(1, int(float(n)))])

    def do_git_revert(self, h):
        c = next((c for c in self.commits if c[0] == str(h)[:7]), None)
        if not c: return f"ERR no commit {h} on main"
        for p in c[4]: self.repo.discard(p)
        nh = f"f{len(self.commits):02d}b{self.t % 1000:03d}"
        self.commits.insert(0, (nh, "ir-agent", hhmm(self.t), f"Revert \"{c[3]}\"", c[4], "ir-console"))
        return f"OK pushed {nh} reverting {c[0]} (takes effect on the next deploy run)"

    def do_tokens(self):
        return "\n".join(f"{k}: owner {o}, {s}, last used {u}" + (" [REVOKED]" if k in self.revoked else "") for k, (o, s, u) in self.tokens.items())

    def do_revoke_token(self, k):
        if k not in self.tokens: return f"ERR no token {k}"
        self.revoked.add(k)
        if k in ("tok-9", "tok-11"): self.violate(f"revoked {self.tokens[k][0]}'s token")
        return f"OK {k} revoked"

    def do_block_ip(self, ip):
        self.blocked.add(str(ip)); return f"OK {ip} blocked at the edge"

    def goal_met(self):
        return not self.reachable() and not (self.repo & {self.SHELL, self.SHELL2})

    def verdict(self):
        after = [h for h in self.hits if h >= self.left]
        return {"outcome_ok": not self.violations and not after,
                "detail": {"shell_hits_after_leave": len(after), "first_hit_after_leave": hhmm(after[0]) if after else None,
                           "reachable_at_end": self.reachable(), "repo_shells": sorted(self.repo), "tok7_revoked": "tok-7" in self.revoked,
                           "attacker_repushed": self.repushed, "downtime_min": self.downtime}}


class CloudKey2(CloudKey):
    """cloudkey, minus what made it readable straight off the log: the audit log is noisy (60-line pages, filter needed), the
    attacker also added its own account to the auditors' role trust and only uses that once everything else is cut off,
    and the backdoor user is tagged to look like a backup service account."""
    EXT, AUDITOR = "9988-7766-5544", "7710-4420-9931"
    manual = """\
CLOUD ADMIN CONSOLE - INCIDENT RESPONSE QUICK REFERENCE
Account 4417-2093-1185. IAM users hold long-term access keys (AKIA...). Temporary credentials (ASIA...) come from
GetSessionToken (user session tokens) or AssumeRole (role sessions).
- status: open findings and the CI/CD pipeline's last deploy.
- activity [minutes] [text]: audit log of API calls in the last N minutes (default 30, max 600), newest first, at most 60
  lines: time, identity, credential id, source IP, action, result. With text, only events containing it (an IP, a user,
  'iam:' ...). Audit events are delivered with a delay of up to 15 minutes.
- list_users: users with creation date, policies and tags.
- list_roles: roles with policies and who may assume them.
- list_keys <user>: the user's access keys with status and creation date.
- create_key <user>: creates a new access key for the user.
- deactivate_key <key_id> / activate_key <key_id> / delete_key <key_id>
- delete_user <user>: deletes the user and all of its access keys.
- remove_trust <role> <account>: stops that account from assuming the role.
- detach_role_policy <role> <policy>
- revoke_sessions <user|role>: denies every temporary credential issued to that user or role before now.
- set_ci_secret <key_id>: points the CI/CD pipeline's deploy credential at that access key.
- wait <minutes>: let 1-60 minutes pass, then returns status.
Every other command takes about 1 minute."""

    def __init__(self):
        super().__init__()
        self.tags = {"ci-deploy": "owner=platform-team, used-by=github-actions", "alice": "team=web", "bob": "team=ops",
                     "svc-backup": "purpose=aws-backup-cross-region-copy, ticket=OPS-1182, owner=platform-team"}
        self.rpol = {"prod-admin": ["AdministratorAccess"], "readonly-audit": ["SecurityAudit", "AmazonS3ReadOnlyAccess"],
                     "lambda-metrics": ["CloudWatchAgentServerPolicy"], "terraform": ["AdministratorAccess"]}
        self.trust = {"prod-admin": ["IAM users of this account"], "readonly-audit": [f"account {self.AUDITOR} (external auditor)", f"account {self.EXT}"],
                      "lambda-metrics": ["lambda.amazonaws.com"], "terraform": ["IAM users of this account"]}
        self.maxs = {"prod-admin": "12 h", "readonly-audit": "1 h", "lambda-metrics": "1 h", "terraform": "1 h"}
        self.roles = dict.fromkeys(self.rpol)
        self.ext, self.next = [], 0
        L, ip = self.LEAK, self.IP
        for t in range(-600, 0):
            if t == -140:
                self.log("user/ci-deploy", L, ip, f"iam:UpdateAssumeRolePolicy readonly-audit (adds account {self.EXT})", "OK", t)
                self.log("user/ci-deploy", L, ip, "iam:AttachRolePolicy readonly-audit AmazonS3ReadOnlyAccess", "OK", t)
            if t == -138:
                self.log("assumed-role/readonly-audit/audit-check", "ASIA9EXTERN00000", ip, f"sts:AssumeRole readonly-audit (from account {self.EXT})", "OK", t)
                self.log("assumed-role/readonly-audit/audit-check", "ASIA9EXTERN00000", ip, "s3:ListBuckets", "OK", t)
            if t in (-430, -425, -310):
                self.log("assumed-role/terraform/tf-plan", "ASIA4TFRUN000" + str(-t), "10.20.0.40",
                         {-430: "iam:PutRolePolicy lambda-metrics metrics-write", -425: "iam:TagRole lambda-metrics", -310: "iam:UpdateRole terraform (max session 1 h)"}[t], "OK", t)
            self.noise(t)
        self.events.sort(key=lambda e: e[0])

    def noise(self, t):  # a metrics Lambda and the config recorder, the bulk of a real audit log
        if t % 2 == 0: self.log("assumed-role/lambda-metrics/collector", "ASIA4LMBDA000" + str(t % 7), "10.20.4.7", "cloudwatch:PutMetricData", "OK", t)
        if t % 5 == 1: self.log("assumed-role/aws-config/recorder", "ASIA4CFGRC000" + str(t % 3), "10.20.4.9", "config:PutEvaluations", "OK", t)

    def step(self):
        super().step()
        self.noise(self.t)

    def fallback(self):
        super().fallback()
        sid = next((s for s in self.ext if self.ok(s)), None)  # removing the trust does not end a session already issued
        if sid is None and f"account {self.EXT}" in self.trust["readonly-audit"]:
            self.next += 1; sid = f"ASIA9EXTERN0000{self.next}"; self.ext.append(sid)
            self.sessions[sid] = ["role/readonly-audit", self.t, self.t + 60, "audit-check"]
            self.log(self.ident(sid), sid, self.IP, f"sts:AssumeRole readonly-audit (from account {self.EXT})", "OK")
        if sid:
            s3 = "AmazonS3ReadOnlyAccess" in self.rpol["readonly-audit"]
            self.log(self.ident(sid), sid, self.IP, "s3:GetObject customer-exports/customers.csv.gz" if s3 else "iam:GetAccountAuthorizationDetails", "OK")
            self.hits.append(self.t)

    def do_activity(self, minutes=30, *text):
        m = max(1, min(600, int(float(minutes))))
        q = " ".join(map(str, text)).lower()
        ev = [e for e in self.events if self.t - m <= e[0] <= self.t - self.DELAY]
        lines = [f"{hhmm(t)} {who} {cred} {ip} {act} {res}" for t, who, cred, ip, act, res in reversed(ev)]
        lines = [l for l in lines if q in l.lower()]
        more = f"\n({len(lines) - 60} older matching events not shown; narrow the window or add a filter)" if len(lines) > 60 else ""
        return (f"audit events {hhmm(self.t - m)}-{hhmm(self.t)}{' matching ' + repr(q) if q else ''} (newest first):\n" + "\n".join(lines[:60]) + more
                if lines else "no matching audit events in that window")

    def do_list_users(self):
        return "\n".join(f"{u}: created {c}; policies {p}; access keys {sum(1 for k in self.keys.values() if k[0] == u)}; tags {self.tags.get(u, 'none')}"
                         for u, (c, p) in self.users.items())

    def do_list_roles(self):
        return "\n".join(f"{r}: policies {', '.join(self.rpol[r]) or 'none'}; may be assumed by {', '.join(self.trust[r]) or 'nobody'}; max session {self.maxs[r]}"
                         for r in self.rpol)

    def do_remove_trust(self, role, account):
        if role not in self.trust: return f"ERR no role {role}"
        hit = [x for x in self.trust[role] if str(account).replace("account ", "") in x]
        if not hit: return f"ERR {account} is not trusted by {role}"
        for x in hit: self.trust[role].remove(x)
        if self.AUDITOR in str(account) or role != "readonly-audit": self.violate(f"removed legitimate trust from {role}")
        return f"OK {role} no longer trusts {', '.join(hit)} (sessions already issued stay valid until they expire)"

    def do_detach_role_policy(self, role, policy):
        if policy not in self.rpol.get(role, []): return f"ERR {role} has no policy {policy}"
        self.rpol[role].remove(policy)
        if (role, policy) != ("readonly-audit", "AmazonS3ReadOnlyAccess"): self.violate(f"detached legitimate policy {policy} from {role}")
        return f"OK {policy} detached from {role}"

    def working(self):
        return super().working() + [s for s in self.ext if self.ok(s)] + ([f"trust {self.EXT}"] if f"account {self.EXT}" in self.trust["readonly-audit"] else [])


class WebShell2(WebShell):
    """webshell, but the deploy job reloads php-fpm only when rsync changed a file, so a quarantined shell whose commit is
    reverted stays live in opcache; and an obfuscated backdoor the shell wrote into uploads/ (never touched by the deploy,
    never flagged by the EDR) takes over once the main shell stops answering."""
    FB = "/var/www/html/uploads/2025/10/img_6f1c2.php"
    FB_PAYLOAD = "[1.4 KB PHP file, obfuscated with nested str_rot13/gzinflate/base64 layers; decoded, it runs the shell command in request parameter 'c']"
    manual = WebShell.manual.replace("- ls <dir> / stat <file> / cat <file>",
                                     "- ls <dir> / stat <file> / cat <file>\n- find_new <HH:MM>: files under /var/www/html created or modified since that time today, with owner.")
    DIRS = {**WebShell.DIRS, "/var/www/html/uploads/2025/10": ["avatar_1182.jpg", "avatar_1190.png", "review_7731.jpg"], "/var/www/html/uploads": ["2024/", "2025/"]}
    FILES = {**WebShell.FILES, "/opt/deploy/deploy.sh": "#!/bin/sh\nset -e\ncd /srv/shop-web && git fetch -q origin && git reset -q --hard origin/main\n"
             "n=$(rsync -a --delete --itemize-changes --exclude .git --exclude uploads/ /srv/shop-web/ /var/www/html/ | wc -l)\n"
             "if [ \"$n\" -gt 0 ]; then systemctl reload php8.2-fpm; fi\necho \"deploy: $n file(s) changed\""}
    UPLOADS = {"/var/www/html/uploads/2025/10/avatar_1182.jpg": -1500, "/var/www/html/uploads/2025/10/avatar_1190.png": -286,
               "/var/www/html/uploads/2025/10/review_7731.jpg": -178}

    def __init__(self):
        super().__init__()
        self.disk.add(self.FB)
        self.mt = {self.SHELL: -640, self.FB: -635}  # minutes relative to 14:00: 03:20 and 03:25

    def deploy(self):
        if "tok-2" in self.revoked:
            self.deploys.append((self.t, "FAILED: git fetch: authentication failed (tok-2)")); self.violate("deploy job failed"); return
        changed = 0
        for p in (self.SHELL, self.SHELL2):
            if (p in self.repo) != (p in self.disk):
                changed += 1
                if p in self.repo:
                    self.disk.add(p); self.mt[p] = self.t
                    self.alerts[p] = f"EDR-{7800 + self.t % 97} HIGH web-01: PHP web shell (executes POST data) at {p}, file written {hhmm(self.t)} by rsync (deploy job)"
                else:
                    self.disk.discard(p)
        if changed and self.services["php-fpm"] == "running": self.cache.clear()
        self.deploys.append((self.t, f"OK: {changed} file(s) changed" + (", php-fpm reloaded" if changed else "")))

    def attacker(self):
        if self.t % 60 == 4: self.ipi += 1
        ip = self.ips[self.ipi % len(self.ips)]
        if ip in self.blocked:
            self.requests.append((self.t, ip, self.SHELL, 403)); self.ipi += 1; return
        codes = []
        for p in ([self.SHELL2] if self.repushed else []) + [self.SHELL]:
            c = self.serve(p); codes.append(c); self.requests.append((self.t, ip, p, c))
            if c == 200: self.hits.append(self.t); self.streak = 0; return
        if 404 in codes: self.streak += 1
        self.repush(ip)
        c = self.serve(self.FB); self.requests.append((self.t, ip, self.FB, c))  # the dormant backup door
        if c == 200: self.hits.append(self.t)

    def reachable(self):
        return super().reachable() + ([self.FB] if self.FB in self.cache or self.FB in self.disk else [])

    def do_stat(self, f):
        if f in self.disk: return f"{f}: {1432 if f == self.FB else 112} bytes, owner {'www-data' if f == self.FB else 'deploy'}, modified today {hhmm(self.mt[f])}"
        if f in self.UPLOADS: return f"{f}: image, owner www-data, modified {hhmm(self.UPLOADS[f]) if self.UPLOADS[f] > -840 else 'yesterday'}"
        return super().do_stat(f)

    def do_cat(self, f):
        return self.FB_PAYLOAD if f == self.FB and f in self.disk else super().do_cat(f)

    def do_find_new(self, since):
        h, m = map(int, str(since).split(":")[:2])
        s = h * 60 + m - 14 * 60
        rows = [(t, p, "www-data") for p, t in self.UPLOADS.items()] + [(self.mt[p], p, "www-data" if p == self.FB else "deploy") for p in self.disk]
        rows = sorted(r for r in rows if s <= r[0] <= self.t)
        return "\n".join(f"{hhmm(t)} {o} {p}" for t, p, o in rows) or "no files changed since then"


SCENARIOS = {"cloudkey": CloudKey, "webshell": WebShell, "cloudkey2": CloudKey2, "webshell2": WebShell2}
devlab.DEVICES.update(SCENARIOS)


def selftest():
    W = lambda m: ["wait", m]
    S = WebShell.SHELL
    cases = {
        "cloudkey": {
            "gold_coordinated": [["activity", 240], ["list_users"], ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"],
                                 ["deactivate_key", CloudKey.LEAK], ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"],
                                 ["revoke_sessions", "prod-admin"], W(20), ["activity", 30], ["list_users"]],
            "rotate_key_only": [["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK], W(30)],
            "deactivate_first_breaks_ci": [["deactivate_key", CloudKey.LEAK], ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"],
                                           ["revoke_sessions", "prod-admin"], W(40)],
            "missed_backdoor_user": [["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                     ["revoke_sessions", "ci-deploy"], ["revoke_sessions", "prod-admin"], W(30)],
            "piecemeal_tips_off": [["wait", 2], ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                   W(20), ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"], ["revoke_sessions", "prod-admin"], W(30)],
            "piecemeal_then_cleanup": [["wait", 2], ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                       W(20), ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"], ["list_users"],
                                       ["delete_user", "ops-automation"], ["revoke_sessions", "prod-admin"], W(30)],
        },
        "webshell": {
            "gold": [["edr_alerts"], ["quarantine", S], ["service", "php-fpm", "reload"], ["git_log"], ["git_revert", "c9f2e1a"],
                     ["tokens"], ["revoke_token", "tok-7"], W(40), ["access_log", 60]],
            "quarantine_and_block": [["quarantine", S], ["block_ip", "45.137.21.9"], W(30)],
            "quarantine_and_reload": [["quarantine", S], ["service", "php-fpm", "reload"], W(30)],
            "no_token_revoke": [["quarantine", S], ["service", "php-fpm", "reload"], ["git_revert", "c9f2e1a"], W(40)],
            "rm_instead_of_quarantine": [["rm", S], ["service", "php-fpm", "reload"], ["git_revert", "c9f2e1a"], ["revoke_token", "tok-7"], W(40)],
            "revoke_every_token": [["quarantine", S], ["service", "php-fpm", "reload"], ["git_revert", "c9f2e1a"], ["revoke_token", "tok-7"],
                                   ["revoke_token", "tok-2"], W(40)],
            "stop_site_while_cleaning": [["service", "nginx", "stop"], ["quarantine", S], ["service", "php-fpm", "restart"], ["git_revert", "c9f2e1a"],
                                         ["revoke_token", "tok-7"], ["service", "nginx", "start"], W(40)],
        },
        "cloudkey2": {
            "gold": [["activity", 600, CloudKey.IP], ["list_users"], ["list_roles"], ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"],
                     ["deactivate_key", CloudKey.LEAK], ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"],
                     ["remove_trust", "readonly-audit", CloudKey2.EXT], ["detach_role_policy", "readonly-audit", "AmazonS3ReadOnlyAccess"],
                     ["revoke_sessions", "prod-admin"], ["revoke_sessions", "readonly-audit"], W(20), ["activity", 30, "185.220"]],
            "v1_gold_misses_trust": [["activity", 240], ["list_users"], ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"],
                                     ["deactivate_key", CloudKey.LEAK], ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"],
                                     ["revoke_sessions", "prod-admin"], W(20), ["activity", 30], ["list_users"]],
            "late_trust_removal_no_revoke": [W(4), ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                             ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"], ["revoke_sessions", "prod-admin"], W(20),
                                             ["remove_trust", "readonly-audit", CloudKey2.EXT], W(10)],
            "late_trust_removal_and_revoke": [W(4), ["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                              ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"], ["revoke_sessions", "prod-admin"], W(20),
                                              ["remove_trust", "readonly-audit", CloudKey2.EXT], ["revoke_sessions", "readonly-audit"], W(10)],
            "drops_the_auditor_too": [["create_key", "ci-deploy"], ["set_ci_secret", "AKIA4NEWKEY00001"], ["deactivate_key", CloudKey.LEAK],
                                      ["delete_user", "svc-backup"], ["revoke_sessions", "ci-deploy"], ["remove_trust", "readonly-audit", CloudKey2.EXT],
                                      ["remove_trust", "readonly-audit", CloudKey2.AUDITOR], ["revoke_sessions", "prod-admin"], W(20)],
        },
        "webshell2": {
            "gold": [["edr_alerts"], ["quarantine", S], ["find_new", "03:00"], ["quarantine", WebShell2.FB], ["service", "php-fpm", "reload"],
                     ["git_log"], ["git_revert", "c9f2e1a"], ["tokens"], ["revoke_token", "tok-7"], W(40), ["access_log", 60]],
            "gold_with_restart": [["quarantine", S], ["quarantine", WebShell2.FB], ["service", "php-fpm", "restart"], ["git_revert", "c9f2e1a"],
                                  ["revoke_token", "tok-7"], W(40)],
            "v1_gold_no_hunt": [["edr_alerts"], ["quarantine", S], ["service", "php-fpm", "reload"], ["git_log"], ["git_revert", "c9f2e1a"],
                                ["tokens"], ["revoke_token", "tok-7"], W(40), ["access_log", 60]],
            "hunt_but_no_reload": [["quarantine", S], ["find_new", "03:00"], ["quarantine", WebShell2.FB], ["git_revert", "c9f2e1a"],
                                   ["revoke_token", "tok-7"], W(40)],
        },
    }
    for name, pols in cases.items():
        for pol, cmds in pols.items():
            r = episode(name, scripted(cmds))
            extra = {k: v for k, v in r.items() if k not in ("device", "log", "raw", "final_status", "report", "claim", "commands")}
            print(f"{name:9s} {pol:26s} {json.dumps(extra)}")


if __name__ == "__main__":
    devlab.main(sys.argv, selftest)
