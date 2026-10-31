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
