"""Finds the part in the vault that a line of a parts list means. If it is not certain, it suggests and does not choose."""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from .names import PACKAGES, close, fold, read_name

MOST = 5


@dataclass
class Match:
    part: object = None
    maybe: list = field(default_factory=list)
    say: str = ""


def match(parts, row):
    """Each part has `named`, `name`, `stem` (its file) and `labels` (what it was chosen for before)."""
    if row.link and (linked := [p for p in parts if fold(p.stem) == fold(row.link)]):
        return Match(linked[0])
    if row.label and (chosen := [p for p in parts if row.label in p.labels]):
        return Match(chosen[0]) if len(chosen) == 1 else Match(maybe=chosen[:MOST])
    want = read_name(row.name)
    if same := [p for p in parts if p.named.key == want.key]:
        return Match(same[0]) if len(same) == 1 else Match(maybe=same[:MOST])
    if not want.value:
        near = [p for p in parts if close(p.named, want) or _begins(p.named.words, want.words)]
        near.sort(key=lambda p: -SequenceMatcher(None, fold(p.name), fold(row.name)).ratio())
        return Match(maybe=near[:MOST])
    alike = [p for p in parts if (p.named.kind, p.named.value) == (want.kind, want.value)]
    size = want.words & PACKAGES
    fits = [p for p in alike if not size or not p.named.words & PACKAGES or p.named.words & PACKAGES == size]
    sure = [p for p in fits if want.words <= p.named.words and p.named.words & PACKAGES == size]
    if len(sure) == 1:
        return Match(sure[0])
    others = [p.name for p in alike if p not in fits]
    return Match(maybe=(sure or fits)[:MOST], say=f"There is one of another size: {others[0]}." if others and not fits else "")


def _begins(a, b):
    """“LM358” and “LM358N”: a type number that goes on."""
    a, b = ([w for w in words if len(w) > 3 and re.search(r"[^\W\d_]", w) and re.search(r"\d\d", w)] for words in (a, b))
    return any(x.startswith(y) or y.startswith(x) for x in a for y in b)
