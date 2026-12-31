import os
import unittest

from parts import Problem
from parts.store import Store
from tests.helper import WithVault


class Reading(WithVault):
    def test_a_part(self):
        self.part("Resistor 10k", have=25, places=["Box 1", "Hộp 2"], projects=["[[Line robot]]"], datasheet='"[[r.pdf]]"')
        p, = Store(self.vault).parts
        self.assertEqual((p.path, p.name, p.kind, p.have, p.places, p.projects, p.datasheet),
                         ("wiki/parts/Resistor 10k.md", "Resistor 10k", "resistor", 25, ["Box 1", "Hộp 2"], ["[[Line robot]]"], "[[r.pdf]]"))

    def test_values_that_were_written_by_hand(self):
        self.write("wiki/parts/LDR.md", '---\ntags: part\nplaces: Box 1\nprojects: "[[Line robot]]"\nhave: "3"\n---\n')
        p, = Store(self.vault).parts
        self.assertEqual((p.name, p.have, p.places, p.projects), ("LDR", 3, ["Box 1"], ["[[Line robot]]"]))

    def test_a_note_that_is_no_part_is_left_out(self):
        self.write("wiki/parts/How I sort.md", "# Sorting\n")
        self.write("wiki/parts/Other.md", "---\ntags: [idea]\n---\n")
        s = Store(self.vault)
        self.assertEqual((s.parts, s.trouble), ([], []))

    def test_trouble_is_told_and_does_not_stop(self):
        self.write("wiki/parts/A.md", b"---\ntags: [part]\n---\n\xff\xfe\x00")
        self.write("wiki/parts/B.md", "---\ntags: [part]\nhave: 3\nhave: 4\n---\n")
        self.part("LDR", have="about ten")
        self.part("Resistor 10k", have=1)
        self.part("10k resistor", have=2)
        s = Store(self.vault)
        self.assertEqual(sorted(p.name for p in s.parts), ["LDR", "Resistor 10k", "Resistor 10k"])
        said = " ".join(s.trouble)
        for word in ("A.md", "UTF-8", "B.md", "twice", "about ten", "10k resistor.md", "same part"):
            self.assertIn(word, said)

    def test_a_vault_without_wiki(self):
        os.rename(os.path.join(self.vault, "wiki"), os.path.join(self.vault, "notes"))
        self.assertEqual(Store(self.vault).folder, "parts")

    def test_another_folder(self):
        self.assertEqual(Store(self.vault, "stuff/parts").folder, "stuff/parts")
        for wrong in ("../out", "/abs", "C:\\x", ".obsidian/parts", ""):
            with self.assertRaises(Problem, msg=wrong):
                Store(self.vault, wrong if wrong else " ")

    def test_no_vault(self):
        with self.assertRaises(Problem):
            Store(os.path.join(self.top, "nothing"))
        with self.assertRaises(Problem):
            Store(self.top)


class Finding(WithVault):
    def test_a_project_without_accents_and_capitals(self):
        s = Store(self.vault)
        self.assertEqual(s.project("line ROBOT"), "[[Line robot]]")
        self.assertEqual(s.project("tram thoi tiet"), "[[Trạm thời tiết]]")

    def test_the_start_of_a_name_is_enough_if_only_one_fits(self):
        self.assertEqual(Store(self.vault).project("line"), "[[Line robot]]")
        self.write("wiki/projects/Line plotter.md", "")
        with self.assertRaisesRegex(Problem, "Line plotter.*Line robot"):
            Store(self.vault).project("line")

    def test_a_project_that_is_not_there(self):
        with self.assertRaisesRegex(Problem, "Line robot"):
            Store(self.vault).project("Lime robot")

    def test_a_project_note_in_another_folder(self):
        self.write("wiki/courses/Course bot.md", "")
        self.assertEqual(Store(self.vault).project("course bot"), "[[Course bot]]")

    def test_two_notes_of_one_name(self):
        self.write("wiki/archive/Line robot.md", "")
        self.assertEqual(Store(self.vault).project("line robot"), "[[wiki/projects/Line robot|Line robot]]")

    def test_a_place_keeps_the_spelling_it_has(self):
        self.part("LDR", have=1, places=["Hộp 1"])
        s = Store(self.vault)
        self.assertEqual(s.place("hop 1"), ("Hộp 1", False))
        self.assertEqual(s.place("Box 9"), ("Box 9", True))

    def test_a_new_note_never_takes_the_name_of_another(self):
        self.write("wiki/concepts/capacitor 100nf.md", "")
        s = Store(self.vault)
        self.assertEqual(s.new_path("Resistor 10k 1/4W"), "wiki/parts/Resistor 10k 1-4W.md")
        self.assertEqual(s.new_path("Capacitor 100nF"), "wiki/parts/Capacitor 100nF (part).md")
        self.assertEqual(s.new_path("Capacitor 100nF"), "wiki/parts/Capacitor 100nF (part 2).md")
        self.assertEqual(s.new_path("CON"), "wiki/parts/CON (part).md")
        self.assertEqual(s.new_path('A: "b" #1 [x]?.'), "wiki/parts/A b 1 x.md")


if __name__ == "__main__":
    unittest.main()
