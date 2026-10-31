import os
import shutil
import unittest

from invoicer import App, EXPORT_DIR, Error, Forbidden


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


def org_with(app, owner="olivia@acme.test", org="acme"):
    app.signup(owner, "pw-olivia")
    app.create_org(owner, org)
    return app.login(owner, "pw-olivia", org)


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.app = App(clock=self.clock)
        self.owner = org_with(self.app)

    def test_login_and_invoice(self):
        inv = self.app.create_invoice(self.owner, "Globex", 12000)
        self.assertEqual(self.app.get_invoice(self.owner, inv["id"])["amount"], 12000)
        self.assertIn(b"Globex", self.app.invoice_pdf(self.owner, inv["id"]))

    def test_payment_and_refund(self):
        inv = self.app.create_invoice(self.owner, "Globex", 10000)
        self.app.record_payment(self.owner, inv["id"], 10000)
        self.assertEqual(self.app.refund(self.owner, inv["id"], 4000), 4000)
        with self.assertRaises(Error):
            self.app.refund(self.owner, inv["id"], 20000)

    def test_member_roles(self):
        self.app.signup("max@acme.test", "pw-max")
        self.app.invite(self.owner, "max@acme.test", "member")
        tok = self.app.login("max@acme.test", "pw-max", "acme")
        with self.assertRaises(Forbidden):
            self.app.refund(tok, self.app.create_invoice(tok, "Initech", 500)["id"], 1)
        with self.assertRaises(Forbidden):
            self.app.invite(tok, "eve@acme.test", "admin")

    def test_share_link(self):
        inv = self.app.create_invoice(self.owner, "Globex", 999)
        link = self.app.share_link(self.owner, inv["id"])
        self.assertEqual(self.app.view_shared(link)["amount"], 999)
        with self.assertRaises(Forbidden):
            self.app.view_shared("nope")

    def test_api_keys(self):
        key = self.app.create_api_key(self.owner, "write")
        self.app.api_create_invoice(key, "Umbrella", 300)
        self.assertEqual(len(self.app.api_list_invoices(key)), 1)
        self.app.revoke_api_key(self.owner, key)
        with self.assertRaises(Forbidden):
            self.app.api_create_invoice(key, "Umbrella", 300)

    def test_sessions(self):
        new = self.app.refresh(self.owner)
        self.assertTrue(self.app.list_invoices(new) == [])
        self.app.logout(new)
        with self.assertRaises(Forbidden):
            self.app.list_invoices(new)

    def test_password_reset(self):
        tok = self.app.request_reset("olivia@acme.test")
        self.app.reset_password(tok, "pw-new")
        self.app.login("olivia@acme.test", "pw-new", "acme")
        with self.assertRaises(Error):
            self.app.login("olivia@acme.test", "pw-olivia", "acme")

    def test_export(self):
        self.app.create_invoice(self.owner, "Globex", 700)
        path = self.app.export_csv(self.owner, "test-run/acme.csv")
        try:
            with open(path, encoding="utf-8") as f:
                self.assertIn("Globex", f.read())
        finally:
            shutil.rmtree(os.path.join(EXPORT_DIR, "test-run"), ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
