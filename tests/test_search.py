import unittest

from parts.search import find
from parts.store import Store
from tests.helper import WithVault


class Finding(WithVault):
    def setUp(self):
        super().setUp()
        self.part("Resistor 10k 1/4W", "Resistor 10k 1-4W", have=25, places=["Hộp 1"], kind="resistor")
        self.part("Resistor 110k", have=2, places=["Box 2"], kind="resistor")
        self.part("Capacitor 100nF", have=0, places=["Box 2"], kind="capacitor")
        self.part("ESP32 DevKit", have=1, projects=["[[Line robot]]"], kind="board", body="\nBought at the market, pins are bent.\n")
        self.part("Cảm biến siêu âm", kind="sensor")
        self.store = Store(self.vault)

    def check(self, words, *names):
        self.assertEqual([p.name for p in find(self.store, words)], list(names), words)

    def test_values(self):
        self.check("10k", "Resistor 10k 1/4W")
        self.check("10 kΩ", "Resistor 10k 1/4W")
        self.check("0.1uF", "Capacitor 100nF")
        self.check("104", "Capacitor 100nF")

    def test_kinds_in_both_languages(self):
        for words in ("resistor", "điện trở", "dien tro", "RESIST"):
            self.check(words, "Resistor 10k 1/4W", "Resistor 110k")
        self.check("điện trở 10k", "Resistor 10k 1/4W")
        self.check("sensor", "Cảm biến siêu âm")
        self.check("cam bien", "Cảm biến siêu âm")

    def test_pieces_of_a_name(self):
        self.check("esp32", "ESP32 DevKit")
        self.check("dev esp", "ESP32 DevKit")

    def test_place_and_project(self):
        self.check("@box 2", "Capacitor 100nF", "Resistor 110k")
        self.check("resistor @hop", "Resistor 10k 1/4W")
        self.check("#line", "ESP32 DevKit")
        self.check("@box 2 #line")

    def test_words_in_the_note_come_last(self):
        self.check("market", "ESP32 DevKit")
        self.check("bent pins", "ESP32 DevKit")

    def test_nothing_gives_everything_in_the_order_of_names(self):
        self.check("", "Cảm biến siêu âm", "Capacitor 100nF", "ESP32 DevKit", "Resistor 10k 1/4W", "Resistor 110k")

    def test_no_match(self):
        self.check("stm32")
        self.check("11k")


if __name__ == "__main__":
    unittest.main()
