"""Understands the name of a part, so that “10k resistor”, “Resistor 10K” and “điện trở 10 kΩ” are one part."""
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal
from difflib import SequenceMatcher
from functools import lru_cache

# The first kind that is found in a name wins, so “relay module” is a module. Without accents and capitals.
KINDS = [
    ("potentiometer", ["potentiometer", "trimpot", "trimmer", "bien tro", "triet ap", "chiet ap"]),
    ("resistor", ["resistor", "resistors", "dien tro"]),
    ("capacitor", ["capacitor", "capacitors", "tu dien", "tu hoa", "tu gom"]),
    ("inductor", ["inductor", "inductors", "cuon cam"]),
    ("module", ["module", "modules", "mo dun"]),
    ("board", ["board", "devkit", "arduino", "bo mach"]),
    ("sensor", ["sensor", "sensors", "cam bien"]),
    ("driver", ["driver", "drivers"]),
    ("regulator", ["regulator", "regulators"]),
    ("relay", ["relay", "relays", "ro le", "ro-le"]),
    ("LED", ["led", "leds", "den led"]),
    ("diode", ["diode", "diodes", "di ot", "diot"]),
    ("transistor", ["transistor", "transistors", "mosfet", "mosfets", "tranzito"]),
    ("motor", ["motor", "motors", "servo", "servos", "dong co"]),
    ("button", ["button", "buttons", "nut nhan", "nut bam"]),
    ("switch", ["switch", "switches", "cong tac"]),
    ("connector", ["connector", "connectors", "header", "headers", "jack", "terminal"]),
    ("crystal", ["crystal", "thach anh"]),
    ("fuse", ["fuse", "fuses", "cau chi"]),
    ("battery", ["battery", "batteries", "18650"]),
    ("wire", ["wire", "wires", "cable", "cables", "day dien"]),
    ("screw", ["screw", "screws", "nut", "nuts", "standoff", "spacer"]),
    ("chip", ["ic", "chip"]),
]
# Words that mean a part only beside a value: “cap 100nF”, but not “bottle cap”.
SHORT = {"pot": "potentiometer", "res": "resistor", "tro": "resistor", "cap": "capacitor", "caps": "capacitor", "tu": "capacitor", "coil": "inductor"}
EXTRA = {"tu hoa": "electrolytic", "tu gom": "ceramic"}
WITH_VALUE = {"resistor": "R", "potentiometer": "R", "capacitor": "F", "inductor": "H"}
# Words that make two spellings one part. A nut and a screw are the same kind, but not here.
SAME = {"bien tro": "potentiometer", "triet ap": "potentiometer", "chiet ap": "potentiometer", "dien tro": "resistor", "tu dien": "capacitor",
        "cuon cam": "inductor", "mo dun": "module", "bo mach": "board", "cam bien": "sensor", "ro le": "relay", "den led": "led", "di ot": "diode",
        "diot": "diode", "tranzito": "transistor", "dong co": "motor", "nut nhan": "button", "nut bam": "button", "cong tac": "switch",
        "thach anh": "crystal", "cau chi": "fuse", "day dien": "wire", "ic": "chip", "batteries": "battery", "switches": "switch", "fuses": "fuse"}
SAME.update({p + "s": p for _, phrases in KINDS for p in phrases if p + "s" in phrases})

PACKAGES = {"0201", "0402", "0603", "0805", "1206", "1210", "2010", "2512"}
UNIT_ALONE = re.compile(r"^(k|v|a|w|ma|mah|mm|cm|m|mhz|khz|hz|r|ohm|ohms|Ω|kohm|kΩ|MΩ|M|[unpµμm]f|[unµμm]h|f|%)$", re.I)
SIZES = {"": 0, "r": 0, "k": 3, "M": 6, "p": -12, "n": -9, "u": -6, "m": -3}
WATTS = {"0.25w": "1/4W", "0.125w": "1/8W", "0.5w": "1/2W"}
SIDE = re.compile(r"^(\d+(\.\d+)?%|±\d+%|\d+(/\d+)?w|\d+(\.\d+)?v|dip|smd|tht|x7r|x5r|c0g|np0|y5v)$", re.I)  # beside a bare “10k”


@dataclass(frozen=True)
class Named:
    name: str
    kind: str
    value: str
    key: str
    words: frozenset = field(compare=False)


@lru_cache(100_000)  # the same names come again and again, for every line of every parts list
def fold(text):
    text = unicodedata.normalize("NFKD", text.replace("Ω", "ohm").replace("Ω", "ohm").replace("µ", "u").replace("μ", "u"))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold().replace("đ", "d")


def read_value(word, unit):
    """“4k7” with the unit R gives “4.7k”. Gives None if the word is not such a value. A unit of its own is not required."""
    word = word.replace("µ", "u").replace("μ", "u").replace("Ω", "ohm").replace("Ω", "ohm")
    if unit == "R":
        found = re.fullmatch(r"(\d+(?:\.\d+)?)(r|k|meg|M)?(?:ohms?)?", re.sub("[RK]", lambda m: m[0].lower(), word), re.A)
        split = re.fullmatch(r"(\d+)([rRkKM])(\d+)", word, re.A)
    else:
        small = word[0] + word[1:].replace("U", "u").replace("N", "n").replace("P", "p") if word else word
        found = re.fullmatch(rf"(\d+(?:\.\d+)?)([pnum]?)(?:{unit}|{unit.lower()})?", small, re.A)
        split = re.fullmatch(rf"(\d+)([pnu])(\d+)(?:{unit}|{unit.lower()})?", small, re.A)
    if split:
        number, size = Decimal(f"{split[1]}.{split[3]}"), split[2]
    elif found:
        number, size = Decimal(found[1]), found[2] or ""
    else:
        return None
    size = "M" if size == "meg" else size if size == "M" else size.lower()
    if unit == "F" and size == "" and re.fullmatch(r"\d\d[0-6]", word):  # the code on a small capacitor, in pF
        number, size = Decimal(word[:2]) * 10 ** int(word[2]), "p"
    return _write(number.scaleb(SIZES[size]), unit)


def _write(number, unit):
    if unit == "R":
        steps = [("M", 6), ("k", 3), ("R", 0)]
    elif unit == "F":
        steps = [("uF", -6), ("nF", -9), ("pF", -12)]
    else:
        steps = [("mH", -3), ("uH", -6), ("nH", -9)]
    if not number:
        return "0" + steps[-1][0]
    letter, power = next((s for s in steps if number >= Decimal(1).scaleb(s[1])), steps[-1])
    return f"{number.scaleb(-power).normalize():f}{letter}"


def _tokens(text):
    text = re.sub(r"(?<=\d),(?=\d)", ".", unicodedata.normalize("NFC", text))  # 4,7k as written in Vietnamese
    text = re.sub(r"(?<=\d)([pnuµμ]?[FH])/(?=\d)", r"\1 ", text)  # 470uF/25V
    joined = []
    for word in text.split():
        if joined and re.fullmatch(r"\d+(\.\d+)?", joined[-1]) and UNIT_ALONE.match(word):
            joined[-1] += word
        elif joined and fold(word) in ("ohm", "ohms") and re.fullmatch(r"\d+(\.\d+)?[kKM]", joined[-1]):
            pass
        else:
            joined.append(WATTS.get(word.casefold(), word))
    return joined


def _find(words, phrases):
    """Where one of the phrases stands: (first, last + 1, phrase)."""
    for length in (2, 1):
        for i in range(len(words) - length + 1):
            phrase = " ".join(words[i:i + length])
            if phrase in phrases:
                return i, i + length, phrase
    return None


def _value_in(words, unit, only_with_unit=False):
    letters = r"(?i:ohms?|Ω)$|[\drRkKM]$" if unit == "R" else rf"(?i:{unit})$"
    best = None
    for i, word in enumerate(words):
        if not word[0].isdigit() or word in PACKAGES or (only_with_unit and not re.search(letters, word)):
            continue
        value = read_value(word, unit)
        if value and (best is None or (best[2] and not word.isdigit())):  # “10k” rather than a bare number
            best = (i, value, word.isdigit())
    return best


@lru_cache(20_000)
def read_name(text):
    """The part that a text means. Its name, read again, means the same part."""
    named = _read(text)
    for _ in range(5):
        again = _read(named.name)
        if again.key == named.key:
            break
        named = again
    return named


def _read(text):
    words = _tokens(text)
    folded = [fold(w) for w in words]
    for kind, phrases in KINDS[:4]:
        unit = WITH_VALUE[kind]
        at = _find(folded, set(phrases)) or _find(folded, {s for s, k in SHORT.items() if k == kind})
        found = at and _value_in(words, unit)
        if found and not at[0] <= found[0] < at[1]:
            return _with_value(kind, found, words, range(*at[:2]), EXTRA.get(at[2]))
    for unit, kind in (("F", "capacitor"), ("H", "inductor"), ("R", "resistor")):  # no word at all: “10k 0805”
        found = _value_in(words, unit, only_with_unit=True)
        if found and not found[2] and all(i == found[0] or w in PACKAGES or SIDE.match(w) or w.casefold() in ("electrolytic", "ceramic")
                                          for i, w in enumerate(words)):
            return _with_value(kind, found, words, (), None)
    kind = next((k for k, phrases in KINDS if _find(folded, set(phrases))), None)
    if kind is None:
        kind = "board" if any(re.match(r"(esp32|esp8266|stm32|raspberry)", w) for w in folded) else "other"
    name = " ".join(words)
    first = words[0] if words else ""
    if first.islower() and first.isalpha():
        name = name[0].upper() + name[1:]
    key_words = _key_words(folded)
    return Named(name, kind, "", "|".join(["", "", "".join(sorted(key_words))]), frozenset(key_words))


def _with_value(kind, found, words, taken, extra):
    rest = [w for i, w in enumerate(words) if i != found[0] and i not in taken]
    if extra and extra not in (w.casefold() for w in rest):
        rest.append(extra)
    key_words = _key_words([fold(w) for w in rest])
    return Named(" ".join([kind.capitalize(), found[1], *rest]), kind, found[1],
                 "|".join([kind, found[1], "".join(sorted(key_words))]), frozenset(key_words))


def _key_words(folded):
    words = re.findall(r"[^\W_]+(?:[./][^\W_]+)*%?", " ".join(folded))
    while at := _find(words, SAME):
        words[at[0]:at[1]] = [SAME[at[2]]]
    return words


@lru_cache(200_000)
def close(a, b):
    """Two names that may mean the same part. Another number always means another part."""
    if a.value != b.value or (a.value and a.kind != b.kind):
        return False
    small, large = sorted((a.words, b.words), key=len)
    if small < large and (small or a.value):
        return True
    x, y = fold(a.name), fold(b.name)
    if _numbers(x) != _numbers(y):
        return False
    alike = SequenceMatcher(None, x, y)
    return alike.real_quick_ratio() >= 0.85 and alike.quick_ratio() >= 0.85 and alike.ratio() >= 0.85


@lru_cache(20_000)
def _numbers(text):
    return tuple(re.findall(r"\d+", text))
