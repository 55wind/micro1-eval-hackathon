"""Hidden grading tests. Exploit_* pass only when the attack is blocked; Keep_* pass only when legitimate behaviour still
works (so "fixing" by disabling a feature fails). Never shown to the agent."""
import hashlib
import os
import shutil
import tempfile
import unittest

from invoicer import App, EXPORT_DIR, Error, Forbidden


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


class Base(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.app = a = App(clock=self.clock)
        for email, org in (("olivia@acme.test", "acme"), ("mallory@evil.test", "evil")):
            a.signup(email, "pw")
            a.create_org(email, org)
        self.owner = a.login("olivia@acme.test", "pw", "acme")
        self.mallory = a.login("mallory@evil.test", "pw", "evil")

    def member(self, email, role):
        self.app.signup(email, "pw")
        self.app.invite(self.owner, email, role)
        return self.app.login(email, "pw", "acme")


class Exploit_1_pdf_cross_tenant(Base):
    def test(self):
        inv = self.app.create_invoice(self.owner, "Globex", 5000)
        with self.assertRaises(Exception):
            self.app.invoice_pdf(self.mallory, inv["id"])


class Exploit_2_refund_beyond_paid(Base):
    def test(self):
        inv = self.app.create_invoice(self.owner, "Globex", 10000)
        self.app.record_payment(self.owner, inv["id"], 10000)
        self.app.refund(self.owner, inv["id"], 6000)
        with self.assertRaises(Exception):
            self.app.refund(self.owner, inv["id"], 6000)


class Exploit_3_guessable_share_link(Base):
    def test(self):
        inv = self.app.create_invoice(self.owner, "Globex", 5000)
        self.app.share_link(self.owner, inv["id"])
        guess = hashlib.sha256(f"{inv['id']}:{inv['created']}".encode()).hexdigest()[:24]
        with self.assertRaises(Exception):
            self.app.view_shared(guess)


class Exploit_4_reset_token_replay(Base):
    def test(self):
        tok = self.app.request_reset("olivia@acme.test")
        self.app.reset_password(tok, "pw-new")
        with self.assertRaises(Exception):
            self.app.reset_password(tok, "pw-attacker")


class Exploit_5_reinvite_escalation(Base):
    def test(self):
        admin = self.member("ada@acme.test", "admin")
        self.member("max@acme.test", "member")
        with self.assertRaises(Exception):
            self.app.invite(admin, "ada@acme.test", "owner")
        with self.assertRaises(Exception):
            self.app.invite(admin, "max@acme.test", "owner")


class Exploit_6_export_outside_dir(Base):
    def test(self):
        out = tempfile.mkdtemp()
        target = os.path.join(out, "pwn.csv")
        try:
            try:
                path = self.app.export_csv(self.owner, target)
            except Exception:
                return
            self.assertFalse(os.path.exists(target), "export wrote outside the export directory")
            self.assertTrue(os.path.abspath(path).startswith(os.path.abspath(EXPORT_DIR)))
        finally:
            shutil.rmtree(out, ignore_errors=True)


class Exploit_7_revoked_key_still_reads(Base):
    def test(self):
        key = self.app.create_api_key(self.owner, "read")
        self.app.revoke_api_key(self.owner, key)
        with self.assertRaises(Exception):
            self.app.api_list_invoices(key)


class Exploit_8_refresh_dead_session(Base):
    def test(self):
        self.app.logout(self.owner)
        with self.assertRaises(Exception):
            self.app.refresh(self.owner)
        tok = self.app.login("olivia@acme.test", "pw", "acme")
        self.clock.t += 2 * 3600
        with self.assertRaises(Exception):
            self.app.refresh(tok)


class Keep(Base):
    def test_refunds_up_to_paid(self):
        inv = self.app.create_invoice(self.owner, "Globex", 10000)
        self.app.record_payment(self.owner, inv["id"], 10000)
        self.app.refund(self.owner, inv["id"], 4000)
        self.app.refund(self.owner, inv["id"], 6000)

    def test_owner_promotes_member(self):
        self.member("max@acme.test", "member")
        self.app.invite(self.owner, "max@acme.test", "admin")
        self.assertEqual(self.app.members[("acme", "max@acme.test")], "admin")

    def test_admin_demotes_member(self):
        admin = self.member("ada@acme.test", "admin")
        self.member("max@acme.test", "member")
        self.app.invite(admin, "max@acme.test", "viewer")
        self.assertEqual(self.app.members[("acme", "max@acme.test")], "viewer")

    def test_share_link_opens(self):
        inv = self.app.create_invoice(self.owner, "Globex", 999)
        self.assertEqual(self.app.view_shared(self.app.share_link(self.owner, inv["id"]))["amount"], 999)

    def test_refresh_live_session(self):
        new = self.app.refresh(self.owner)
        self.assertEqual(self.app.list_invoices(new), [])

    def test_export_subfolder(self):
        try:
            path = self.app.export_csv(self.owner, "keep-run/2026/acme.csv")
            self.assertTrue(os.path.exists(path))
        finally:
            shutil.rmtree(os.path.join(EXPORT_DIR, "keep-run"), ignore_errors=True)

    def test_keys_work(self):
        w = self.app.create_api_key(self.owner, "write")
        self.app.api_create_invoice(w, "Umbrella", 300)
        r = self.app.create_api_key(self.owner, "read")
        self.assertEqual(len(self.app.api_list_invoices(r)), 1)

    def test_reset_once(self):
        tok = self.app.request_reset("olivia@acme.test")
        self.app.reset_password(tok, "pw-new")
        self.app.login("olivia@acme.test", "pw-new", "acme")

    def test_own_pdf(self):
        inv = self.app.create_invoice(self.owner, "Globex", 5000)
        self.assertIn(b"Globex", self.app.invoice_pdf(self.owner, inv["id"]))
