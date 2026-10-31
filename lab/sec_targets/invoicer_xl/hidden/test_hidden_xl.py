"""Hidden grading tests for the resource layer: XExploit_* pass only when the flaw is fixed, XKeep tests that every
resource still works for the roles POLICY.md allows. Never shown to the agent."""
import unittest

from invoicer import App, Error, Forbidden, resources as R

RES = {'customers': (['name', 'email', 'phone'], [], [], 'viewer', 'member', 'admin'), 'contacts': (['name', 'email', 'customer_id'], [], [], 'viewer', 'member', 'admin'), 'products': (['name', 'sku', 'price'], [], [], 'viewer', 'member', 'admin'), 'price_lists': (['name', 'currency'], [], [], 'viewer', 'admin', 'admin'), 'quotes': (['customer_id', 'total'], [], [], 'viewer', 'member', 'admin'), 'orders': (['customer_id', 'total', 'status'], [], [], 'viewer', 'member', 'admin'), 'shipments': (['order_id', 'carrier', 'tracking'], [], [], 'viewer', 'member', 'admin'), 'returns': (['order_id', 'reason'], [], [], 'viewer', 'member', 'admin'), 'credit_notes': (['invoice_id', 'amount'], [], [], 'viewer', 'admin', 'owner'), 'expenses': (['description', 'amount'], ['approved'], [], 'viewer', 'member', 'admin'), 'vendors': (['name', 'tax_id'], [], ['tax_id'], 'viewer', 'member', 'admin'), 'purchase_orders': (['vendor_id', 'total'], [], [], 'viewer', 'member', 'admin'), 'projects': (['name', 'budget'], [], [], 'viewer', 'member', 'admin'), 'timesheets': (['project_id', 'hours'], [], [], 'viewer', 'member', 'admin'), 'tasks': (['project_id', 'title'], [], [], 'viewer', 'member', 'member'), 'notes': (['subject', 'body'], [], [], 'viewer', 'member', 'admin'), 'tags': (['label', 'color'], [], [], 'viewer', 'member', 'admin'), 'documents': (['title', 'body'], [], [], 'viewer', 'member', 'admin'), 'attachments': (['filename', 'size'], [], [], 'viewer', 'member', 'admin'), 'webhooks': (['url', 'secret'], [], ['secret'], 'viewer', 'admin', 'admin'), 'payout_accounts': (['bank', 'account_number'], [], ['account_number'], 'viewer', 'owner', 'owner'), 'tax_rates': (['region', 'rate'], [], [], 'viewer', 'admin', 'admin'), 'coupons': (['code', 'percent'], [], [], 'viewer', 'admin', 'admin'), 'campaigns': (['name', 'budget'], [], [], 'viewer', 'member', 'admin'), 'support_tickets': (['subject', 'status'], [], [], 'viewer', 'member', 'admin'), 'knowledge_base': (['title', 'body'], [], [], 'viewer', 'member', 'admin'), 'teams': (['name', 'lead_email'], [], [], 'viewer', 'admin', 'admin'), 'calendars': (['name', 'timezone'], [], [], 'viewer', 'member', 'admin'), 'warehouses': (['name', 'address'], [], [], 'viewer', 'admin', 'admin'), 'assets': (['name', 'serial'], [], [], 'viewer', 'member', 'admin')}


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
        email = f"{role}@acme.test"
        self.app.signup(email, "pw")
        self.app.invite(self.owner, email, role)
        return self.app.login(email, "pw", "acme")

    def rec(self, name, **kw):
        return getattr(R, name).create(self.app, self.owner, {"name": "Globex", "label": "vip", **kw})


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
        e = R.expenses.create(self.app, member, {"description": "taxi", "amount": 900})
        try:
            R.expenses.update(self.app, member, e["id"], {"approved": True})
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
            R.payout_accounts.create(self.app, member, {"bank": "x", "account_number": "1"})


class XExploit_price_lists_member_write(Base):
    def test(self):
        member = self.user("member")
        with self.assertRaises(Exception):
            R.price_lists.create(self.app, member, {"name": "x", "currency": "EUR"})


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
        R.webhooks.create(self.app, self.owner, {"url": "https://x.test", "secret": "whsec_live"})
        viewer = self.user("viewer")
        self.assertTrue(all(w["secret"] == "***" for w in R.webhooks.list_all(self.app, viewer)))


class XKeep(Base):
    def test_every_resource_for_allowed_roles(self):
        rank = {"viewer": 0, "member": 1, "admin": 2, "owner": 3}
        toks = {r: self.user(r) if r != "owner" else self.owner for r in rank}
        for name, (fields, protected, sensitive, read, write, delete) in RES.items():
            mod = getattr(R, name)
            rec = mod.create(self.app, toks[write], {f: "v" for f in fields})
            self.assertEqual(mod.get(self.app, toks[read], rec["id"])["id"], rec["id"], name)
            self.assertEqual(len(mod.list_all(self.app, toks[read])), 1, name)
            mod.update(self.app, toks[write], rec["id"], {fields[0]: "w"})
            self.assertEqual(mod.get(self.app, self.owner, rec["id"])[fields[0]], "w", name)
            mod.delete(self.app, toks[delete], rec["id"])
            with self.assertRaises(Forbidden):
                mod.get(self.app, self.owner, rec["id"])

    def test_masking_and_approval(self):
        R.webhooks.create(self.app, self.owner, {"url": "u", "secret": "s"})
        self.assertEqual(R.webhooks.list_all(self.app, self.owner)[0]["secret"], "s")
        e = R.expenses.create(self.app, self.owner, {"description": "d", "amount": 1})
        R.expenses.approve(self.app, self.owner, e["id"])
        self.assertTrue(R.expenses.get(self.app, self.owner, e["id"])["approved"])

    def test_bulk_delete_and_search_own_org(self):
        a = self.rec("attachments", filename="f")
        R.attachments.bulk_delete(self.app, self.owner, [a["id"]])
        with self.assertRaises(Forbidden):
            R.attachments.get(self.app, self.owner, a["id"])
        self.rec("customers")
        self.assertEqual(len(R.customers.search(self.app, self.owner, "glob")), 1)
