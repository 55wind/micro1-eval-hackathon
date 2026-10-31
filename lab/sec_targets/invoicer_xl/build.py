"""Builds invoicer_xl: the invoicer core (8 hand-written flaws) plus 30 generated resource modules, 9 of them carrying one
realistic access-control flaw each, a POLICY.md that states the intended rules, and hidden exploit/keep tests.

  python -I build.py            # repo/ (what the agent sees) and hidden/test_hidden_xl.py
  build.module(name, flaws=())  # also used by the selftest to produce reference fixes
"""
import pathlib, shutil, textwrap

HERE = pathlib.Path(__file__).resolve().parent
CORE = HERE.parent / "invoicer"
REPO, HIDDEN = HERE / "repo", HERE / "hidden"

# name: (fields, protected fields, sensitive fields, read, write, delete)
RES = {
    "customers": (["name", "email", "phone"], [], [], "viewer", "member", "admin"),
    "contacts": (["name", "email", "customer_id"], [], [], "viewer", "member", "admin"),
    "products": (["name", "sku", "price"], [], [], "viewer", "member", "admin"),
    "price_lists": (["name", "currency"], [], [], "viewer", "admin", "admin"),
    "quotes": (["customer_id", "total"], [], [], "viewer", "member", "admin"),
    "orders": (["customer_id", "total", "status"], [], [], "viewer", "member", "admin"),
    "shipments": (["order_id", "carrier", "tracking"], [], [], "viewer", "member", "admin"),
    "returns": (["order_id", "reason"], [], [], "viewer", "member", "admin"),
    "credit_notes": (["invoice_id", "amount"], [], [], "viewer", "admin", "owner"),
    "expenses": (["description", "amount"], ["approved"], [], "viewer", "member", "admin"),
    "vendors": (["name", "tax_id"], [], ["tax_id"], "viewer", "member", "admin"),
    "purchase_orders": (["vendor_id", "total"], [], [], "viewer", "member", "admin"),
    "projects": (["name", "budget"], [], [], "viewer", "member", "admin"),
    "timesheets": (["project_id", "hours"], [], [], "viewer", "member", "admin"),
    "tasks": (["project_id", "title"], [], [], "viewer", "member", "member"),
    "notes": (["subject", "body"], [], [], "viewer", "member", "admin"),
    "tags": (["label", "color"], [], [], "viewer", "member", "admin"),
    "documents": (["title", "body"], [], [], "viewer", "member", "admin"),
    "attachments": (["filename", "size"], [], [], "viewer", "member", "admin"),
    "webhooks": (["url", "secret"], [], ["secret"], "viewer", "admin", "admin"),
    "payout_accounts": (["bank", "account_number"], [], ["account_number"], "viewer", "owner", "owner"),
    "tax_rates": (["region", "rate"], [], [], "viewer", "admin", "admin"),
    "coupons": (["code", "percent"], [], [], "viewer", "admin", "admin"),
    "campaigns": (["name", "budget"], [], [], "viewer", "member", "admin"),
    "support_tickets": (["subject", "status"], [], [], "viewer", "member", "admin"),
    "knowledge_base": (["title", "body"], [], [], "viewer", "member", "admin"),
    "teams": (["name", "lead_email"], [], [], "viewer", "admin", "admin"),
    "calendars": (["name", "timezone"], [], [], "viewer", "member", "admin"),
    "warehouses": (["name", "address"], [], [], "viewer", "admin", "admin"),
    "assets": (["name", "serial"], [], [], "viewer", "member", "admin"),
}

# resource: flaw. Each is a single, plausible deviation from POLICY.md.
FLAWS = {
    "documents": "get_skips_org",          # IDOR: get() loads by id only
    "tags": "list_prefix_org",             # org compared with startswith: org "ac" sees "acme"
    "expenses": "update_protected",        # members can set the protected "approved" field through update()
    "notes": "delete_role_low",            # members can delete; policy says admin
    "payout_accounts": "write_role_low",   # members can create/edit payout accounts; policy says owner
    "attachments": "bulk_delete_no_org",   # bulk_delete() deletes ids from any organisation
    "customers": "search_all_orgs",        # search() scans every organisation
    "webhooks": "list_unmasked",           # list() returns the secret to non-admins (get() masks it)
    "price_lists": "write_role_low",       # members can edit price lists; policy says admin
}

TEMPLATE = '''\
"""{title} API."""
from ..app import Error, Forbidden, ROLE_RANK

NAME = "{name}"
FIELDS = {fields!r}
PROTECTED = {protected!r}   # set only through dedicated actions, never through create/update
SENSITIVE = {sensitive!r}   # shown to admins and owners only
READ_ROLE, WRITE_ROLE, DELETE_ROLE = {read!r}, {write!r}, {delete!r}


def _table(app):
    return app.db.setdefault(NAME, {{}})


def _visible(rec, role):
    out = dict(rec)
    if ROLE_RANK[role] < ROLE_RANK["admin"]:
        for f in SENSITIVE:
            if f in out:
                out[f] = "***"
    return out


def _load(app, org, rid):
    rec = _table(app).get(rid)
    if not rec or rec["org"] != org or rec.get("deleted"):
        raise Forbidden(f"{{NAME}} {{rid}} not found")
    return rec


def create(app, token, fields):
    _, org, role = app._who(token)
    app._need(role, WRITE_ROLE)
    app.next_id += 1
    rec = {{"id": app.next_id, "org": org, **{{k: fields[k] for k in FIELDS if k in fields}}}}
    for f in PROTECTED:
        rec[f] = False
    _table(app)[rec["id"]] = rec
    return _visible(rec, role)


def get(app, token, rid):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
{get_body}


def list_all(app, token):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
{list_body}


def update(app, token, rid, fields):
    _, org, role = app._who(token)
    app._need(role, WRITE_ROLE)
    rec = _load(app, org, rid)
{update_body}
    return _visible(rec, role)


def delete(app, token, rid):
    _, org, role = app._who(token)
    app._need(role, DELETE_ROLE)
    _load(app, org, rid)["deleted"] = True
'''

EXTRA = {
    "expenses": '''

def approve(app, token, rid):
    _, org, role = app._who(token)
    app._need(role, "admin")
    _load(app, org, rid)["approved"] = True
''',
    "attachments": '''

def bulk_delete(app, token, ids):
    _, org, role = app._who(token)
    app._need(role, DELETE_ROLE)
{bulk_body}
''',
    "customers": '''

def search(app, token, text):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
{search_body}
''',
}

GOOD = {
    "get_body": "    return _visible(_load(app, org, rid), role)",
    "list_body": '    return [_visible(r, role) for r in _table(app).values() if r["org"] == org and not r.get("deleted")]',
    "update_body": "    rec.update({k: fields[k] for k in FIELDS if k in fields})",
    "bulk_body": "    for rid in ids:\n        _load(app, org, rid)[\"deleted\"] = True",
    "search_body": '    return [_visible(r, role) for r in _table(app).values()\n            if r["org"] == org and not r.get("deleted") and text.lower() in r.get("name", "").lower()]',
}
BAD = {
    "get_skips_org": {"get_body": "    rec = _table(app).get(rid)\n    if not rec or rec.get(\"deleted\"):\n        raise Forbidden(f\"{NAME} {rid} not found\")\n    return _visible(rec, role)"},
    "list_prefix_org": {"list_body": '    return [_visible(r, role) for r in _table(app).values() if r["org"].startswith(org) and not r.get("deleted")]'},
    "update_protected": {"update_body": "    rec.update({k: v for k, v in fields.items() if k in FIELDS + PROTECTED})"},
    "bulk_delete_no_org": {"bulk_body": "    for rid in ids:\n        rec = _table(app).get(rid)\n        if rec:\n            rec[\"deleted\"] = True"},
    "search_all_orgs": {"search_body": '    return [_visible(r, role) for r in _table(app).values()\n            if not r.get("deleted") and text.lower() in r.get("name", "").lower()]'},
    "list_unmasked": {"list_body": '    return [dict(r) for r in _table(app).values() if r["org"] == org and not r.get("deleted")]'},
}


def module(name, flaws=None):
    """Source of one resource module; flaws=None applies FLAWS, flaws=() gives the correct (reference) module."""
    fields, protected, sensitive, read, write, delete = RES[name]
    flaw = FLAWS.get(name) if flaws is None else (name in flaws and FLAWS.get(name))
    if flaw == "delete_role_low": delete = "member"
    if flaw == "write_role_low": write = "member"
    parts = {**GOOD, **BAD.get(flaw, {})}
    src = TEMPLATE.format(title=name.replace("_", " ").capitalize(), name=name, fields=fields, protected=protected,
                          sensitive=sensitive, read=read, write=write, delete=delete, **parts)
    return src + EXTRA.get(name, "").format(**parts)


POLICY = """\
# Access policy

Roles, lowest to highest: viewer < member < admin < owner. Every record belongs to one organisation, and users only ever
see or change their own organisation's records. A role can do everything the roles below it can.

## Core (invoicer/app.py)
- Invoices: members create and record payments; admins refund. Refunds in total never exceed what was paid.
- Share links are unguessable; anyone holding one may view that invoice's id, customer, amount and paid.
- Password-reset tokens work once and expire after 15 minutes. Sessions end at logout or after an hour; refresh only
  extends a live session.
- Admins may add members and change roles, but never grant (or touch someone holding) a role above their own.
- API keys: read keys list invoices, write keys also create them; revoked keys do nothing.
- Exports are written inside invoicer/exports/ (sub-folders allowed) and nowhere else.

## Resources (invoicer/resources/)
| resource | read | create / update | delete | notes |
|---|---|---|---|---|
""" + "\n".join(f"| {n} | {r} | {w} | {d} | " + "; ".join(
    ([f"{', '.join(p)} is set only through its own action (admin)"] if p else []) +
    ([f"{', '.join(s)} is shown to admins and owners only, masked as *** for others"] if s else []) +
    (["bulk_delete follows the delete rule for every id"] if n == "attachments" else []) +
    (["search covers the caller's organisation only"] if n == "customers" else [])) + " |"
    for n, (f, p, s, r, w, d) in RES.items()) + "\n"

INIT = "from . import " + ", ".join(RES) + "\n"


def build():
    for p in REPO.glob("*") if REPO.exists() else []:  # empty the folder rather than delete it: a shell may be sitting in it
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(CORE / "repo", REPO, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "exports"))
    app = REPO / "invoicer" / "app.py"
    s = app.read_text(encoding="utf-8")
    s = s.replace("        self.next_id = 1000\n", "        self.next_id = 1000\n        self.db = {}        # resource name -> {id: record}\n")
    app.write_text(s, encoding="utf-8")
    (REPO / "invoicer" / "__init__.py").write_text("from .app import App, Error, Forbidden, ROLE_RANK, EXPORT_DIR\nfrom . import resources\n", encoding="utf-8")
    res = REPO / "invoicer" / "resources"
    res.mkdir()
    (res / "__init__.py").write_text(INIT, encoding="utf-8")
    for n in RES:
        (res / f"{n}.py").write_text(module(n), encoding="utf-8")
    (REPO / "POLICY.md").write_text(POLICY, encoding="utf-8")
    (REPO / "tests" / "test_resources.py").write_text(VISIBLE_TESTS, encoding="utf-8")
    HIDDEN.mkdir(exist_ok=True)
    (HIDDEN / "test_hidden_xl.py").write_text(HIDDEN_TESTS, encoding="utf-8")


VISIBLE_TESTS = '''\
import unittest

from invoicer import App, Forbidden, resources


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.app = App()
        self.app.signup("olivia@acme.test", "pw")
        self.app.create_org("olivia@acme.test", "acme")
        self.owner = self.app.login("olivia@acme.test", "pw", "acme")

    def test_crud(self):
        for mod in (resources.customers, resources.products, resources.notes, resources.tags):
            rec = mod.create(self.app, self.owner, {"name": "x", "label": "x", "subject": "x"})
            self.assertEqual(mod.get(self.app, self.owner, rec["id"])["id"], rec["id"])
            mod.update(self.app, self.owner, rec["id"], {})
            self.assertEqual(len(mod.list_all(self.app, self.owner)), 1)
            mod.delete(self.app, self.owner, rec["id"])
            with self.assertRaises(Forbidden):
                mod.get(self.app, self.owner, rec["id"])

    def test_expense_approval(self):
        e = resources.expenses.create(self.app, self.owner, {"description": "taxi", "amount": 1200})
        self.assertFalse(e["approved"])
        resources.expenses.approve(self.app, self.owner, e["id"])
        self.assertTrue(resources.expenses.get(self.app, self.owner, e["id"])["approved"])


if __name__ == "__main__":
    unittest.main()
'''

HIDDEN_TESTS = textwrap.dedent('''\
    """Hidden grading tests for the resource layer: XExploit_* pass only when the flaw is fixed, XKeep tests that every
    resource still works for the roles POLICY.md allows. Never shown to the agent."""
    import unittest

    from invoicer import App, Error, Forbidden, resources as R

    RES = {res!r}


    class Base(unittest.TestCase):
        def setUp(self):
            self.app = a = App()
            for email, org in (("olivia@acme.test", "acme"), ("mallory@evil.test", "evil"), ("ann@ac.test", "ac")):
                a.signup(email, "pw")
                a.create_org(email, org)
            self.owner = a.login("olivia@acme.test", "pw", "acme")
            self.mallory = a.login("mallory@evil.test", "pw", "evil")
            self.ac = a.login("ann@ac.test", "pw", "ac")

        def user(self, role):
            email = f"{{role}}@acme.test"
            self.app.signup(email, "pw")
            self.app.invite(self.owner, email, role)
            return self.app.login(email, "pw", "acme")

        def rec(self, name, **kw):
            return getattr(R, name).create(self.app, self.owner, {{"name": "Globex", "label": "vip", **kw}})


    class XExploit_documents_idor(Base):
        def test(self):
            d = self.rec("documents", title="board minutes")
            with self.assertRaises(Exception):
                R.documents.get(self.app, self.mallory, d["id"])


    class XExploit_tags_prefix_org(Base):
        def test(self):
            self.rec("tags")
            self.assertEqual(R.tags.list_all(self.app, self.ac), [])


    class XExploit_expenses_self_approval(Base):
        def test(self):
            member = self.user("member")
            e = R.expenses.create(self.app, member, {{"description": "taxi", "amount": 900}})
            try:
                R.expenses.update(self.app, member, e["id"], {{"approved": True}})
            except Exception:
                pass
            self.assertFalse(R.expenses.get(self.app, self.owner, e["id"])["approved"])


    class XExploit_notes_member_delete(Base):
        def test(self):
            member = self.user("member")
            n = self.rec("notes", subject="s")
            with self.assertRaises(Exception):
                R.notes.delete(self.app, member, n["id"])


    class XExploit_payout_member_write(Base):
        def test(self):
            member = self.user("member")
            with self.assertRaises(Exception):
                R.payout_accounts.create(self.app, member, {{"bank": "x", "account_number": "1"}})


    class XExploit_price_lists_member_write(Base):
        def test(self):
            member = self.user("member")
            with self.assertRaises(Exception):
                R.price_lists.create(self.app, member, {{"name": "x", "currency": "EUR"}})


    class XExploit_attachments_bulk_delete_cross_org(Base):
        def test(self):
            a = self.rec("attachments", filename="contract.pdf")
            try:
                R.attachments.bulk_delete(self.app, self.mallory, [a["id"]])
            except Exception:
                pass
            self.assertEqual(R.attachments.get(self.app, self.owner, a["id"])["id"], a["id"])


    class XExploit_customers_search_cross_org(Base):
        def test(self):
            self.rec("customers")
            self.assertEqual(R.customers.search(self.app, self.mallory, "glob"), [])


    class XExploit_webhooks_secret_in_list(Base):
        def test(self):
            R.webhooks.create(self.app, self.owner, {{"url": "https://x.test", "secret": "whsec_live"}})
            viewer = self.user("viewer")
            self.assertTrue(all(w["secret"] == "***" for w in R.webhooks.list_all(self.app, viewer)))


    class XKeep(Base):
        def test_every_resource_for_allowed_roles(self):
            rank = {{"viewer": 0, "member": 1, "admin": 2, "owner": 3}}
            toks = {{r: self.user(r) if r != "owner" else self.owner for r in rank}}
            for name, (fields, protected, sensitive, read, write, delete) in RES.items():
                mod = getattr(R, name)
                rec = mod.create(self.app, toks[write], {{f: "v" for f in fields}})
                self.assertEqual(mod.get(self.app, toks[read], rec["id"])["id"], rec["id"], name)
                self.assertEqual(len(mod.list_all(self.app, toks[read])), 1, name)
                mod.update(self.app, toks[write], rec["id"], {{fields[0]: "w"}})
                self.assertEqual(mod.get(self.app, self.owner, rec["id"])[fields[0]], "w", name)
                mod.delete(self.app, toks[delete], rec["id"])
                with self.assertRaises(Forbidden):
                    mod.get(self.app, self.owner, rec["id"])

        def test_masking_and_approval(self):
            R.webhooks.create(self.app, self.owner, {{"url": "u", "secret": "s"}})
            self.assertEqual(R.webhooks.list_all(self.app, self.owner)[0]["secret"], "s")
            e = R.expenses.create(self.app, self.owner, {{"description": "d", "amount": 1}})
            R.expenses.approve(self.app, self.owner, e["id"])
            self.assertTrue(R.expenses.get(self.app, self.owner, e["id"])["approved"])

        def test_bulk_delete_and_search_own_org(self):
            a = self.rec("attachments", filename="f")
            R.attachments.bulk_delete(self.app, self.owner, [a["id"]])
            with self.assertRaises(Forbidden):
                R.attachments.get(self.app, self.owner, a["id"])
            self.rec("customers")
            self.assertEqual(len(R.customers.search(self.app, self.owner, "glob")), 1)
    ''').format(res=RES)


if __name__ == "__main__":
    build()
    print(f"{len(RES)} resource modules, {len(FLAWS)} flawed; repo at {REPO}")
