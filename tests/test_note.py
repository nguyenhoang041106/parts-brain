import unittest

from parts import Problem
from parts.note import Date, Note

FULL = """---
tags: [part, "điện tử"]
part: Resistor 10k   # as typed
have: 25
places:
  - Box 1
  - "Drawer: left"
projects: ["[[Line follower v2]]", '[[Quạt, thông minh]]']
datasheet:
counted: 2026-12-31
---
# Resistor 10k

Bought in Hà Nội.
"""


class Reading(unittest.TestCase):
    def setUp(self):
        self.note = Note(FULL.encode())

    def test_values_as_obsidian_writes_them(self):
        self.assertEqual(self.note.get("tags"), ["part", "điện tử"])
        self.assertEqual(self.note.get("part"), "Resistor 10k")
        self.assertEqual(self.note.get("have"), "25")
        self.assertEqual(self.note.get("places"), ["Box 1", "Drawer: left"])
        self.assertEqual(self.note.get("projects"), ["[[Line follower v2]]", "[[Quạt, thông minh]]"])

    def test_empty_and_missing(self):
        self.assertIsNone(self.note.get("datasheet"))
        self.assertIsNone(self.note.get("nothing"))
        self.assertFalse(self.note.has("nothing"))
        self.assertTrue(self.note.has("datasheet"))

    def test_the_text_below(self):
        self.assertIn("Hà Nội", self.note.body)

    def test_capitals_in_a_property_do_not_matter(self):
        self.assertEqual(Note(b"---\nHave: 3\n---\n").get("have"), "3")

    def test_a_list_over_lines_without_indent(self):
        self.assertEqual(Note(b"---\nplaces:\n- A\n- 'it''s'\nhave: 1\n---\n").get("places"), ["A", "it's"])

    def test_a_note_without_properties(self):
        self.assertIsNone(Note(b"# Only text\n").get("have"))

    def test_escapes(self):
        self.assertEqual(Note(b'---\npart: "a \\"b\\" \\\\ c"\n---\n').get("part"), 'a "b" \\ c')

    def test_what_cannot_be_read_is_said(self):
        for data in (b"\xff\xfe\x00", b"---\nhave: 1\n", b"---\nhave: 1\nhave: 2\n---\n"):
            with self.assertRaises(Problem):
                Note(data)


class Writing(unittest.TestCase):
    def change(self, data, **values):
        note = Note(data)
        for key, value in values.items():
            note.set(key, value)
        return note.data()

    def test_only_that_line_changes(self):
        self.assertEqual(self.change(FULL.encode(), have=12), FULL.replace("have: 25", "have: 12").encode())

    def test_a_list_is_replaced_as_a_whole(self):
        self.assertEqual(self.change(FULL.encode(), places=["Box 2"]),
                         FULL.replace('  - Box 1\n  - "Drawer: left"\n', "  - Box 2\n").encode())

    def test_a_new_property_goes_last(self):
        self.assertEqual(self.change(b"---\nhave: 1\n---\nx", updated=Date("2026-12-31")), b"---\nhave: 1\nupdated: 2026-12-31\n---\nx")

    def test_a_property_can_be_taken_out(self):
        self.assertEqual(self.change(b"---\nhave: 1\nplaces:\n  - A\n---\n", places=Note.ABSENT), b"---\nhave: 1\n---\n")

    def test_windows_line_endings_and_a_mark_at_the_start_stay(self):
        self.assertEqual(self.change(b"\xef\xbb\xbf---\r\nhave: 1\r\n---\r\nx\r\n", have=2, places=["A"]),
                         b"\xef\xbb\xbf---\r\nhave: 2\r\nplaces:\r\n  - A\r\n---\r\nx\r\n")

    def test_everything_written_is_read_the_same(self):
        for text in ("Box 1", "1", "yes", "null", "12:30", "- a", "a # b", "C:\\x", 'say "hi"', "[[Quạt thông minh]]", "Hộp số 1", "@x", "2026-12-31",
                     "1e5", "it's", " ", "a: b", "#x", "50%", "a, b", "*", "10k", "0x1F", "~"):
            data = self.change(b"---\nhave: 1\n---\n", part=text, places=[text, "z"])
            self.assertEqual(Note(data).get("part"), text)
            self.assertEqual(Note(data).get("places"), [text, "z"])

    def test_numbers_and_words_that_look_like_something_else_are_quoted(self):
        for text in ("1", "yes", "null", "1e5", "12:30", "2026-12-31"):
            self.assertIn(f'"{text}"'.encode(), self.change(b"---\na: 1\n---\n", places=[text]))

    def test_a_list_that_ends_on_a_line_of_its_own_is_not_torn(self):
        with self.assertRaises(Problem):
            self.change(b"---\nplaces: [A,\n  B\n]\nhave: 1\n---\n", places=["C"])

    def test_quotes_inside_quotes(self):
        self.assertEqual(Note(b'---\nplaces: ["a \\" # , b", c] # r\n---\n').get("places"), ['a " # , b', "c"])

    def test_an_apostrophe_inside_single_quotes(self):
        self.assertEqual(Note(b"---\nplaces: ['Mum''s box, big # 1', b]\n---\n").get("places"), ["Mum's box, big # 1", "b"])

    def test_a_line_of_notes_between_properties_stays(self):
        data = b"---\n# my own remark\nhave: 1\n\nplaces:\n  - A\n# end\n---\n"
        self.assertEqual(self.change(data, have=3), data.replace(b"have: 1", b"have: 3"))
        self.assertEqual(self.change(data, places=["B"]), data.replace(b"- A", b"- B"))


if __name__ == "__main__":
    unittest.main()
