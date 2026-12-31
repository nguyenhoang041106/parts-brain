import unittest

from parts import Problem
from parts.bom import read_bom

NEW = '''"Reference","Value","Datasheet","Footprint","Qty","DNP"
"C1,C2","100nF","~","Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm","2",""
"D1","LED","~","LED_THT:LED_D5.0mm","1",""
"J1","Conn_01x04_Pin","~","Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical","1",""
"R1,R2,R3","10k","~","Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal","3",""
"R4","4k7","~","Resistor_SMD:R_0805_2012Metric","1","DNP"
"R5","220","~","Resistor_SMD:R_0805_2012Metric","1",""
"U1","LM7805_TO220","https://www.ti.com/lit/ds/symlink/lm340.pdf","Package_TO_SOT_THT:TO-220-3_Vertical","1",""
'''


def short(bom):
    return [(r.name, r.need, r.refs) for r in bom.rows]


class Bom(unittest.TestCase):
    def test_the_list_of_the_schematic_editor(self):
        bom = read_bom(NEW)
        self.assertEqual(short(bom), [("Capacitor 100nF", 2, "C1, C2"), ("LED", 1, "D1"), ("Header 1x4", 1, "J1"), ("Resistor 10k", 3, "R1, R2, R3"),
                                      ("Resistor 220R 0805", 1, "R5"), ("LM7805 TO220", 1, "U1")])
        self.assertEqual(bom.rows[4].label, "220, R_0805_2012Metric")
        self.assertEqual(bom.left_out, ["R4 4k7: not to be placed"])

    def test_tabs_and_semicolons(self):
        tabs = NEW.replace('","', "\t").replace('"', "")
        half = NEW.replace('","', "';'").replace('"', "'")
        self.assertEqual(short(read_bom(tabs)), short(read_bom(NEW)))
        self.assertEqual(short(read_bom(half)), short(read_bom(NEW)))
        self.assertEqual(short(read_bom(NEW.replace("\n", "\r\n"))), short(read_bom(NEW)))

    def test_the_list_of_the_board_editor(self):
        bom = read_bom('"Id";"Designator";"Footprint";"Quantity";"Designation";"Supplier and ref";\n'
                       '1;"R1,R2";"R_0805_2012Metric";2;"10k";;;\n2;"RV1";"Potentiometer_Bourns";1;"10k";;;\n')
        self.assertEqual(short(bom), [("Resistor 10k 0805", 2, "R1, R2"), ("Potentiometer 10k", 1, "RV1")])

    def test_the_older_scripts(self):
        head = '"Source:","C:\\x\\Robot, new.kicad_sch"\n"Date:","2026"\n"Tool:","Eeschema 9"\n"Component Count:","2"\n'
        self.assertEqual(short(read_bom(head + '"Ref","Qnty","Value","Cmp name","Footprint","Description","Vendor"\n"C1, C2","2","10uF","C","","",""\n')),
                         [("Capacitor 10uF", 2, "C1, C2")])
        two = head + '"Item","Reference(s)","Value"\n"1","R1","1k"\n"","R2","1k"\n\n"Collated Components:"\n"Item","Qty","Reference(s)","Value","LibPart"\n"1","2","R1, R2","1k","Device:R"\n'
        self.assertEqual(short(read_bom(two)), [("Resistor 1k", 2, "R1, R2")])

    def test_the_same_part_on_two_lines(self):
        bom = read_bom('Reference,Value,Footprint\nR1,10k,\nR2,10k,\nR3,10K,\n')
        self.assertEqual(short(bom), [("Resistor 10k", 3, "R1, R2, R3")])

    def test_ranges(self):
        self.assertEqual(short(read_bom("Reference,Value\nR1-R4,1k\n")), [("Resistor 1k", 4, "R1-R4")])

    def test_number_that_does_not_fit(self):
        bom = read_bom('Reference,Value,Qty\n"R1,R2",1k,5\n')
        self.assertEqual(bom.rows[0].need, 5)
        self.assertIn("R1, R2", bom.hints[0])

    def test_what_is_not_bought(self):
        bom = read_bom("Reference,Value,Qty,Exclude from BOM\nH1,MountingHole,1,\nTP1,TestPoint,1,\nFID1,Fiducial,1,\nU1,NE555P,1,Excluded from BOM\nU2,NE555P,1,\n")
        self.assertEqual(short(bom), [("NE555P", 1, "U2")])
        self.assertEqual(len(bom.left_out), 4)

    def test_no_value(self):
        bom = read_bom("Reference,Value,Footprint\nR1,R,Resistor_SMD:R_0805_2012Metric\nU1,~,Package_DIP:DIP-8_W7.62mm\n")
        self.assertEqual([r.name for r in bom.rows], ["R", "DIP-8 W7.62mm"])
        self.assertEqual(len(bom.hints), 2)

    def test_values_as_people_write_them(self):
        for ref, value, name in (("R1", "4k7", "Resistor 4.7k"), ("R1", "10kΩ 1%", "Resistor 10k 1%"), ("C1", "100n", "Capacitor 100nF"), ("C1", "470uF/25V", "Capacitor 470uF 25V"),
                                 ("C1", "0.1u", "Capacitor 100nF"), ("L1", "10uH", "Inductor 10uH"), ("D1", "1N4148", "1N4148"), ("Q1", "BC547", "BC547"),
                                 ("J2", "Conn_02x05_Odd_Even", "Header 2x5"), ("SW1", "SW_Push", "SW Push"), ("U1", "ESP32-WROOM-32", "ESP32-WROOM-32"), ("Y1", "16MHz", "Crystal 16MHz"),
                                 ("K1", "SRD-05VDC", "SRD-05VDC"), ("R1", "R_10k", "Resistor 10k")):
            self.assertEqual(read_bom(f"Reference,Value\n{ref},{value}\n").rows[0].name, name, value)

    def test_not_such_a_list(self):
        self.assertIsNone(read_bom("25 10k resistor\n1x LDR\n"))
        self.assertIsNone(read_bom("a,b,c\n1,2,3\n"))
        self.assertIsNone(read_bom(""))

    def test_an_empty_one(self):
        with self.assertRaises(Problem):
            read_bom("Reference,Value,Qty\n")

    def test_no_signs_that_break_the_table(self):
        row = read_bom('Reference,Value\nU1,"A|B [x] #y\nz"\n').rows[0]
        self.assertNotRegex(row.name + row.label, r"[|\n\[\]]")


if __name__ == "__main__":
    unittest.main()
