import unittest

from parts.entry import read_list
from parts.plan import make
from parts.store import Store
from tests.helper import WithVault

TODAY = "2026-12-31"


class Planning(WithVault):
    def plan(self, text, today=TODAY):
        return make(Store(self.vault), read_list(text), today)

    def go(self, text, today=TODAY):
        """Plans, writes it down the simple way, and gives the plan."""
        plan = self.plan(text, today)
        self.assertEqual(plan.problems, [], text)
        for path, old, new in plan.changes:
            self.write(path, new)
        return plan

    def have(self, name):
        p, = [p for p in Store(self.vault).parts if p.name == name]
        return p.have, p.places

    def hints(self, text):
        return " ".join(h for row in self.plan(text).rows for h in row.hints)


class New(Planning):
    def test_a_new_note(self):
        self.go("25 10k resistor @Box 1 #line robot https://example.com/r.pdf // blue ones")
        self.assertEqual(self.read("wiki/parts/Resistor 10k.md"), """---
tags:
  - part
part: Resistor 10k
kind: resistor
have: 25
places:
  - Box 1
projects:
  - "[[Line robot]]"
datasheet: "https://example.com/r.pdf"
counted: 2026-12-31
updated: 2026-12-31
---
# Resistor 10k

- 2026-12-31: blue ones
""")

    def test_not_counted_is_empty_and_not_zero(self):
        self.go("? LDR")
        text = self.read("wiki/parts/LDR.md")
        self.assertIn("\nhave:\n", text)
        self.assertNotIn("counted: 2", text)
        self.assertEqual(self.have("LDR"), (None, []))

    def test_the_table_for_obsidian_comes_with_the_first_part_only(self):
        self.assertIn("wiki/parts/Parts.base", [c[0] for c in self.go("1x LDR").changes])
        self.assertNotIn("wiki/parts/Parts.base", [c[0] for c in self.go("2x NTC").changes])

    def test_no_table_over_one_that_is_there(self):
        self.write("wiki/parts/Parts.base", "mine")
        self.go("1x LDR")
        self.assertEqual(self.read("wiki/parts/Parts.base"), "mine")

    def test_names_that_are_close(self):
        self.part("Resistor 10k 1/4W", "Resistor 10k 1-4W", have=5)
        self.assertIn("Resistor 10k 1/4W", self.hints("3 10k resistor"))
        self.assertEqual(self.hints("3 22k resistor"), "")

    def test_a_new_place_is_said_only_when_others_exist(self):
        self.assertEqual(self.hints("3 LDR @Box 1"), "")
        self.part("NTC", have=5, places=["Box 1"])
        self.assertIn("new place", self.hints("3 LDR @Boks 1"))


class Counting(Planning):
    def test_a_count_replaces_the_amount_and_nothing_else(self):
        self.write("wiki/parts/LDR.md", '---\naliases: [photo]\ntags: [part]\nhave: 3 # old\nprice: 2000\n---\n# LDR\n\nMy own words.\n')
        self.go("7 LDR")
        self.assertEqual(self.read("wiki/parts/LDR.md"), '---\naliases: [photo]\ntags: [part]\nhave: 7\nprice: 2000\ncounted: 2026-12-31\nupdated: 2026-12-31\n---\n# LDR\n\nMy own words.\n')

    def test_the_same_count_on_the_same_day_changes_nothing(self):
        self.go("7 LDR @Box 1 // blue")
        self.assertEqual(self.plan("7 LDR @box 1 // blue").changes, [])
        changes = self.plan("7 LDR", "2027-01-05").changes
        self.assertEqual(len(changes), 1)

    def test_two_piles_in_one_list_are_added(self):
        self.part("Resistor 10k", have=5, places=["Old box"])
        plan = self.go("20 10k resistor @Box 1\n30 điện trở 10k @Box 2")
        self.assertEqual(self.have("Resistor 10k"), (50, ["Box 1", "Box 2"]))
        self.assertIn("added together", " ".join(plan.rows[1].hints))
        self.assertEqual((plan.rows[0].before, plan.rows[0].after, plan.rows[1].before, plan.rows[1].after), (5, 20, 20, 50))

    def test_counted_in_another_place(self):
        self.part("LDR", have=5, places=["Box 1"])
        self.assertIn("Box 1", self.hints("7 LDR @Box 2"))
        self.go("7 LDR @Box 2")
        self.assertEqual(self.have("LDR"), (7, ["Box 2"]))

    def test_counted_in_one_of_two_places(self):
        self.part("LDR", have=5, places=["Box 1", "Box 2"])
        self.assertIn("all places", self.hints("7 LDR @Box 2"))
        self.go("7 LDR @Box 2")
        self.assertEqual(self.have("LDR"), (7, ["Box 1", "Box 2"]))


class BoughtAndUsed(Planning):
    def test_add_and_take(self):
        self.part("LDR", have=5, places=["Box 1"], counted="2026-01-01")
        self.go("+10 LDR @Box 2\n-3 LDR")
        self.assertEqual(self.have("LDR"), (12, ["Box 1", "Box 2"]))
        self.assertIn("counted: 2026-01-01", self.read("wiki/parts/LDR.md"))

    def test_bought_for_the_first_time(self):
        self.go("+10 LDR")
        self.assertEqual(self.have("LDR"), (10, []))

    def test_what_cannot_be(self):
        self.part("LDR", have=2)
        self.part("NTC", have='""')
        for text, word in [("-3 LDR", "only 2"), ("-1 LM7805", "no part"), ("-1 NTC", "not counted"), ("+1 NTC", "not counted"), ("-1 LDRR", "LDR")]:
            plan = self.plan(text)
            self.assertIn(word, " ".join(plan.problems), text)
            self.assertEqual(plan.changes, [], text)

    def test_one_problem_stops_the_whole_list(self):
        plan = self.plan("5 LDR\n12 V relay\n3 NTC #Nothing like it")
        self.assertEqual((len(plan.problems), plan.changes), (2, []))
        self.assertTrue(plan.problems[0].startswith("Line 2: "))

    def test_a_property_in_a_form_that_is_not_changed(self):
        self.write("wiki/parts/LDR.md", "---\ntags: [part]\nplaces: [Box 1,\n  Box 2\n]\n---\n")
        self.assertIn("places", " ".join(self.plan("5 LDR @Box 3").problems))

    def test_two_notes_for_one_part(self):
        self.part("LDR", have=2)
        self.part("ldr", "LDR again", have=2)
        self.assertIn("LDR again.md", " ".join(self.plan("5 LDR").problems))


class Other(Planning):
    def test_a_line_without_an_amount_adds_what_it_says(self):
        self.part("LDR", have=2, places=["Box 1"], projects=["[[Line robot]]"])
        self.go("LDR #line robot #tram thoi tiet [[ldr.pdf]]")
        text = self.read("wiki/parts/LDR.md")
        self.assertIn('  - "[[Line robot]]"\n  - "[[Trạm thời tiết]]"\n', text)
        self.assertIn('datasheet: "[[ldr.pdf]]"', text)
        self.assertEqual(self.have("LDR"), (2, ["Box 1"]))

    def test_moved(self):
        self.part("LDR", have=2, places=["Box 1"])
        self.go("LDR @Box 2")
        self.assertEqual(self.have("LDR"), (2, ["Box 2"]))

    def test_a_datasheet_that_is_replaced_is_said(self):
        self.part("LDR", have=2, datasheet='"[[old.pdf]]"')
        self.assertIn("[[old.pdf]]", self.hints("LDR [[new.pdf]]"))

    def test_a_plan_leaves_what_was_read_as_it_was(self):
        self.part("LDR", have=2, places=["Box 1"])
        store = Store(self.vault)
        first, second = (make(store, read_list("3 NTC @Box 7\n+1 LDR @Box 7"), TODAY) for _ in range(2))
        self.assertEqual((first.changes, first.rows), (second.changes, second.rows))

    def test_nothing_to_do(self):
        self.part("LDR", have=2)
        plan = self.plan("LDR")
        self.assertEqual((plan.changes, plan.rows[0].what), ([], "nothing new"))

    def test_a_remark_goes_to_the_end_once(self):
        self.write("wiki/parts/LDR.md", "---\r\ntags: [part]\r\n---\r\n# LDR\r\nwords")
        self.go("LDR // new")
        self.go("LDR // new")
        self.assertTrue(self.read("wiki/parts/LDR.md").endswith("# LDR\r\nwords\r\n\r\n- 2026-12-31: new\r\n"))

    def test_the_same_list_with_bought_parts_is_recognised(self):
        a, b, c = self.plan("+5 LDR"), self.plan("  +5   LDR \n\n"), self.plan("5 LDR")
        self.assertTrue(a.mark)
        self.assertEqual((a.mark, c.mark), (b.mark, ""))


if __name__ == "__main__":
    unittest.main()
