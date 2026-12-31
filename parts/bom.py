"""Reads a parts list from KiCad: a table with commas, semicolons or tabs, from the schematic editor, the board editor or an older script."""
import csv
import re
from dataclasses import dataclass, field

from . import Problem
from .names import PACKAGES, fold, read_name

COLUMNS = {"refs": {"reference", "references", "reference(s)", "ref", "refs", "designator", "designators"},
           "value": {"value", "val", "designation", "comment"},
           "need": {"qty", "qnty", "quantity", "quantity per pcb", "count"},
           "footprint": {"footprint", "package"},
           "dnp": {"dnp", "do not place", "do not populate"},
           "out": {"exclude from bom"}}
KINDS = {"R": "resistor", "RN": "", "RV": "potentiometer", "C": "capacitor", "CP": "capacitor", "L": "inductor", "Y": "crystal", "X": "crystal"}
NOT_BOUGHT = {"H": "a hole", "MH": "a hole", "TP": "a test point", "FID": "a mark for the machine", "LOGO": "a picture"}
NO = {"", "0", "no", "false", "~", "-"}


@dataclass
class Row:
    """One part that a project needs."""
    name: str
    need: int
    refs: str = ""
    label: str = ""  # value and footprint, as KiCad has them
    link: str = ""  # the note of the part, if the list names it
    written: str = ""  # what stands at “Need”, if it is not a number
    more: list = field(default_factory=list)  # columns that were added by hand


@dataclass
class Bom:
    rows: list
    left_out: list = field(default_factory=list)
    hints: list = field(default_factory=list)


def read_bom(text):
    """The parts in the list. None if this is not such a list."""
    for delimiter, quote in ((",", '"'), (";", '"'), (";", "'"), ("\t", '"')):
        table = [[" ".join(cell.split()) for cell in line] for line in _lines(text, delimiter, quote)]
        heads = [i for i, line in enumerate(table) if {"refs", "value"} <= set(_columns(line))]
        if heads and not (quote == '"' and any(cell.startswith("'") for cell in table[heads[-1]])):
            return _read(table[heads[-1] + 1:], _columns(table[heads[-1]]))
    return None


def _lines(text, delimiter, quote):
    try:
        return list(csv.reader(text.splitlines(keepends=True), delimiter=delimiter, quotechar=quote))
    except csv.Error:
        return []


def _columns(line):
    found = {}
    for i, cell in enumerate(line):
        for column, names in COLUMNS.items():
            if fold(cell).strip("' ") in names:
                found.setdefault(column, i)
    return found


def _read(table, columns):
    bom, together = Bom([]), {}
    for line in table:
        cells = {c: line[i] if i < len(line) else "" for c, i in columns.items()}
        refs = [r for r in re.split(r"[,\s]+", cells["refs"]) if r]
        value, footprint = _clean(cells["value"]), _clean(cells.get("footprint", "").rsplit(":", 1)[-1])
        if not refs:
            continue
        letters = re.match(r"[A-Za-z]*", refs[0])[0].upper()
        why = ("not to be placed" if fold(cells.get("dnp", "")) not in NO else "KiCad leaves it out of the parts list" if fold(cells.get("out", "")) not in NO
               else NOT_BOUGHT.get(letters))
        if why:
            bom.left_out.append(f"{', '.join(refs)} {value}: {why}")
            continue
        name = _name(letters, value, footprint)
        if not name:
            name = " ".join((footprint or value or refs[0]).replace("_", " ").split()) if not value else value
            bom.hints.append(f"{', '.join(refs)} has no value in KiCad.")
        count = sum(map(_how_many, refs))
        need = int(cells["need"]) if re.fullmatch(r"\d{1,6}", cells.get("need", "")) else count
        if need != count:
            bom.hints.append(f"{', '.join(refs)}: KiCad says {need}, but names {count}. {need} is taken.")
        label = ", ".join(x for x in (value, footprint) if x)
        row = together.get((read_name(name).key, footprint))
        if row:
            row.need += need
            row.refs += ", " + ", ".join(refs)
        else:
            row = together[read_name(name).key, footprint] = Row(name, need, ", ".join(refs), label)
            bom.rows.append(row)
    if not bom.rows:
        raise Problem("There is no part in this list.")
    return bom


def _clean(text):
    return "" if text == "~" else " ".join(re.sub(r"[|\[\]#^\\]", " ", text).split())


def _how_many(ref):
    ends = re.fullmatch(r"([A-Za-z]+)(\d+)-(?:\1)?(\d+)", ref)
    return max(1, int(ends[3]) - int(ends[2]) + 1) if ends else 1


def _name(letters, value, footprint):
    """The name that the part would have here, or "" if the value says nothing."""
    if not value or value.upper() == letters or value in ("C_Polarized", "R_US"):
        return ""
    plug = re.match(r"Conn_0?(\d+)x0?(\d+)", value)
    if plug:
        return f"Header {plug[1]}x{plug[2]}"
    kind, words = KINDS.get(letters, ""), value.replace("_", " ")
    if kind:
        words = re.sub(rf"^{letters[0]} (?=\d)", "", words)
        size = next((p for p in re.findall(r"(?<!\d)\d{4}(?!\d)", footprint) if p in PACKAGES), "")
        named = read_name(f"{kind} {words}" + (f" {size}" if size and size not in words else ""))
        if named.value or kind == "crystal":
            return named.name
    return read_name(words).name
