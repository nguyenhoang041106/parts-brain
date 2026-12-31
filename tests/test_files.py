import json
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

from parts import Problem, files
from parts.files import Keep
from tests.helper import WithVault

DAY = "2026-12-31"
LDR = "wiki/parts/LDR.md"
OLD = b"---\ntags: [part]\nhave: 5 # as it was\n---\nwords\n"
NEW = b"---\ntags: [part]\nhave: 7\ncounted: 2026-12-31\n---\nwords\n"


class Saving(WithVault):
    def setUp(self):
        super().setUp()
        self.write(LDR, OLD)
        self.before = self.everything()
        self.keep = Keep(self.vault)
        self.changes = [(LDR, OLD, NEW), ("wiki/parts/NTC.md", None, b"new")]

    def test_the_folder_is_beside_the_vault(self):
        self.assertEqual(self.keep.folder, os.path.join(self.top, "My vault - parts undo"))
        self.assertFalse(os.path.exists(self.keep.folder))

    def test_a_folder_inside_the_vault_is_refused(self):
        with self.assertRaises(Problem):
            Keep(self.vault, os.path.join(self.vault, "keep"))

    def test_save_and_undo(self):
        date = os.stat(os.path.join(self.vault, LDR)).st_mtime_ns
        self.keep.save(self.changes, DAY)
        self.assertEqual(self.everything(), {**self.before, LDR: NEW, "wiki/parts/NTC.md": b"new"})
        self.keep.undo()
        self.assertEqual(self.everything(), self.before)
        self.assertEqual(os.stat(os.path.join(self.vault, LDR)).st_mtime_ns, date)
        with self.assertRaisesRegex(Problem, "nothing to undo"):
            self.keep.undo()

    def test_undo_takes_a_new_folder_away_too(self):
        self.keep.save([("parts/a/NTC.md", None, b"new")], DAY)
        self.keep.undo()
        self.assertFalse(os.path.exists(os.path.join(self.vault, "parts")))

    def test_undo_twice_goes_back_two_saves(self):
        self.keep.save(self.changes[:1], DAY)
        self.keep.save([(LDR, NEW, b"third")], DAY)
        self.keep.undo()
        self.assertEqual(self.everything()[LDR], NEW)
        self.keep.undo()
        self.assertEqual(self.everything(), self.before)

    def test_undo_keeps_what_was_written_since(self):
        self.keep.save(self.changes, DAY)
        self.write(LDR, NEW.replace(b"words", b"words of mine"))
        self.write("wiki/parts/NTC.md", "new and mine")
        said = " ".join(self.keep.undo())
        self.assertEqual(self.everything()[LDR], OLD.replace(b"words", b"words of mine"))
        self.assertEqual(self.everything()["wiki/parts/NTC.md"], b"new and mine")
        self.assertIn("NTC.md", said)

    def test_undo_leaves_a_count_that_was_changed_by_hand(self):
        self.keep.save(self.changes, DAY)
        self.write(LDR, NEW.replace(b"have: 7", b"have: 9"))
        said = " ".join(self.keep.undo())
        self.assertEqual(self.everything()[LDR], b"---\ntags: [part]\nhave: 9\n---\nwords\n")
        self.assertIn("have", said)

    def test_undo_of_a_note_that_is_gone(self):
        self.keep.save(self.changes, DAY)
        os.remove(os.path.join(self.vault, LDR))
        self.assertIn("LDR.md", " ".join(self.keep.undo()))
        self.assertNotIn(LDR, self.everything())

    def test_a_note_that_changed_meanwhile_stops_everything(self):
        self.write("wiki/parts/B.md", "other")
        with self.assertRaisesRegex(Problem, "B.md.*Nothing was changed"):
            self.keep.save([*self.changes, ("wiki/parts/B.md", b"expected", b"x")], DAY)
        self.assertEqual(self.everything(), {**self.before, "wiki/parts/B.md": b"other"})
        with self.assertRaises(Problem):
            self.keep.undo()

    def test_a_new_note_never_lands_on_another(self):
        self.write("wiki/parts/NTC.md", "mine")
        with self.assertRaises(Problem):
            self.keep.save(self.changes, DAY)
        self.assertEqual(self.everything(), {**self.before, "wiki/parts/NTC.md": b"mine"})

    def test_a_read_only_note(self):
        os.chmod(os.path.join(self.vault, LDR), 0o444)
        with mock.patch("os.access", return_value=False), self.assertRaisesRegex(Problem, "read-only"):
            self.keep.save(self.changes, DAY)
        self.assertEqual(self.everything(), self.before)

    def test_a_note_that_windows_holds(self):
        self.write("wiki/parts/Z.md", "z")
        before, real, path = self.everything(), os.replace, os.path.join(self.vault, "wiki", "parts", "Z.md")

        def held(a, b):
            if b == path:
                raise PermissionError(13, "Access is denied")
            real(a, b)
        with mock.patch("os.replace", held), self.assertRaisesRegex(Problem, "Z.md.*another program.*Nothing was changed"):
            self.keep.save([*self.changes, ("wiki/parts/Z.md", b"z", b"zz")], DAY)
        self.assertEqual(self.everything(), before)

    def test_a_drive_without_second_names(self):
        with mock.patch("os.link", side_effect=OSError(1, "no")):
            self.keep.save(self.changes, DAY)
            self.assertEqual(self.everything()[LDR], NEW)
            self.keep.undo()
            self.assertEqual(self.everything(), self.before)
            self.write("wiki/parts/NTC.md", "mine")
            with self.assertRaises(Problem):
                self.keep.save(self.changes, DAY)
        self.assertEqual(self.everything(), {**self.before, "wiki/parts/NTC.md": b"mine"})

    def test_a_late_save_is_not_lost(self):
        real, path = os.replace, os.path.join(self.vault, LDR)

        def late(a, b):
            if b == path and "ready" in a:
                with open(path, "wb") as f:  # Obsidian writes in the same file, a moment too late to be seen
                    f.write(b"typed just now")
            real(a, b)
        with mock.patch("os.replace", late), self.assertRaises(Problem):
            self.keep.save(self.changes, DAY)
        self.assertEqual(self.everything(), {**self.before, LDR: b"typed just now"})

    def test_a_list_that_was_entered(self):
        self.keep.save(self.changes, DAY, "abc")
        self.assertEqual((self.keep.entered("abc"), self.keep.entered("x"), self.keep.entered("")), (DAY, None, None))
        self.keep.undo()
        self.assertIsNone(self.keep.entered("abc"))

    def test_another_vault_with_the_same_folder(self):
        self.keep.save(self.changes, DAY)
        os.makedirs(os.path.join(self.top, "Other"))
        with self.assertRaises(Problem):
            Keep(os.path.join(self.top, "Other"), self.keep.folder).undo()

    def test_a_damaged_record_is_left_out(self):
        self.keep.save(self.changes, DAY)
        with open(os.path.join(self.keep.folder, "9999.json"), "w") as f:
            f.write("{")
        self.keep.undo()
        self.assertEqual(self.everything(), self.before)

    def test_stopped_at_any_moment(self):
        """The program is ended before each step in turn. The next start puts everything right."""
        script = """
import os, sys
sys.path.insert(0, sys.argv[1])
from parts.files import Keep
left = [int(sys.argv[3])]
def counted(real):
    def f(*a, **k):
        if left[0] == 0: os._exit(9)
        left[0] -= 1
        return real(*a, **k)
    return f
for n in ("link", "replace", "fsync", "remove", "makedirs", "rmdir"):
    setattr(os, n, counted(getattr(os, n)))
keep = Keep(sys.argv[2])
if sys.argv[4] == "save":
    keep.save([(%r, %r, %r), ("wiki/new/NTC.md", None, b"new")], "2026-12-31")
else:
    keep.undo()
""" % (LDR, OLD, NEW)
        root = os.path.dirname(os.path.dirname(os.path.abspath(files.__file__)))
        after = {**self.before, LDR: NEW, "wiki/new/NTC.md": b"new"}

        def run(step, what):
            return subprocess.run([sys.executable, "-c", script, root, self.vault, str(step), what]).returncode
        stops = 0
        for what in ("save", "undo"):
            for step in range(99):
                if what == "undo" and self.everything() == self.before:
                    self.assertEqual(run(-1, "save"), 0)
                code = run(step, what)
                self.keep.recover()
                now = self.everything()
                self.assertIn(now, (self.before, after), (what, step))
                left = os.listdir(self.keep.folder) if os.path.isdir(self.keep.folder) else []
                self.assertFalse([n for n in left if n.endswith(".tmp")], (what, step))
                if code == 0:
                    break
                stops += 1
                if now == after and what == "save":
                    self.keep.undo()
                    self.assertEqual(self.everything(), self.before)
        self.assertGreater(stops, 15)

    def test_undo_after_a_stop_takes_back_only_what_was_begun(self):
        self.keep.save([(LDR, OLD, NEW)], DAY)
        first = self.everything()
        name, record = next(self.keep._records())
        self.write(LDR, b"half")
        self.keep._write_record("0002.json", {**record, "state": "started", "files": [{**record["files"][0], "old": files._pack(NEW), "new": files._pack(b"half")}]})
        self.assertIn("interrupted", " ".join(self.keep.undo()))
        self.assertEqual(self.everything(), first)

    def test_two_at_once(self):
        self.keep.save(self.changes[:1], DAY)
        with self.keep.alone(), self.assertRaisesRegex(Problem, "busy"):
            Keep(self.vault).undo()


if __name__ == "__main__":
    unittest.main()
