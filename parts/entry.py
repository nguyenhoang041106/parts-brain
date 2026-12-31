"""Reads the list that is typed or pasted, one part on each line:

    25 10k resistor @Box 1 #Line robot https://example.com/r.pdf // the blue ones
"""
import re
from dataclasses import dataclass, replace

from . import Problem
from .names import UNIT_ALONE, Named, read_name

LINK = re.compile(r"https?://\S+|\[\[[^\[\]]+\]\]")
MARK = re.compile(r"(?:^|(?<=\s))([@#])(?!\d+(?:\s|$))")  # “Box #2” is a place, not a project
AMOUNT = re.compile(r"([+-]?)(\d+)\s*(x|×|pcs|pc|cái|con|chiếc|viên)?(?:\s+|$)(.*)", re.I)
AT_THE_END = re.compile(r"(.*\S)\s+[x×](\d+)", re.I)
COUNTS_SOMETHING = {"pin", "pins", "way", "ways", "channel", "channels", "ch", "digit", "digits", "bit", "pole", "inch", "kênh", "chân", "wire", "core", "cell"}
VALUE = re.compile(r"\d[\w.,Ωµμ]*")
MOST_WITHOUT_X, MOST, LONGEST = 300, 999_999, 120


@dataclass(frozen=True)
class Line:
    number: int
    text: str
    how: str = ""  # "count", "add", "use", or "" if no amount is given
    amount: int | None = None
    part: Named | None = None
    place: str | None = None
    projects: tuple = ()
    datasheet: str = ""
    remark: str = ""
    problem: str = ""


def decode(data):
    try:
        text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeDecodeError:
        text = "\0"
    if "\0" in text:
        raise Problem("The list is not a plain text file. In Notepad, save it with the encoding UTF-8.")
    return text


def read_list(text):
    lines, place, projects = [], None, ()
    for number, raw in enumerate(text.splitlines(), 1):
        raw = " ".join(raw.split())
        if not raw or raw.startswith("//"):
            continue
        base = Line(number, raw, place=place, projects=projects)
        try:
            line, rest, marks = _marks(base)
            if not rest and marks and not line.datasheet and not line.remark:
                place = line.place if "@" in marks else place
                projects = line.projects if "#" in marks else projects
            else:
                lines += _parts(line, rest)
        except Problem as e:
            lines.append(replace(base, problem=str(e)))
    return lines


def _marks(line):
    """The line with its place, projects, datasheet and remark, then what is left, then the signs that were there."""
    rest, _, remark = re.sub(r"(^|\s)//", "\\1\0", line.text).partition("\0")
    remark = "" if remark.startswith("/") else remark  # “///” is only for the reader of the list
    rest = re.sub(r"(?:^|(?<=\s))#\[\[([^\[\]]+)\]\]", r"#\1", rest)
    links = LINK.findall(rest)
    if len(links) > 1:
        raise Problem("Only one datasheet fits on a line.")
    first, *marked = MARK.split(LINK.sub(" ", rest))
    marked = [(sign, " ".join(words.split())) for sign, words in zip(marked[::2], marked[1::2])]
    places = [words for sign, words in marked if sign == "@"]
    projects = tuple(dict.fromkeys(words for sign, words in marked if sign == "#" and words))
    if len(places) > 1:
        raise Problem("Only one place fits on a line. Use a second line for the second place.")
    signs = {sign for sign, _ in marked}
    return replace(line, datasheet=links[0] if links else "", remark=remark.replace("\0", "//").strip(),
                   place=(places[0] or None) if places else line.place,
                   projects=projects if "#" in signs else line.projects), " ".join(first.split()), signs


def _parts(line, rest):
    how, amount, rest = _amount(rest)
    if unclear := re.search(r"(?<![\d.,])\d{1,3},\d{3}(?!\d)", rest):
        clear = unclear[0].replace(",", ".").rstrip("0").rstrip("."), unclear[0].replace(",", "")
        raise Problem(f"“{unclear[0]}” can be {clear[0]} or {clear[1]}. Write it without the comma.")
    if len(rest) > LONGEST:
        raise Problem(f"The name is too long. Up to {LONGEST} letters fit; the rest can go behind //.")
    parts = _several(rest) or [read_name(rest)]
    if not parts[0].value and "," in rest and (tidy := read_name(rest.replace(", ", " "))).value:
        parts = [tidy]  # “470uF, 25V capacitor”
    if not any(c.isalpha() for c in parts[0].name):
        raise Problem("The name of the part is missing.")
    return [replace(line, how=how, amount=amount, part=part) for part in parts]


def _amount(rest):
    rest = rest.replace("−", "-", 1) if rest.startswith("−") else rest
    if rest.startswith("?"):
        return "", None, rest[1:].strip()
    if re.match(r"[-+] ", rest):
        raise Problem("Write -3 or +3 without a space, or leave the sign away.")
    found = AMOUNT.fullmatch(rest)
    if not found:
        if last := AT_THE_END.fullmatch(rest):
            return "count", _not_too_many(last[2]), last[1]
        decimal = re.match(r"[+-]?\d+[.,]\d+(?: (\S+)|$)", rest)
        if decimal and not (decimal[1] and UNIT_ALONE.match(decimal[1])):
            raise Problem("An amount is a whole number.")
        if re.match(r"[+-]", rest):
            raise Problem("After + or - comes a whole number, then a space, then the name.")
        return "", None, rest
    sign, digits, x, name = found.groups()
    if name and not x:
        word = name.split()[0]
        if UNIT_ALONE.match(word):
            raise Problem(f"Is {digits} the amount? Write “1x {digits}{name}” for one, or “{digits}x {name}”.")
        if word.casefold() in COUNTS_SOMETHING or (not sign and int(digits) > MOST_WITHOUT_X):
            raise Problem(f"Is {digits} the amount? Write “1x {digits} {name}” for one, or “{digits}x {name}”.")
    return {"+": "add", "-": "use", "": "count"}[sign], _not_too_many(digits), name


def _not_too_many(digits):
    if int(digits) > MOST:
        raise Problem(f"{digits} is too many.")
    return int(digits)


def _several(rest):
    """“10k, 22k resistor” and “resistor 10k, 22k” are two parts. “Motor 12V, 100rpm” is one."""
    items = [x.strip() for x in re.split(r",\s+|;|(?<=[^\W\d_]),(?=\d)", rest) if x.strip()]
    if len(items) < 2:
        return None
    first, last = items[0].split(), items[-1].split()
    before, after = first[:-1], last[1:]
    values = [first[-1], *items[1:-1], last[0]]
    if before and after or not all(VALUE.fullmatch(v) for v in values):
        return None
    parts = [read_name(" ".join([*before, v, *after])) for v in values]
    return parts if all(p.value and p.kind == parts[0].kind for p in parts) else None
