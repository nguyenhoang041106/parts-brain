import unittest

from parts.names import close, fold, read_name


def name(text):
    return read_name(text).name


def same(a, b):
    return read_name(a).key == read_name(b).key


class Values(unittest.TestCase):
    def test_a_resistor_gets_one_name_however_it_is_written(self):
        for text in ("10k resistor", "Resistor 10K", "10 kΩ resistors", "resistor 10kohm", "10000R resistor", "điện trở 10k",
                     "dien tro 10k", "10k", "10K ohm resistor", "resistor 10,0k", "0.01M resistor"):
            self.assertEqual(name(text), "Resistor 10k", text)

    def test_values_with_the_letter_as_the_point(self):
        self.assertEqual(name("4k7 resistor"), "Resistor 4.7k")
        self.assertEqual(name("2R2 resistor"), "Resistor 2.2R")
        self.assertEqual(name("1M5"), "Resistor 1.5M")
        self.assertEqual(name("4n7 capacitor"), "Capacitor 4.7nF")
        self.assertEqual(name("4,7k resistor"), "Resistor 4.7k")

    def test_a_plain_number_with_the_word_resistor_is_ohms(self):
        self.assertEqual(name("330 resistor"), "Resistor 330R")
        self.assertEqual(name("330 ohm"), "Resistor 330R")

    def test_capacitors(self):
        for text in ("100nF capacitor", "0.1uF cap", "0,1µF", "100n capacitor", "tụ 100nF", "capacitor 104", "tụ 104"):
            self.assertEqual(name(text), "Capacitor 100nF", text)
        self.assertEqual(name("1000uF 16V electrolytic capacitor"), "Capacitor 1000uF 16V electrolytic")
        self.assertEqual(name("tụ hoá 1000uF 16V"), "Capacitor 1000uF 16V electrolytic")
        self.assertEqual(name("tụ gốm 22pF"), "Capacitor 22pF ceramic")

    def test_inductors(self):
        self.assertEqual(name("coil 100uH"), "Inductor 100uH")
        self.assertEqual(name("cuộn cảm 4u7H"), "Inductor 4.7uH")

    def test_the_rest_of_the_name_stays(self):
        self.assertEqual(name("0805 resistor 10k 1%"), "Resistor 10k 0805 1%")
        self.assertEqual(name("10k 0.25W resistor"), "Resistor 10k 1/4W")
        self.assertEqual(name("10k 0805"), "Resistor 10k 0805")
        self.assertEqual(name("100R 1/4W 5%"), "Resistor 100R 1/4W 5%")
        self.assertEqual(name("tụ 470uF/25V"), "Capacitor 470uF 25V")

    def test_different_values_are_different_parts(self):
        for a, b in (("10k resistor", "1k resistor"), ("10k resistor", "10k potentiometer"), ("10k resistor", "10R resistor"),
                     ("10uF", "10nF"), ("10k 0805", "10k 0603"), ("LM7805", "LM7806")):
            self.assertFalse(same(a, b), (a, b))


class OtherParts(unittest.TestCase):
    def test_other_names_stay_as_typed(self):
        for text in ("ESP32 DevKit V1", "TB6612FNG motor driver", "Cảm biến siêu âm HC-SR04", "12V relay", "M3 screw 10mm", "555 timer",
                     "7805 regulator", "Joystick 10k", "XH-M401 10A", "LED red 5mm", "Resistor kit", "Zener diode 5.1V"):
            self.assertEqual(name(text), text)

    def test_the_first_letter_becomes_a_capital(self):
        self.assertEqual(name("breadboard  830   holes"), "Breadboard 830 holes")
        self.assertEqual(name("nRF24L01"), "nRF24L01")  # capitals inside: spelled on purpose

    def test_the_same_part_in_another_spelling(self):
        for a, b in (("HC-SR04", "hc sr04"), ("esp32 devkit v1", "ESP32-DevKit V1"), ("LED red 5mm", "red led 5 mm"),
                     ("12V relay", "rơ le 12 V"), ("LEDs red", "LED red"), ("M3 screws", "M3 screw"), ("module rơ-le 5V", "5V relay module"), ("động cơ 6V", "6V motor"), ("10k potentiometer", "biến trở 10K")):
            self.assertTrue(same(a, b), (a, b))

    def test_the_same_kind_is_not_the_same_part(self):
        for a, b in (("M3 nut", "M3 screw"), ("servo 5V", "motor 5V"), ("header 2x20", "jack 2x20"), ("wire red", "cable red"), ("N mosfet", "N transistor")):
            self.assertFalse(same(a, b), (a, b))

    def test_kinds(self):
        for text, kind in (("10k", "resistor"), ("tụ 104", "capacitor"), ("biến trở 10k", "potentiometer"), ("LED red", "LED"),
                           ("module relay 5V", "module"), ("Cảm biến HC-SR04", "sensor"), ("ESP32 DevKit", "board"), ("Glue", "other"),
                           ("bottle cap", "other"), ("LM393 module", "module")):
            self.assertEqual(read_name(text).kind, kind, text)

    def test_reading_a_name_again_changes_nothing(self):
        for text in ("4k7 resistor 0.25W", "tụ hoá 1000uF 16V", "biến trở 10k", "rơ le 5V", "0805 103 resistor", "coil 100uH 2A", "10k 10k resistor"):
            once = read_name(text)
            self.assertEqual(read_name(once.name), once)


class Close(unittest.TestCase):
    def test_a_name_that_only_says_more_is_close(self):
        self.assertTrue(close(read_name("ESP32"), read_name("ESP32 DevKit V1")))
        self.assertTrue(close(read_name("10k resistor"), read_name("10k resistor 1/4W")))

    def test_a_slip_is_close(self):
        self.assertTrue(close(read_name("Ultrasonic sensr HC-SR04"), read_name("Ultrasonic sensor HC-SR04")))

    def test_another_number_is_another_part(self):
        self.assertFalse(close(read_name("LM7805"), read_name("LM7806")))
        self.assertFalse(close(read_name("10k resistor"), read_name("22k resistor")))

    def test_fold_drops_accents_and_capitals(self):
        self.assertEqual(fold("Điện trở"), "dien tro")


class Again(unittest.TestCase):
    def test_a_name_that_was_written_down_is_read_as_the_same_part(self):
        for text in ("relay 0 104 resistor V", "resistor 10 k 22 k", "10k 22k resistor cap 104", "tụ hóa 470uF/25V", "biến trở 10k"):
            named = read_name(text)
            self.assertEqual(read_name(named.name).key, named.key, text)


if __name__ == "__main__":
    unittest.main()
