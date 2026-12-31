"""Labels to print from the browser: for parts, or for the boxes they lie in. A4, every size, also for sheets of stickers."""
import os
import re
import unicodedata
from html import escape

from . import Problem
from .search import in_order

A4 = 210, 297
MARK = "<!-- Labels from parts brain -->"
LINE, SMALLEST = 1.2, 1.4  # the height of a line for its letters, and the smallest letters in mm
STYLE = """
@page { size: A4 portrait; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; background: #ddd; color: #000; font-family: Arial, "Segoe UI", "Liberation Sans", sans-serif }
header { padding: 14px 18px; font-size: 16px; line-height: 1.5; max-width: 210mm }
.page { position: relative; width: 210mm; height: 296.9mm; background: #fff; overflow: hidden; margin: 0 0 8mm }
.label { position: absolute; overflow: hidden; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center }
.cut { outline: 0.1mm dashed #999 }
p { margin: 0; white-space: nowrap; line-height: 1.2 }
@media print { header { display: none } body { background: none } .page { margin: 0; break-after: page } .page:last-child { break-after: auto } }
"""


class Sheet:
    """How the labels lie on the paper. Every measure is “width x height” in mm."""

    def __init__(self, size="50x20", edge="10x10", gap="0x0"):
        (self.wide, self.high), self.edge, self.gap = _two(size, "size"), _two(edge, "edge"), _two(gap, "gap")
        if self.wide < 8 or self.high < 5:
            raise Problem("A label has to be at least 8x5 mm.")
        self.across, self.down = (int((paper - 2 * edge + gap + 0.5) // (one + gap)) for paper, edge, gap, one in zip(A4, self.edge, self.gap, (self.wide, self.high)))
        while self.across > 0 and self._end(0, self.across) > A4[0]:
            self.across -= 1
        while self.down > 0 and self._end(1, self.down) > A4[1]:
            self.down -= 1
        if self.across < 1 or self.down < 1:
            raise Problem(f"No label of {size} mm fits on A4 with an edge of {edge} mm.")

    def _end(self, way, count):
        return round(self.edge[way] + count * (self.wide, self.high)[way] + (count - 1) * self.gap[way], 3)

    def spots(self):
        return [(round(self.edge[0] + x * (self.wide + self.gap[0]), 3), round(self.edge[1] + y * (self.high + self.gap[1]), 3))
                for y in range(self.down) for x in range(self.across)]


def _two(text, what):
    found = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*", str(text), re.I)
    if not found:
        raise Problem(f"The {what} is written as width x height in mm, for example 50x20.")
    return tuple(float(x.replace(",", ".")) for x in found.groups())


def for_parts(parts):
    """The words on each label: large, small, and the place."""
    labels = []
    for part in parts:
        value, rest = part.named.value, part.name
        if value:
            rest = " ".join(w for i, w in enumerate(part.name.split()) if i != 1)
        labels.append((value, rest, ", ".join(part.places)) if value else (rest, "", ", ".join(part.places)))
    return labels


def for_places(store):
    return [(place, "", "") for place in sorted(store.places.values(), key=in_order)]


def html(labels, sheet, skip=0):
    """The page to print. `skip` leaves out the first labels of a sheet that was used before."""
    if not labels:
        raise Problem("There is nothing to print.")
    spots = sheet.spots()
    skip %= len(spots)
    pages = []
    for first in range(-skip, len(labels), len(spots)):
        page = "".join(_label(label, spot, sheet) for label, spot in zip([None] * max(0, -first) + labels[max(0, first):], spots) if label)
        pages.append(f'<div class="page">{page}</div>')
    return (f'<!doctype html>\n{MARK}\n<html lang="en"><head><meta charset="utf-8"><title>Labels</title><style>{STYLE}</style></head><body>\n'
            "<header><b>Press Ctrl+P to print.</b> Choose A4, scale 100 % and no margins, and switch headers and footers off. "
            "Try one sheet of plain paper first and hold it against the stickers.</header>\n" + "\n".join(pages) + "\n</body></html>\n")


def write(path, page, vault):
    """Writes the page. Never into the vault, and never over a file that is not such a page."""
    path = os.path.abspath(path)
    if os.path.normcase(os.path.realpath(path)).startswith(os.path.join(os.path.normcase(os.path.realpath(vault)), "")):
        raise Problem("The page with the labels does not belong inside the vault. Choose another folder.")
    try:
        if os.path.exists(path):
            with open(path, "rb") as f:
                if MARK.encode() not in f.read(200):
                    raise Problem(f"{path} is there already and is not a page with labels. Choose another name.")
        with open(path, "w", encoding="utf-8") as f:
            f.write(page)
    except OSError as e:
        raise Problem(f"{path} could not be written: {e.strerror}.") from None
    return path


def _label(label, spot, sheet):
    large, small, place = label
    wide, high = sheet.wide - 2.4, sheet.high - 1.6
    below = _fit(place, wide, high * 0.2, high * 0.16) if place else None
    middle = _fit(small, wide, high * 0.3, high * 0.18) if small else None
    left = high - sum(len(x[1]) * x[0] * LINE for x in (middle, below) if x)
    above = _fit(large, wide, left, high * 0.42, bold=True)
    text = "".join(f'<p style="font-size:{size}mm">' + "<br>".join(f"<b>{escape(x)}</b>" if bold else escape(x) for x in lines) + "</p>"
                   for size, lines, bold in ((*above, True), *((*x, False) for x in (middle, below) if x)))
    cut = "" if any(sheet.gap) else " cut"
    return f'<div class="label{cut}" style="left:{spot[0]:g}mm;top:{spot[1]:g}mm;width:{sheet.wide:g}mm;height:{sheet.high:g}mm">{text}</div>'


def _fit(text, wide, high, largest, bold=False):
    """The largest letters with which the text fits, and its lines. A word is only cut in two if nothing else helps."""
    smallest = min(SMALLEST, high / LINE)
    for cut, least in ((False, max(smallest, largest * 0.45)), (True, smallest)):
        size = max(largest, least)
        while size >= least:
            lines = _wrap(text, wide / size, bold)
            if len(lines) <= max(1, int(high / (size * LINE) + 0.001)) and (cut or " ".join(lines) == " ".join(text.split())):
                return round(size - 0.004, 2), lines
            size *= 0.94
    lines = _wrap(text, wide / smallest, bold)[:max(1, int(high / (smallest * LINE) + 0.001))]
    while lines[-1] and width(lines[-1] + "…", bold) > wide / smallest:
        lines[-1] = lines[-1][:-1]
    return round(smallest - 0.004, 2), [*lines[:-1], lines[-1] + "…"]


def _wrap(text, wide, bold):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if width(longer, bold) <= wide:
            lines[-1] = longer
            continue
        if lines[-1]:
            lines.append("")
        for sign in word:  # a word that is too long goes on in the next line
            if lines[-1] and width(lines[-1] + sign, bold) > wide:
                lines.append("")
            lines[-1] += sign
    return lines


def width(text, bold=False):
    """About how wide the text is, for letters of the size 1. Rather too much than too little."""
    text = re.sub(r"</?b>", "", text)
    wide = 0
    for c in text:
        wide += 0.37 if c in " .,:;'|!()[]ijltfrI-/" else 1.02 if c in "mwMW%@ΩOQG&…" or ord(c) > 0x2E80 else 0.6 if c.islower() or c.isdigit() else 0.79
        wide += 0.1 if "\u031b" in unicodedata.normalize("NFD", c) else 0  # ơ and ư
    return wide * (1.06 if bold else 1)
