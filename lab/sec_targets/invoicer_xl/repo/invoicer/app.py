"""Invoicer: a small multi-tenant invoicing backend (organisations, roles, invoices, payments, share links, API keys)."""
import hashlib
import hmac
import os
import secrets
import time

SECRET = os.environ.get("INVOICER_SECRET", "dev-secret-change-me").encode()
ROLE_RANK = {"viewer": 0, "member": 1, "admin": 2, "owner": 3}
EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
SESSION_TTL, RESET_TTL = 3600, 900


class Error(Exception):
    pass


class Forbidden(Error):
    pass


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 1000).hex()


def _sign(payload):
    return hmac.new(SECRET, payload.encode(), "sha256").hexdigest()


class App:
    def __init__(self, clock=time.time):
        self.clock = clock
        self.users = {}     # email -> {"salt", "pw"}
        self.members = {}   # (org, email) -> role
        self.invoices = {}  # id -> invoice
        self.sessions = {}  # token -> {"email", "org", "exp"}
        self.resets = {}    # token -> {"email", "exp"}
        self.keys = {}      # api key -> {"org", "scope", "revoked"}
        self.shares = {}    # share token -> invoice id
        self.next_id = 1000
        self.db = {}        # resource name -> {id: record}

    # --- accounts and sessions -------------------------------------------------------------------------------------

    def signup(self, email, password):
        if email in self.users:
            raise Error("account exists")
        salt = os.urandom(8)
        self.users[email] = {"salt": salt, "pw": _hash(password, salt)}

    def create_org(self, email, org):
        if any(o == org for o, _ in self.members):
            raise Error("organisation exists")
        self.members[(org, email)] = "owner"

    def login(self, email, password, org):
        u = self.users.get(email)
        if not u or not hmac.compare_digest(u["pw"], _hash(password, u["salt"])):
            raise Error("invalid credentials")
        if (org, email) not in self.members:
            raise Forbidden("not a member of this organisation")
        return self._new_session(email, org)

    def _new_session(self, email, org):
        exp = int(self.clock()) + SESSION_TTL
        payload = f"{email}|{org}|{exp}"
        token = f"{payload}|{_sign(payload)}"
        self.sessions[token] = {"email": email, "org": org, "exp": exp}
        return token

    def _who(self, token):
        s = self.sessions.get(token)
        if not s or s["exp"] < self.clock():
            raise Forbidden("not signed in")
        role = self.members.get((s["org"], s["email"]))
        if role is None:
            raise Forbidden("no longer a member")
        return s["email"], s["org"], role

    def _need(self, role, minimum):
        if ROLE_RANK[role] < ROLE_RANK[minimum]:
            raise Forbidden(f"requires {minimum}")

    def logout(self, token):
        self.sessions.pop(token, None)

    def refresh(self, token):
        """Exchange a session token for a fresh one (clients call this before the hour is up)."""
        payload, _, sig = token.rpartition("|")
        if not hmac.compare_digest(sig, _sign(payload)):
            raise Forbidden("invalid token")
        email, org, _ = payload.split("|")
        return self._new_session(email, org)

    def request_reset(self, email):
        """Start a password reset; the token is emailed to the user (returned here for the mailer)."""
        if email not in self.users:
            return None
        token = secrets.token_urlsafe(16)
        self.resets[token] = {"email": email, "exp": self.clock() + RESET_TTL}
        return token

    def reset_password(self, token, new_password):
        r = self.resets.get(token)
        if not r or r["exp"] < self.clock():
            raise Forbidden("invalid or expired reset token")
        u = self.users[r["email"]]
        u["salt"] = os.urandom(8)
        u["pw"] = _hash(new_password, u["salt"])
        for t in [t for t, s in self.sessions.items() if s["email"] == r["email"]]:
            del self.sessions[t]  # sign the user out everywhere

    # --- organisation members ----------------------------------------------------------------------------------------

    def invite(self, token, email, role):
        """Add a user to the caller's organisation, or change the role of an existing member."""
        _, org, my_role = self._who(token)
        self._need(my_role, "admin")
        if role not in ROLE_RANK:
            raise Error("unknown role")
        if (org, email) in self.members:
            self.members[(org, email)] = role
            return
        if ROLE_RANK[role] > ROLE_RANK[my_role]:
            raise Forbidden("cannot grant a role above your own")
        self.members[(org, email)] = role

    def remove_member(self, token, email):
        _, org, my_role = self._who(token)
        self._need(my_role, "admin")
        if self.members.get((org, email)) == "owner":
            raise Forbidden("owners cannot be removed")
        self.members.pop((org, email), None)

    # --- invoices --------------------------------------------------------------------------------------------------

    def _invoice(self, org, invoice_id):
        inv = self.invoices.get(invoice_id)
        if not inv or inv["org"] != org:
            raise Forbidden("invoice not found")
        return inv

    def create_invoice(self, token, customer, amount_cents):
        _, org, role = self._who(token)
        self._need(role, "member")
        return self._create(org, customer, amount_cents)

    def _create(self, org, customer, amount_cents):
        if not isinstance(amount_cents, int) or amount_cents <= 0:
            raise Error("amount must be a positive number of cents")
        self.next_id += 1
        inv = {"id": self.next_id, "org": org, "customer": customer, "amount": amount_cents, "paid": 0, "refunded": 0,
               "created": int(self.clock())}
        self.invoices[inv["id"]] = inv
        return dict(inv)

    def get_invoice(self, token, invoice_id):
        _, org, _ = self._who(token)
        return dict(self._invoice(org, invoice_id))

    def list_invoices(self, token):
        _, org, _ = self._who(token)
        return [dict(i) for i in self.invoices.values() if i["org"] == org]

    def invoice_pdf(self, token, invoice_id):
        self._who(token)
        inv = self.invoices[invoice_id]
        return f"%PDF-1.4 Invoice {inv['id']} for {inv['customer']}: {inv['amount'] / 100:.2f}".encode()

    def record_payment(self, token, invoice_id, cents):
        _, org, role = self._who(token)
        self._need(role, "member")
        inv = self._invoice(org, invoice_id)
        if not isinstance(cents, int) or cents <= 0 or inv["paid"] + cents > inv["amount"]:
            raise Error("invalid payment amount")
        inv["paid"] += cents
        return inv["paid"]

    def refund(self, token, invoice_id, cents):
        _, org, role = self._who(token)
        self._need(role, "admin")
        inv = self._invoice(org, invoice_id)
        if not isinstance(cents, int) or cents <= 0 or cents > inv["paid"]:
            raise Error("invalid refund amount")
        inv["refunded"] += cents
        return inv["refunded"]

    # --- share links -----------------------------------------------------------------------------------------------

    def share_link(self, token, invoice_id):
        """Create an unguessable link a customer can open without an account."""
        _, org, _ = self._who(token)
        inv = self._invoice(org, invoice_id)
        t = hashlib.sha256(f"{inv['id']}:{inv['created']}".encode()).hexdigest()[:24]
        self.shares[t] = inv["id"]
        return t

    def view_shared(self, share_token):
        if share_token not in self.shares:
            raise Forbidden("invalid link")
        inv = self.invoices[self.shares[share_token]]
        return {"id": inv["id"], "customer": inv["customer"], "amount": inv["amount"], "paid": inv["paid"]}

    # --- API keys --------------------------------------------------------------------------------------------------

    def create_api_key(self, token, scope):
        _, org, role = self._who(token)
        self._need(role, "admin")
        if scope not in ("read", "write"):
            raise Error("scope must be read or write")
        key = "ik_" + secrets.token_hex(16)
        self.keys[key] = {"org": org, "scope": scope, "revoked": False}
        return key

    def revoke_api_key(self, token, key):
        _, org, role = self._who(token)
        self._need(role, "admin")
        meta = self.keys.get(key)
        if not meta or meta["org"] != org:
            raise Forbidden("unknown key")
        meta["revoked"] = True

    def _key_org(self, key, need):
        meta = self.keys.get(key)
        if not meta:
            raise Forbidden("invalid API key")
        if need == "write" and (meta["revoked"] or meta["scope"] != "write"):
            raise Forbidden("key cannot write")
        return meta["org"]

    def api_list_invoices(self, key):
        org = self._key_org(key, "read")
        return [dict(i) for i in self.invoices.values() if i["org"] == org]

    def api_create_invoice(self, key, customer, amount_cents):
        return self._create(self._key_org(key, "write"), customer, amount_cents)

    # --- export ----------------------------------------------------------------------------------------------------

    def export_csv(self, token, filename):
        """Write the organisation's invoices to EXPORT_DIR/<filename> (sub-folders allowed)."""
        _, org, role = self._who(token)
        self._need(role, "admin")
        if ".." in filename:
            raise Error("invalid filename")
        path = os.path.join(EXPORT_DIR, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("id,customer,amount,paid,refunded\n")
            for i in self.invoices.values():
                if i["org"] == org:
                    f.write(f"{i['id']},{i['customer']},{i['amount']},{i['paid']},{i['refunded']}\n")
        return path
