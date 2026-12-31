import unittest

from parts.bom import Row
from parts.match import match
from parts.names import read_name


class Part:
    def __init__(self, name, *kicad):
        self.named, self.name, self.labels, self.stem = read_name(name), read_name(name).name, list(kicad), read_name(name).name.replace("/", "-")


def look(name, *have, label="", link=""):
    found = match([p if isinstance(p, Part) else Part(p) for p in have], Row(name, 1, "", label, link))
    return found.part.name if found.part else [p.name for p in found.maybe]


class Match(unittest.TestCase):
    def test_the_same_name(self):
        self.assertEqual(look("Resistor 10k", "Resistor 10k", "Resistor 10k 0805"), "Resistor 10k")
        self.assertEqual(look("LM7805 TO220", "LM7805 TO220"), "LM7805 TO220")

    def test_one_that_says_more(self):
        self.assertEqual(look("Resistor 10k", "Resistor 10k 1/4W", "Resistor 22k 1/4W"), "Resistor 10k 1/4W")
        self.assertEqual(look("Resistor 10k", "Resistor 10k 1/4W", "Resistor 10k 1/2W"), ["Resistor 10k 1/2W", "Resistor 10k 1/4W"])
        self.assertEqual(look("Resistor 10k", "Resistor 10k 1/2W", "Resistor 10k 1/4W"), ["Resistor 10k 1/2W", "Resistor 10k 1/4W"])

    def test_one_that_says_something_else(self):
        self.assertEqual(look("Capacitor 100uF 25V", "Capacitor 100uF 16V"), ["Capacitor 100uF 16V"])

    def test_sizes(self):
        self.assertEqual(look("Resistor 10k 0805", "Resistor 10k 0603"), [])
        self.assertIn("another size", match([Part("Resistor 10k 0603")], Row("Resistor 10k 0805", 1)).say)
        self.assertEqual(look("Resistor 10k 0805", "Resistor 10k", "Resistor 10k 0603"), ["Resistor 10k"])
        self.assertEqual(look("Resistor 10k", "Resistor 10k 0805"), ["Resistor 10k 0805"])
        self.assertEqual(look("Resistor 10k 0805", "Resistor 10k 1% 0805", "Resistor 10k"), "Resistor 10k 1% 0805")

    def test_other_parts_are_only_suggested(self):
        self.assertEqual(look("LM358", "LM358N", "LM317"), ["LM358N"])
        self.assertEqual(look("ESP32-WROOM-32", "ESP32 DevKit", "ESP8266"), ["ESP32 DevKit"])
        self.assertEqual(look("LED", "LED red 5mm", "Relay"), ["LED red 5mm"])
        self.assertEqual(look("BC547", "BC557"), [])
        self.assertEqual(look("Resistor 10k", "Potentiometer 10k", "Capacitor 10nF"), [])

    def test_what_was_chosen_before(self):
        self.assertEqual(look("LM358", "LM358N", Part("LM358 DIP", "LM358, DIP-8"), label="LM358, DIP-8"), "LM358 DIP")
        self.assertEqual(look("LM358", Part("A", "LM358, X"), Part("B", "LM358, X"), label="LM358, X"), ["A", "B"])

    def test_a_link_goes_first(self):
        self.assertEqual(look("Resistor 10k", "Resistor 10k", "Resistor 10k 1/4W", link="Resistor 10k 1-4W"), "Resistor 10k 1/4W")
        self.assertEqual(look("Resistor 10k", "Resistor 10k", link="gone"), "Resistor 10k")


if __name__ == "__main__":
    unittest.main()
