import unittest
from unittest import mock

from parts import Problem, project
from parts.bom import Row, read_bom
from parts.entry import read_list
from parts.files import Keep
from parts.plan import make
from parts.project import build, look, make_list, to_buy, typed
from parts.store import Store
from tests.helper import WithVault

BOM = '''"Reference","Value","Datasheet","Footprint","Qty","DNP"
"R1,R2,R3","10k","~","Resistor_THT:R_Axial_DIN0207","3",""
"U1","LM358","~","Package_DIP:DIP-8_W7.62mm","1",""
"J1","Conn_01x04","~","","1",""
'''
LIST = "wiki/parts/Parts for Line robot.md"


class Project(WithVault):
    def bom(self, text=BOM, project="Line robot", take=None, boards=None, do=True):
        plan = make_list(Store(self.vault), project, "2026-12-31", kicad=read_bom(text).rows, boards=boards, take=take)
        if do:
            self.save(plan)
        return plan

    def save(self, plan):
        Keep(self.vault).save(plan.changes, "2026-12-31")

    def enter(self, text):
        plan = make(Store(self.vault), read_list(text), "2027-01-02")
        self.assertEqual(plan.problems, [])
        self.save(plan)
        return plan

    def lines(self, plan):
        return [(x.name, x.need, x.have, x.missing) for x in plan.lines]

    def test_what_is_missing(self):
        self.part("Resistor 10k 1/4W", "Resistor 10k 1-4W", have=2)
        plan = self.bom()
        self.assertEqual(self.lines(plan), [("Resistor 10k 1/4W", 3, 2, 1), ("LM358", 1, 0, 1), ("Header 1x4", 1, 0, 1)])
        text = self.read(LIST)
        self.assertIn('project: "[[Line robot]]"\nboards: 1\nbuilt: false\nmissing:\n  - "1x Resistor 10k 1/4W"\n  - "1x LM358"\n  - "1x Header 1x4"\nto_check:\nupdated: 2026-12-31\n', text)
        self.assertIn("| Part | Need | On the board | KiCad |\n|---|---|---|---|\n| [[Resistor 10k 1-4W]] | 3 | R1, R2, R3 | 10k, R_Axial_DIN0207 |\n| LM358 | 1 | U1 |", text)
        self.assertIn('projects:\n  - "[[Line robot]]"', self.read("wiki/parts/Resistor 10k 1-4W.md"))
        self.assertIn("parts-list", self.read("wiki/parts/Missing parts.base"))
        self.assertEqual(self.read("wiki/projects/Line robot.md"), self.files["wiki/projects/Line robot.md"])

    def test_the_same_list_again_changes_nothing(self):
        self.part("Resistor 10k", have=2)
        self.bom(boards=2)
        self.assertEqual(self.bom(do=False).changes, [])

    def test_looking_twice_gives_the_same(self):
        store = Store(self.vault)
        plans = [make_list(store, "Line robot", "2026-12-31", kicad=read_bom(BOM).rows, take={"LM358": "new"}) for _ in range(2)]
        self.assertEqual(plans[0].changes, plans[1].changes)

    def test_boards(self):
        self.part("Resistor 10k", have=5)
        self.assertEqual(self.lines(self.bom(boards=2))[0], ("Resistor 10k", 6, 5, 1))
        self.assertIn("boards: 2\n", self.read(LIST))
        self.assertIn("| 3 | R1", self.read(LIST))

    def test_not_counted_and_not_certain(self):
        self.part("Resistor 10k", have="")
        self.part("LM358N", have=4)
        plan = self.bom()
        self.assertEqual(self.lines(plan)[:2], [("Resistor 10k", 3, None, 0), ("LM358", 1, None, 0)])
        self.assertEqual([p.name for p in plan.lines[1].maybe], ["LM358N"])
        text = self.read(LIST)
        self.assertIn('to_check:\n  - "Resistor 10k: not counted yet"\n  - "LM358: is it LM358N?"\n', text)

    def test_a_choice_is_remembered_for_the_next_board(self):
        self.part("LM358N", have=4)
        self.bom(take={"LM358": "LM358N"})
        self.assertIn('kicad:\n  - "LM358, DIP-8 W7.62mm"'.replace(" W", "_W"), self.read("wiki/parts/LM358N.md"))
        self.assertIn("| [[LM358N]] | 1 | U1 |", self.read(LIST))
        self.assertEqual(self.lines(self.bom(project="Trạm thời tiết"))[1][0], "LM358N")

    def test_a_choice_can_be_changed(self):
        self.part("LM358N", have=4)
        self.part("LM358P", have=4)
        self.bom(take={"LM358": "LM358N"})
        self.bom(take={"LM358N": "LM358P"})
        self.assertNotIn("LM358, DIP", self.read("wiki/parts/LM358N.md"))
        self.assertIn("LM358, DIP", self.read("wiki/parts/LM358P.md"))
        self.assertIn("| [[LM358P]] | 1 |", self.read(LIST))

    def test_none_of_them(self):
        self.part("LM358N", have=4)
        self.save(self.bom(take={"LM358": "new"}, do=False))
        self.assertIn("\nhave: 0\n", self.read("wiki/parts/LM358.md"))
        self.assertIn('projects:\n  - "[[Line robot]]"', self.read("wiki/parts/LM358.md"))
        self.assertIn("| [[LM358]] | 1 | U1 |", self.read(LIST))
        self.assertIn("1x LM358", look(Store(self.vault), "Line robot").missing)

    def test_the_line_that_is_meant(self):
        self.part("Resistor 10k", have=9)
        self.part("Capacitor 100nF 0603", have=4)
        text = "Reference,Value,Footprint\nJ1,100nF,R_0805_2012Metric\nC2,100nF,C_0603_1608Metric\nR1,10k,\nR2,10k,R_0805_2012Metric\n"
        self.save(self.bom(text, take={"10k": "new", "10k, R_0805_2012Metric": "new"}, do=False))
        self.assertEqual(Store(self.vault).trouble, [])
        self.assertIn("| [[Resistor 10k]] | 1 | R1 |", self.read(LIST))
        self.assertIn("| [[Resistor 10k 0805]] | 1 | R2 |", self.read(LIST))

    def test_one_of_another_size(self):
        self.part("Resistor 10k 0603", have=4)
        plan = self.bom("Reference,Value,Footprint\nR1,10k,R_0805_2012Metric\n")
        self.assertEqual((plan.missing, plan.to_check), (["1x Resistor 10k 0805"], ["Resistor 10k 0805: There is one of another size: Resistor 10k 0603."]))

    def test_kicad_and_typed_together(self):
        self.save(make_list(Store(self.vault), "Line robot", "2026-12-31", kicad=read_bom(BOM).rows, add=typed(read_list("2x N20 motor"))))
        self.assertEqual(len(look(Store(self.vault), "Line robot").lines), 4)

    def test_a_choice_without_a_new_file(self):
        self.part("LM358N", have=4)
        self.bom()
        self.save(make_list(Store(self.vault), "Line robot", "2026-12-31", take={"LM358": "LM358N"}))
        self.assertIn("| [[LM358N]] | 1 | U1 |", self.read(LIST))
        self.assertNotIn("is it", self.read(LIST))

    def test_buying_and_using_keeps_the_list_true(self):
        self.part("Resistor 10k", have=2)
        plan = self.bom()
        self.assertEqual(to_buy(plan), "+1x Resistor 10k #Line robot\n+1x LM358 #Line robot\n+1x Header 1x4 #Line robot\n")
        after = self.enter(to_buy(plan))
        self.assertIn("missing:\nto_check:\nupdated: 2027-01-02\n", self.read(LIST))
        self.assertEqual(after.news, ["Line robot: nothing is missing any more."])
        self.assertEqual((after.new, after.changed), (2, 1))
        self.assertEqual(self.enter("-1x LM358").news, ["Line robot is missing 1x LM358."])
        before = self.read(LIST)
        self.assertEqual(self.enter("5x LDR").news, [])
        self.assertEqual(self.read(LIST), before)

    def test_a_part_that_is_new_is_linked_in_the_list(self):
        self.bom()
        plan = self.enter("2x LM358")
        self.assertIn("| [[LM358]] | 1 | U1 |", self.read(LIST))
        self.assertIn('projects:\n  - "[[Line robot]]"', self.read("wiki/parts/LM358.md"))
        self.assertEqual(plan.new, 1)
        self.assertEqual(self.bom(do=False).changes, [])

    def test_the_same_part_twice_in_the_vault(self):
        self.part("LM358", "a", have=1)
        self.part("LM358", "b", have=1)
        self.bom()
        self.enter("5x LDR")
        self.assertIn('"LM358: it has more than one note, put them together in one"', self.read(LIST))

    def test_two_projects_want_the_same(self):
        self.part("ESP32 DevKit", have=1)
        text = "Reference,Value\nU1,ESP32 DevKit\n"
        self.assertEqual(self.bom(text).missing, [])
        self.assertEqual(self.bom(text, "Trạm thời tiết").to_check, ["ESP32 DevKit: Line robot needs 1 too, together 1 too few"])
        self.assertIn("Trạm thời tiết needs 1 too", self.read(LIST))

    def test_many_projects_are_looked_up_once(self):
        """With twenty projects a preview must not take minutes."""
        for n in range(6):
            self.write(f"wiki/projects/Board {n}.md", "")
            self.bom(project=f"Board {n}")
        with mock.patch.object(project, "_lines", side_effect=project._lines) as lines:
            make(Store(self.vault), read_list("5 10k resistor"), "2027-01-02")
        self.assertLessEqual(lines.call_count, 12)

    def test_typed_lists(self):
        plan = make_list(Store(self.vault), "Line robot", "2026-12-31", add=typed(read_list("2x N20 motor\n10 10k resistor")))
        self.save(plan)
        self.assertEqual([(r.name, r.need) for r in plan.lines], [("N20 motor", 2), ("Resistor 10k", 10)])
        self.bom()
        self.assertEqual([x.name for x in look(Store(self.vault), "Line robot").lines], ["N20 motor", "Resistor 10k", "Resistor 10k", "LM358", "Header 1x4"])
        self.save(make_list(Store(self.vault), "Line robot", "2026-12-31", add=typed(read_list("3x N20 motor\n0x 10k resistor"))))
        self.assertEqual([(r.name, r.need) for r in look(Store(self.vault), "Line robot").lines], [("N20 motor", 3), ("Resistor 10k", 3), ("LM358", 1), ("Header 1x4", 1)])
        for text in ("? LDR", "+3 LDR", "LDR", "12 V relay"):
            with self.assertRaises(Problem, msg=text):
                typed(read_list(text))

    def test_one_part_on_two_lines_is_not_counted_twice(self):
        self.part("Resistor 10k", have=4)
        plan = self.bom("Reference,Value,Footprint\nR1,10k,\nR2,10k,R_Axial_DIN0207\nR3-R5,10k,R_Axial_DIN0309\n")
        self.assertEqual([x.missing for x in plan.lines], [0, 0, 1])
        self.assertEqual(plan.missing, ["1x Resistor 10k"])

    def test_edits_by_hand_stay(self):
        self.bom()
        text = self.read(LIST).replace("| LM358 | 1 |", "| LM358 | 2 |").replace("# Parts", "My own words.\n\n# Parts") + "| Battery | 1 |  |  |\n\nAfter it.\n"
        self.write(LIST, text)
        self.assertEqual([(x.name, x.need) for x in look(Store(self.vault), "Line robot").lines][1:], [("LM358", 2), ("Header 1x4", 1), ("Battery", 1)])
        self.bom(BOM.replace('"3"', '"4"').replace("R1,R2,R3", "R1,R2,R3,R4"))
        text = self.read(LIST)
        for words in ("My own words.", "After it.", "| Battery | 1 |", "| 4 | R1, R2, R3, R4 |"):
            self.assertIn(words, text)
        self.assertNotIn("| 2 |", text)

    def test_a_need_that_is_no_number_stays_as_it_is_written(self):
        for odd in ("12345678", "two", "1.5"):
            self.bom()
            self.write(LIST, self.read(LIST).replace("| LM358 | 1 |", f"| LM358 | {odd} |"))
            plan = make_list(Store(self.vault), "Line robot", "2026-12-31", boards=2)
            self.assertIn(f"LM358: “{odd}” at “Need” is not a number", plan.to_check)
            self.save(plan)
            self.assertIn(f"| LM358 | {odd} |", self.read(LIST))

    def test_a_table_as_obsidian_formats_it(self):
        self.part("Relay 5V", "Relay 5V", have=1)
        self.write(LIST, "---\ntags: [parts-list]\nproject: \"[[Line robot]]\"\nboards: 1\nbuilt: false\n---\n| Part         | Need | On the board | KiCad |\n| ------------ | ---- | :----------- | ----- |\n"
                         "| [[Relay 5V\\|the relay]] | 2    |  |       |\n| Odd          | many |              |       |\n| | | | |\n")
        plan = look(Store(self.vault), "Line robot")
        self.assertEqual(self.lines(plan), [("Relay 5V", 2, 1, 1), ("Odd", 0, 0, 0)])
        self.assertIn("many", " ".join(plan.to_check))

    def test_a_column_added_by_hand_stays(self):
        self.bom()
        text = self.read(LIST).replace("| KiCad |", "| KiCad | Shop |").replace("|---|\n", "|---|---|\n").replace("R1, R2, R3 | 10k, R_Axial_DIN0207 |", "R1, R2, R3 | 10k, R_Axial_DIN0207 | red box |")
        self.write(LIST, text + "| Glue | some |  |  | home |\n")
        self.bom(BOM.replace("LM358", "LM393"))
        text = self.read(LIST)
        self.assertIn("| On the board | KiCad | Shop |\n|---|---|---|---|---|\n", text)
        self.assertIn("| 10k, R_Axial_DIN0207 | red box |", text)
        self.assertIn("| Glue | some |  |  | home |", text)

    def test_a_list_without_its_table(self):
        self.bom()
        text = self.read(LIST)
        self.write(LIST, text[:text.index("| Part")])
        self.assertEqual(look(Store(self.vault), "Line robot").to_check, ["the parts list is empty"])
        self.bom()
        self.assertEqual(self.read(LIST).rstrip(), text.rstrip())

    def test_built(self):
        self.part("Resistor 10k", have=10, places=["Box 1"])
        self.part("LM358", have=1)
        self.part("Header 1x4", have="")
        self.bom()
        plan = build(Store(self.vault), "Line robot", "2026-12-31")
        self.assertIn("Header 1x4", " ".join(plan.hints))
        self.save(plan)
        self.assertIn("\nhave: 7\n", self.read("wiki/parts/Resistor 10k.md"))
        self.assertIn("\nhave: 0\n", self.read("wiki/parts/LM358.md"))
        self.assertIn("built: true\nmissing:\nto_check:\n", self.read(LIST))
        self.assertEqual(self.enter("-1x Resistor 10k").news, [])
        with self.assertRaisesRegex(Problem, "already"):
            build(Store(self.vault), "Line robot", "2026-12-31")
        Keep(self.vault).undo()
        Keep(self.vault).undo()
        self.assertIn("\nhave: 10\n", self.read("wiki/parts/Resistor 10k.md"))

    def test_not_built_while_something_is_missing(self):
        self.part("Resistor 10k", have=1)
        self.bom()
        with self.assertRaisesRegex(Problem, "2x Resistor 10k"):
            build(Store(self.vault), "Line robot", "2026-12-31")

    def test_problems(self):
        for name in ("Line robt", ""):
            with self.assertRaises(Problem):
                self.bom(project=name)
        with self.assertRaisesRegex(Problem, "no parts list"):
            look(Store(self.vault), "Line robot")
        with self.assertRaisesRegex(Problem, "LM999"):
            self.bom(take={"LM358": "LM999"})
        with self.assertRaisesRegex(Problem, "XYZ"):
            self.part("LM358N", have=1)
            self.bom(take={"XYZ": "LM358N"})

    def test_undo(self):
        self.part("Resistor 10k", have=2)
        before = self.everything()
        self.bom()
        first = self.everything()
        self.bom(BOM.replace('"R1,R2,R3"', '"R1,R2"').replace('"3"', '"2"'), boards=3)
        self.write(LIST, self.read(LIST) + "\nMy words\n")
        said = Keep(self.vault).undo()
        self.assertEqual(said, [])
        self.assertEqual(self.read(LIST), first[LIST].decode() + "\nMy words\n")
        self.write(LIST, first[LIST])
        Keep(self.vault).undo()
        self.assertEqual(self.everything(), before)

    def test_undo_when_the_table_was_changed_by_hand(self):
        self.bom()
        self.bom(boards=3, text=BOM.replace('"3"', '"4"').replace("R1,R2,R3", "R1,R2,R3,R4"))
        self.write(LIST, self.read(LIST).replace("| LM358 | 1 |", "| LM358 | 7 |"))
        said = Keep(self.vault).undo()
        self.assertIn("table", " ".join(said))
        self.assertIn("| LM358 | 7 |", self.read(LIST))
        self.assertIn("boards: 1\n", self.read(LIST))

    def test_names_that_are_hard_to_write(self):
        rows = [Row("A | B", 1), Row("@odd #name", 2)]
        plan = make_list(Store(self.vault), "Line robot", "2026-12-31", add=rows)
        self.save(plan)
        self.assertEqual([x.name for x in look(Store(self.vault), "Line robot").lines], ["A | B", "@odd #name"])
        self.assertIn("/// ", to_buy(plan))
        self.assertEqual(make(Store(self.vault), read_list(to_buy(plan)), "2026-12-31").problems, [])


if __name__ == "__main__":
    unittest.main()
