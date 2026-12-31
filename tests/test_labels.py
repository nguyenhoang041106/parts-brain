import re
import unittest

from parts import Problem
from parts.labels import Sheet, for_parts, for_places, html, width
from parts.store import Store
from tests.helper import WithVault


class Labels(WithVault):
    def test_words_on_a_label(self):
        self.part("Resistor 4.7k 1/4W", "a", places=["Box 1", "Hộp 2"], have=3)
        self.part("ESP32 DevKit", "b")
        store = Store(self.vault)
        self.assertEqual(for_parts(store.parts), [("4.7k", "Resistor 1/4W", "Box 1, Hộp 2"), ("ESP32 DevKit", "", "")])
        self.assertEqual(for_places(store), [("Box 1", "", ""), ("Hộp 2", "", "")])

    def test_how_many_fit(self):
        self.assertEqual((Sheet().across, Sheet().down), (3, 13))
        avery = Sheet("38.1x21.2", "4.7x10.7", "2.5x0")
        self.assertEqual((avery.across, avery.down), (5, 13))
        text = html([(str(n), "", "") for n in range(70)], avery)
        self.assertEqual((text.count('class="page"'), text.count('class="label"')), (2, 70))

    def test_the_first_ones_are_used_up(self):
        text = html([("A", "", "")], Sheet("50x20", "10x10"), skip=4)
        self.assertIn("left:60mm;top:30mm", text)
        self.assertEqual(html([("A", "", "")], Sheet(), skip=45).count('class="page"'), 1)

    def test_the_sheet_ends_where_paper_ends(self):
        for size, edge, gap in (("50x20", "10x10", "0x0"), ("210x297", "0x0", "0x0"), ("63.5x38.1", "7.2x15.1", "2.5x0"), ("10x5", "3x3", "1x1")):
            sheet = Sheet(size, edge, gap)
            for x, y in sheet.spots():
                self.assertLessEqual(round(x + sheet.wide, 3), 210)
                self.assertLessEqual(round(y + sheet.high, 3), 297)

    def test_wrong_sizes(self):
        for size, edge, gap in (("50", "10x10", "0x0"), ("300x20", "0x0", "0x0"), ("50x20", "200x0", "0x0"), ("0x5", "0x0", "0x0"), ("50x20", "x", "0x0"), ("4x2", "0x0", "0x0")):
            with self.assertRaises(Problem, msg=(size, edge, gap)):
                Sheet(size, edge, gap)
        with self.assertRaises(Problem):
            html([], Sheet())

    def test_a_comma_as_written_in_vietnamese(self):
        self.assertEqual(Sheet("38,1 x 21,2").wide, 38.1)

    def test_every_word_fits(self):
        names = ["10k", "Cảm biến siêu âm HC-SR04 loại 5V có giá đỡ", "W" * 60, "ESP32-WROOM-32E-N16R8", "M" * 119, "a b " * 25]
        for size in ("50x20", "38.1x21.2", "20x10", "10x5"):
            sheet = Sheet(size)
            for name in names:
                text = html([(name, "Resistor 1/4W", "Ngăn kéo số 3, bên trái")], sheet)
                high = 0
                for font, words in re.findall(r'<p[^>]*font-size:([\d.]+)mm[^>]*>(.*?)</p>', text):
                    for line in words.split("<br>"):
                        self.assertLessEqual(width(line, "<b>" in line) * float(font), sheet.wide - 2, (size, name))
                        high += float(font) * 1.2
                self.assertLessEqual(high, sheet.high - 1, (size, name))

    def test_wide_letters(self):
        self.assertGreater(width("ươ"), width("uo"))
        self.assertGreater(width("M"), width("m") - 0.01)

    def test_a_word_is_not_cut_in_two(self):
        self.assertIn("<b>Breadboard</b>", html([("Breadboard", "", "Bàn")], Sheet("38.1x21.2")))

    def test_signs_with_a_meaning_in_html(self):
        text = html([("<b>x</b> & \"y\"", "", "")], Sheet())
        self.assertIn("&lt;b&gt;x&lt;/b&gt; &amp;", text)


if __name__ == "__main__":
    unittest.main()
