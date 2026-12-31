import unittest

from parts import Problem
from parts.entry import decode, read_list


def one(text):
    lines = read_list(text)
    assert len(lines) == 1, lines
    return lines[0]


class Amounts(unittest.TestCase):
    def check(self, text, how, amount, name):
        line = one(text)
        self.assertEqual((line.problem, line.how, line.amount, line.part and line.part.name), ("", how, amount, name), text)

    def test_ways_to_write_an_amount(self):
        for text in ("25 10k resistor", "25x 10k resistor", "25 x 10k resistor", "25pcs 10k resistor", "25 cái điện trở 10k", "10k resistor x25", "  25\t10k   resistor "):
            self.check(text, "count", 25, "Resistor 10k")

    def test_bought_and_used(self):
        self.check("+10 10k resistor", "add", 10, "Resistor 10k")
        self.check("-3 10k resistor", "use", 3, "Resistor 10k")
        self.check("−3 10k resistor", "use", 3, "Resistor 10k")

    def test_no_amount(self):
        self.check("? 10k resistor", "", None, "Resistor 10k")
        self.check("10k resistor", "", None, "Resistor 10k")
        self.check("4.7 k resistor", "", None, "Resistor 4.7k")
        self.check("ESP32 DevKit", "", None, "ESP32 DevKit")

    def test_nothing_left_is_an_amount_too(self):
        self.check("0 10k resistor", "count", 0, "Resistor 10k")

    def test_a_number_that_belongs_to_the_name(self):
        self.check("1x 12V relay", "count", 1, "12V relay")
        self.check("2x 555 timer", "count", 2, "555 timer")
        self.check("? 7805 regulator", "", None, "7805 regulator")


class Problems(unittest.TestCase):
    def check(self, text, word):
        line = one(text)
        self.assertIn(word, line.problem, text)
        self.assertIsNone(line.part, text)

    def test_numbers_with_two_meanings(self):
        self.check("12 V relay", "1x 12V relay")
        self.check("10 k resistor", "1x 10k resistor")
        self.check("4 channel relay module", "1x 4 channel")
        self.check("555 timer", "1x 555 timer")
        self.check("20x 4,700 ohm resistor", "4,700")

    def test_amounts_that_are_no_whole_number(self):
        self.check("2.5 wire", "whole")
        self.check("1234567x wire", "many")

    def test_a_name_is_needed(self):
        for text in ("25", "25x", "22 33", "+5", "?", "25 @Box 1", "https://example.com/a.pdf"):
            self.check(text, "name")

    def test_a_dash_with_a_space(self):
        self.check("- 3 10k resistor", "-3")

    def test_two_places(self):
        self.check("3 10k resistor @Box 1 @Box 2", "one place")

    def test_two_datasheets(self):
        self.check("3 LM7805 https://a.example/1.pdf https://a.example/2.pdf", "one datasheet")

    def test_a_very_long_name(self):
        self.check("3 " + "abc " * 60, "long")


class TheRest(unittest.TestCase):
    def test_everything_on_one_line(self):
        line = one("25 10k resistor @Box 1, drawer 2 #Line robot https://example.com/r.pdf // the blue ones, see http://x.example")
        self.assertEqual((line.place, line.projects, line.datasheet, line.remark),
                         ("Box 1, drawer 2", ("Line robot",), "https://example.com/r.pdf", "the blue ones, see http://x.example"))
        self.assertEqual((line.amount, line.part.name, line.number), (25, "Resistor 10k", 1))

    def test_a_place_that_is_a_number(self):
        self.assertEqual((one("3 LDR @12").place, one("3 LDR @12 left").place), ("12", "12 left"))

    def test_three_strokes_are_not_kept(self):
        self.assertEqual(one("? LDR @Box 1 /// was 2 // or so").remark, "")
        self.assertEqual(one("? LDR // kept").remark, "kept")

    def test_any_order(self):
        line = one("25 10k resistor #Line robot @Box #2 [[LM7805.pdf]]")
        self.assertEqual((line.place, line.projects, line.datasheet), ("Box #2", ("Line robot",), "[[LM7805.pdf]]"))

    def test_projects_as_links_and_more_than_one(self):
        self.assertEqual(one("1x ESP32 #[[Line robot]] #Weather station").projects, ("Line robot", "Weather station"))

    def test_an_at_sign_inside_a_word_is_no_place(self):
        self.assertIsNone(one("1x board v2@home").place)

    def test_a_line_with_only_a_place_goes_for_the_lines_below(self):
        lines = read_list("@Box 1\n25 10k resistor\n3 LM7805 @Box 2\n\n// a remark\n#Line robot\n1x ESP32\n@\n2 L298N\n#\n1x LDR")
        self.assertEqual([(x.number, x.part.name, x.place, x.projects) for x in lines],
                         [(2, "Resistor 10k", "Box 1", ()), (3, "LM7805", "Box 2", ()), (7, "ESP32", "Box 1", ("Line robot",)),
                          (9, "L298N", None, ("Line robot",)), (11, "LDR", None, ())])


class SeveralValues(unittest.TestCase):
    def names(self, text):
        return [(x.amount, x.part.name) for x in read_list(text)]

    def test_values_before_the_word(self):
        self.assertEqual(self.names("20x 10k, 22k, 4.7k resistor 1/4W"),
                         [(20, "Resistor 10k 1/4W"), (20, "Resistor 22k 1/4W"), (20, "Resistor 4.7k 1/4W")])

    def test_values_after_the_word(self):
        self.assertEqual(self.names("20 resistors 10k, 22k,47k"), [(20, "Resistor 10k"), (20, "Resistor 22k"), (20, "Resistor 47k")])

    def test_only_values(self):
        self.assertEqual(self.names("5 10k, 22k"), [(5, "Resistor 10k"), (5, "Resistor 22k")])

    def test_a_comma_in_a_name_stays(self):
        self.assertEqual(self.names("2 motor 12V, 100rpm"), [(2, "Motor 12V, 100rpm")])
        self.assertEqual(self.names("2 470uF, 25V capacitor"), [(2, "Capacitor 470uF 25V")])


class Files(unittest.TestCase):
    def test_what_notepad_saves(self):
        for code in ("utf-8", "utf-8-sig", "utf-16"):
            self.assertEqual(decode("20 điện trở 10k\r\n".encode(code)).split(), ["20", "điện", "trở", "10k"])

    def test_something_else(self):
        for data in (b"\xff\x00\x81", "điện".encode("cp1258", "replace") + b"\xf0", b"PK\x03\x04\x00\x00"):
            with self.assertRaises(Problem):
                decode(data)


if __name__ == "__main__":
    unittest.main()
