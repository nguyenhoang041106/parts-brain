import json
import os
import unittest
from unittest import mock
from urllib.parse import quote

try:
    import tkinter
    tkinter.Tk().destroy()
except Exception:
    raise unittest.SkipTest("no window can be opened here") from None

from parts import window
from tests.helper import WithVault


class Window(WithVault):
    def setUp(self):
        super().setUp()
        self.settings = os.path.join(self.top, "settings.json")
        self.asked, self.opened = [], []
        for name in ("askyesno", "showerror"):
            patch = mock.patch.object(window.messagebox, name, lambda title, text, name=name, **k: self.asked.append(text) or self.answer)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(window, "open_link", self.opened.append)
        patch.start()
        self.addCleanup(patch.stop)
        self.answer = True
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"vault": self.vault}, f)
        self.w = self.start()

    def start(self):
        w = window.Window(self.settings)
        self.addCleanup(lambda: w.root.winfo_exists() and w.root.destroy() if w.alive else None)
        w.root.update()
        return w

    def type(self, text):
        self.w.text.delete("1.0", "end")
        self.w.text.insert("1.0", text)
        self.w.root.update()
        self.w.preview()
        self.w.root.update()

    def rows(self, tree):
        return [tree.item(i, "values") for i in tree.get_children()]

    def test_type_look_save_undo(self):
        before = self.everything()
        self.type("25 10k resistor @Box 1\n12 V relay")
        self.assertEqual([r[1] for r in self.rows(self.w.table)], ["new", "problem"])
        self.assertIn("disabled", self.w.save_button.state())
        self.assertIn("1x 12V relay", self.w.said.get())
        self.type("25 10k resistor @Box 1\n1x 12V relay")
        self.assertNotIn("disabled", self.w.save_button.state())
        self.assertEqual(self.everything(), before)
        self.w.save()
        self.assertIn("wiki/parts/Resistor 10k.md", self.everything())
        self.assertEqual(self.w.text.get("1.0", "end").strip(), "")
        self.assertIn("Saved", self.w.said.get())
        self.w.undo()
        self.assertEqual(self.everything(), before)
        self.assertIn("12V relay", self.w.text.get("1.0", "end"))

    def test_a_problem_is_not_told_any_more_once_the_list_is_gone(self):
        self.type("12 V relay")
        self.type("")
        self.assertEqual(self.w.said.get(), "")

    def test_the_preview_comes_by_itself(self):
        self.w.text.insert("1.0", "1x LDR")
        for _ in range(100):
            self.w.root.update()
            self.w.root.after(10)
        self.assertEqual(len(self.rows(self.w.table)), 1)

    def test_a_list_entered_twice(self):
        self.type("+5 LDR")
        self.w.save()
        self.type("+5 LDR")
        self.answer = False
        self.w.save()
        self.assertIn("\nhave: 5\n", self.read("wiki/parts/LDR.md"))
        self.answer = True
        self.w.save()
        self.assertIn("\nhave: 10\n", self.read("wiki/parts/LDR.md"))

    def test_a_list_that_took_the_last_ones(self):
        self.part("LDR", have=1)
        self.w.look()
        self.type("-1 LDR")
        self.w.save()
        self.type("-1 LDR")
        self.assertIn("already entered", self.w.said.get())

    def test_the_vault_changed_since_the_preview(self):
        self.part("LDR", have=5)
        self.w.look()
        self.type("+5 LDR")
        self.part("LDR", have=1)
        self.w.save()
        self.assertIn("look again", self.w.said.get())
        self.assertIn("\nhave: 1\n", self.read("wiki/parts/LDR.md"))
        self.w.save()
        self.assertIn("\nhave: 6\n", self.read("wiki/parts/LDR.md"))

    def test_count_a_place(self):
        self.part("LDR", have=5, places=["Box 1"])
        self.w.look()
        self.w.place.set("Box 1")
        self.w.count()
        self.assertIn("? LDR", self.w.text.get("1.0", "end"))

    def test_find(self):
        self.part("LDR", have=5, places=["Box 1"], datasheet='"https://example.com/l.pdf"')
        self.part("NTC", have=1, datasheet='"[[ntc.pdf]]"')
        self.w.look()
        self.assertEqual(len(self.rows(self.w.found)), 2)
        self.w.words.set("ldr")
        self.w.root.update()
        self.assertEqual(self.rows(self.w.found)[0][:3], ("LDR", "5", "Box 1"))
        self.w.found.selection_set(self.w.found.get_children()[0])
        self.w.open_note()
        self.w.open_sheet()
        self.w.words.set("ntc")
        self.w.root.update()
        self.w.found.selection_set(self.w.found.get_children()[0])
        self.w.open_sheet()
        self.assertTrue(self.opened[0].startswith("obsidian://open?path=") and self.opened[0].endswith(quote(os.path.join("wiki", "parts", "LDR.md"), safe="")), self.opened)
        self.assertEqual(self.opened[1:], ["https://example.com/l.pdf", "obsidian://open?vault=My%20vault&file=ntc.pdf"])

    def test_the_first_start_and_a_wrong_folder(self):
        os.remove(self.settings)
        self.w = self.start()
        self.assertIn("Choose", self.w.said.get())
        with mock.patch.object(window.filedialog, "askdirectory", return_value=self.top):
            self.w.choose()
        self.assertIn("not a vault", self.w.said.get())
        self.assertFalse(os.path.exists(self.settings))
        with mock.patch.object(window.filedialog, "askdirectory", return_value=self.vault):
            self.w.choose()
        with open(self.settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["vault"], self.vault)

    def test_damaged_settings(self):
        with open(self.settings, "w") as f:
            f.write('{"vault": "C:\\Users"}')
        self.w = self.start()
        self.assertIn("settings.json", self.w.said.get())
        with mock.patch.object(window.filedialog, "askdirectory", return_value=self.vault):
            self.w.choose()
        self.assertIn("could not remember", self.w.said.get())
        with open(self.settings) as f:  # what somebody wrote there by hand is not lost
            self.assertIn("Users", f.read())

    def test_settings_saved_by_an_old_notepad(self):
        with open(self.settings, "w", encoding="utf-8-sig") as f:
            json.dump({"vault": self.vault}, f)
        self.assertEqual(self.start().vault_name.get(), self.vault)

    def test_a_fault_in_the_program_is_told(self):
        with mock.patch.object(window, "find", side_effect=RuntimeError("odd")), mock.patch("traceback.print_exception"):
            self.w.words.set("x")
            self.w.root.update()
        self.assertIn("RuntimeError: odd", self.w.said.get())

    def test_closing_with_a_project_that_is_not_saved(self):
        self.open_bom()
        self.answer = False
        self.w.close()
        self.assertTrue(self.w.alive)
        self.w.save_project()
        self.w.close()
        self.assertFalse(self.w.alive)

    def test_closing_with_a_list_that_is_not_saved(self):
        self.type("1x LDR")
        self.answer = False
        self.w.close()
        self.assertTrue(self.w.alive)
        self.answer = True
        self.w.close()
        self.assertFalse(self.w.alive)

    def bom(self, text='Reference,Value,Footprint\n"R1,R2,R3",10k,\nU1,LM358,DIP-8\n'):
        path = os.path.join(self.top, "robot.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def open_bom(self, *text, project="Line robot"):
        self.w.project.set(project)
        self.w.project_chosen()
        with mock.patch.object(window.filedialog, "askopenfilename", lambda **k: self.bom(*text)):
            self.w.open_list()
        self.w.root.update()

    def test_a_project(self):
        self.part("Resistor 10k", have=2)
        self.part("LM358N", have=4)
        self.w.look()
        before = self.everything()
        self.assertEqual(list(self.w.project_box["values"]), ["Line robot", "Trạm thời tiết"])
        self.open_bom()
        self.assertEqual(self.rows(self.w.needs)[0], ("Resistor 10k", "3", "2", "1", "R1, R2, R3", ""))
        self.assertIn("is it LM358N?", self.rows(self.w.needs)[1][5])
        self.assertEqual(self.everything(), before)
        self.assertIn("Nothing is written", self.w.said.get())
        self.w.needs.selection_set(self.w.needs.get_children()[1])
        self.w.root.update()
        self.assertEqual(self.w.meant.get(), "LM358N")
        self.w.take()
        self.assertEqual(self.rows(self.w.needs)[1], ("LM358N", "1", "4", "0", "U1", ""))
        self.w.boards.set("2")
        self.w.root.update()
        self.assertEqual(self.rows(self.w.needs)[0][1:4], ("6", "2", "4"))
        self.w.more.set("2x N20 motor")
        self.w.add_need()
        self.assertEqual(self.rows(self.w.needs)[2][:4], ("N20 motor", "4", "0", "4"))
        self.w.save_project()
        self.assertIn("Saved", self.w.said.get())
        self.assertIn("boards: 2", self.read("wiki/parts/Parts for Line robot.md"))
        self.w.buy()
        self.assertEqual(self.w.root.clipboard_get(), "+4x Resistor 10k #Line robot\n+4x N20 motor #Line robot\n")
        self.w.built()
        self.assertIn("Still missing", self.w.said.get())
        self.type(self.w.root.clipboard_get())
        self.assertIn("nothing is missing", self.w.said.get())
        self.w.save()
        self.w.built()
        self.assertIn("built", self.w.said.get())
        self.assertIn("\nhave: 0\n", self.read("wiki/parts/Resistor 10k.md"))
        for _ in range(3):
            self.w.undo()
        self.assertEqual(self.everything(), before)

    def test_none_of_them_is_the_part(self):
        self.part("LM358N", have=4)
        self.w.look()
        self.open_bom()
        self.w.needs.selection_set(self.w.needs.get_children()[1])
        self.w.root.update()
        self.w.meant.set(self.w.meant_box["values"][-1])
        self.w.take()
        self.w.save_project()
        self.assertIn("\nhave: 0\n", self.read("wiki/parts/LM358.md"))

    def test_another_project_drops_what_was_opened(self):
        self.open_bom()
        self.w.project.set("Trạm thời tiết")
        self.w.project_chosen()
        self.assertEqual(self.rows(self.w.needs), [])
        self.assertIn("no parts list", self.w.said.get())

    def test_problems_with_projects(self):
        self.w.open_list()
        self.assertIn("Choose the project", self.w.said.get())
        self.open_bom("not a list at all, really\n")
        self.assertIn("Line 1", self.w.said.get())
        self.w.boards.set("many")
        self.w.more.set("2x LDR")
        self.w.add_need()
        self.assertIn("Boards", self.w.said.get())
        self.w.boards.set("1")
        self.w.root.update()
        self.assertEqual(len(self.rows(self.w.needs)), 1)
        self.w.take()
        self.assertIn("Choose a line", self.w.said.get())
        self.w.project.set("Nothing like it")
        self.w.project_chosen()
        self.assertIn("Nothing like it", self.w.said.get())
        for do in (self.w.save_project, self.w.buy, self.w.built):
            do()

    def test_labels(self):
        self.part("Resistor 10k", places=["Box 1"])
        self.w.look()
        self.w.words.set("10k")
        self.w.print_labels()
        self.assertEqual(self.opened, [os.path.join(self.top, "labels.html")])
        with open(self.opened[0], encoding="utf-8") as f:
            self.assertIn("<b>10k</b>", f.read())
        self.w.size.set("38x20")
        self.w.print_places()
        with open(self.settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["labels"]["size"], "38x20")
        self.w.size.set("wide")
        self.w.print_labels()
        self.assertIn("50x20", self.w.said.get())

if __name__ == "__main__":
    unittest.main()
