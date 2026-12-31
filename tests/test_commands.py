import contextlib
import io
import os
import shutil
import subprocess
import sys
import unittest

from parts.commands import main
from tests.helper import WithVault

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Commands(WithVault):
    def run_it(self, *words, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                got = main(list(words))
            except SystemExit as e:
                got = e.code
        self.assertEqual(got, code, out.getvalue())
        return out.getvalue()

    def list(self, text, name="list.txt"):
        path = os.path.join(self.top, name)
        with open(path, "wb") as f:
            f.write(text.encode("utf-8"))
        return path

    def test_check_changes_nothing(self):
        before = self.everything()
        said = self.run_it("check", self.vault, self.list("25 10k resistor @Box 1\n2x LDR"))
        self.assertEqual(self.everything(), before)
        self.assertEqual(sorted(os.listdir(self.top)), ["My vault", "list.txt"])
        for word in ("Resistor 10k", "Box 1", "25", "Nothing was written"):
            self.assertIn(word, said)

    def test_the_whole_way(self):
        before = self.everything()
        path = self.list("25 điện trở 10k @Hộp 1 #line robot\n+3 LDR")
        self.assertIn("2 entries", self.run_it("save", self.vault, path, "--today", "2026-12-31"))
        self.assertIn("counted: 2026-12-31", self.read("wiki/parts/Resistor 10k.md"))
        self.assertIn("Hộp 1", self.run_it("find", self.vault, "10k", "resistor"))
        self.assertIn("? Resistor 10k", self.run_it("sheet", self.vault, "hộp", "1"))
        saved = self.everything()
        self.assertIn("already", self.run_it("save", self.vault, path))
        self.assertEqual(self.everything(), saved)
        self.run_it("save", self.vault, path, "--again")
        self.assertIn("\nhave: 6\n", self.read("wiki/parts/LDR.md"))
        self.run_it("undo", self.vault)
        self.assertEqual(self.everything(), saved)
        self.run_it("undo", self.vault)
        self.assertEqual(self.everything(), before)
        self.assertIn("nothing to undo", self.run_it("undo", self.vault, code=1))

    def test_a_list_that_took_the_last_ones(self):
        self.run_it("save", self.vault, self.list("1x LDR", "a.txt"))
        path = self.list("-1 LDR")
        self.run_it("save", self.vault, path)
        self.assertIn("already", self.run_it("save", self.vault, path))
        self.assertIn("only 0", self.run_it("save", self.vault, path, "--again", code=1))

    def test_a_project_from_the_first_list_to_the_board(self):
        self.run_it("save", self.vault, self.list("2 10k resistor\n4 LM358N"))
        bom = self.list("Reference,Value,Footprint,DNP\n\"R1,R2,R3\",10k,,\nU1,LM358,DIP-8,\nR9,1k,,DNP\n", "robot.csv")
        before = self.everything()
        said = self.run_it("need", self.vault, "line robot", bom)
        for words in ("Resistor 10k", "need 3, have 2, missing 1", "is it LM358N?", "R9 1k: not to be placed", "Nothing was written", "--take"):
            self.assertIn(words, said)
        self.assertEqual(self.everything(), before)
        self.run_it("need", self.vault, "line robot", bom, "--take", "LM358=LM358N", "--save")
        self.assertIn("Line robot is missing 1x Resistor 10k.", self.run_it("need", self.vault))
        buy = self.run_it("buy", self.vault)
        self.assertEqual(buy, "+1x Resistor 10k #Line robot\n")
        self.assertIn("Still missing", self.run_it("built", self.vault, "Line robot", code=1))
        self.assertIn("nothing is missing any more", self.run_it("save", self.vault, self.list(buy)))
        self.assertIn("already", self.run_it("need", self.vault, "Line robot", bom, "--save"))
        self.assertIn("2 parts were taken out", self.run_it("built", self.vault, "Line robot"))
        self.assertIn("\nhave: 3\n", self.read("wiki/parts/LM358N.md"))
        self.assertIn("Line robot is built.", self.run_it("need", self.vault))
        self.assertEqual(self.run_it("buy", self.vault, "Line robot"), "")
        self.run_it("undo", self.vault)
        self.assertIn("\nhave: 4\n", self.read("wiki/parts/LM358N.md"))

    def test_a_typed_list_for_two_boards(self):
        said = self.run_it("need", self.vault, "Line robot", self.list("2x N20 motor"), "--boards", "2", "--save")
        self.assertIn("need 4, have 0, missing 4", said)
        self.assertIn("1 new parts list", said)
        self.assertIn("not a number", self.run_it("need", self.vault, "Line robot", "--boards", "two", code=2))
        self.assertIn("0", self.run_it("need", self.vault, "Line robot", "--boards", "0", code=2))
        self.assertIn("=", self.run_it("need", self.vault, "Line robot", "--take", "LM358", code=1))
        self.assertIn("no parts list", self.run_it("need", self.vault, "Trạm thời tiết", code=1))

    def test_one_project_without_a_note(self):
        for name in ("Line robot", "Gone"):
            self.write(f"wiki/parts/Parts for {name}.md", f'---\ntags: [parts-list]\nproject: "[[{name}]]"\n---\n| Part | Need |\n|---|---|\n| LDR | 2 |\n')
        said = self.run_it("need", self.vault, code=1)
        self.assertIn("Line robot is missing 2x LDR.", said)
        self.assertIn("“[[Gone]]”", said)
        self.assertIn("+2x LDR #Line robot", self.run_it("buy", self.vault, code=1))

    def test_labels(self):
        self.run_it("save", self.vault, self.list("2 10k resistor @Box 1\n4 LDR"))
        to = os.path.join(self.top, "labels.html")
        self.assertIn("1 label", self.run_it("labels", self.vault, "@Box 1", "--to", to))
        with open(to, encoding="utf-8") as f:
            self.assertIn("<b>10k</b>", f.read())
        self.assertIn("2 labels", self.run_it("labels", self.vault, "--to", to, "--size", "38.1x21.2", "--edge", "4.7x10.7", "--gap", "2.5x0", "--skip", "3"))
        self.assertIn("1 label", self.run_it("labels", self.vault, "--places", "--to", to))
        self.assertIn("nothing", self.run_it("labels", self.vault, "relay", "--to", to, code=1))
        mine = self.list("mine", "mine.html")
        self.assertIn("mine.html", self.run_it("labels", self.vault, "--to", mine, code=1))
        with open(mine) as f:
            self.assertEqual(f.read(), "mine")
        self.assertIn("inside the vault", self.run_it("labels", self.vault, "--to", os.path.join(self.vault, "labels.html"), code=1))

    def test_problems(self):
        said = self.run_it("save", self.vault, self.list("5 LDR\n12 V relay"), code=1)
        self.assertIn("Line 2", said)
        self.assertIn("Nothing was written", said)
        self.assertFalse(os.path.exists(os.path.join(self.vault, "wiki/parts")))
        self.assertIn("empty", self.run_it("save", self.vault, self.list("// only this\n"), code=1))
        self.run_it("save", self.vault, os.path.join(self.top, "no.txt"), code=1)
        self.run_it("check", self.top, self.list("1x LDR"), code=1)
        self.run_it("find", self.vault, "x", code=1)
        self.run_it("sheet", self.vault, "Box 7", code=1)

    def test_the_examples(self):
        shutil.copytree(os.path.join(ROOT, "examples", "Made-up vault"), os.path.join(self.top, "ex"))
        self.vault = os.path.join(self.top, "ex")
        self.assertIn("14 new parts", self.run_it("save", self.vault, os.path.join(ROOT, "examples", "first count.txt")))
        self.assertIn("4 changed parts", self.run_it("save", self.vault, os.path.join(ROOT, "examples", "later.txt")))

    def test_the_example_from_kicad(self):
        vault = os.path.join(self.top, "copy")
        shutil.copytree(os.path.join(ROOT, "examples", "Made-up vault"), vault)
        self.run_it("save", vault, os.path.join(ROOT, "examples", "first count.txt"))
        said = self.run_it("need", vault, "Line robot", os.path.join(ROOT, "examples", "line robot from KiCad.csv"), "--save")
        self.assertIn("Saved", said)
        self.assertIn("is missing", said)

    def test_wrong_use(self):
        self.run_it("dance", code=2)
        self.run_it("save", self.vault, code=2)
        self.run_it("save", self.vault, "x", "--today", "31.12.2026", code=2)

    def test_trouble_in_the_vault_is_shown(self):
        self.part("LDR", have="about ten")
        self.assertIn("about ten", self.run_it("find", self.vault, "LDR"))

    def test_folder_and_keep(self):
        keep = os.path.join(self.top, "k")
        self.run_it("save", self.vault, self.list("1x LDR"), "--folder", "my/parts", "--keep", keep)
        self.assertTrue(os.path.exists(os.path.join(self.vault, "my/parts/LDR.md")))
        self.assertTrue(os.path.isdir(keep))

    def test_as_a_program_with_an_old_console(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        got = subprocess.run([sys.executable, os.path.join(ROOT, "parts_brain.py"), "check", self.vault, self.list("1x điện trở 10k @Hộp 1")],
                             capture_output=True, env=env, cwd=self.top)
        self.assertEqual((got.returncode, got.stderr), (0, b""))
        self.assertIn("Hộp 1", got.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
