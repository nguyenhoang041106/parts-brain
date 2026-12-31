import unittest

from parts.entry import read_list
from parts.plan import make
from parts.sheet import sheet
from parts.store import Store
from tests.helper import WithVault


class Sheet(WithVault):
    def setUp(self):
        super().setUp()
        self.part("Resistor 10k", have=25, places=["Box 1", "Box 2"])
        self.part("LDR", have=2, places=["Box 1"])
        self.part("4 channel relay module", have='""', places=["Box 1"])
        self.part("NTC", have='""')
        self.store = Store(self.vault)

    def test_one_place(self):
        self.assertEqual(sheet(self.store, "box 1"), """/// Put the number in place of each ? and leave the ? where you did not count.

@Box 1
? 4 channel relay module
? LDR /// was 2
? Resistor 10k /// was 25, all places together; also in Box 2
""")

    def test_everything(self):
        text = sheet(self.store)
        self.assertIn("\n@Box 2\n? Resistor 10k /// also in Box 1\n", text)
        self.assertIn("\n@\n? NTC\n", text)

    def test_a_place_that_is_not_there(self):
        self.assertIsNone(sheet(self.store, "Box 7"))

    def test_the_sheet_as_it_is_changes_nothing(self):
        self.assertEqual(make(self.store, read_list(sheet(self.store)), "2026-12-31").changes, [])

    def test_a_name_that_a_list_cannot_hold(self):
        self.part("Shield @home", have=1, places=["Box 1"])
        text = sheet(Store(self.vault), "Box 1")
        self.assertIn("/// Shield @home", text)
        self.assertNotIn("? Shield", text)

    def test_a_filled_sheet(self):
        text = sheet(self.store).replace("? Resistor 10k /// was", "12x Resistor 10k /// was").replace("? Resistor 10k /// also", "9 Resistor 10k /// also").replace("? 4 ch", "3x 4 ch")
        plan = make(self.store, read_list(text), "2026-12-31")
        self.assertEqual(plan.problems, [])
        after = {r.name: r.after for r in plan.rows}
        self.assertEqual((after["Resistor 10k"], after["4 channel relay module"], after["LDR"]), (21, 3, 2))
        self.assertNotIn(b"was 25", b"".join(new for _, _, new in plan.changes))


if __name__ == "__main__":
    unittest.main()
