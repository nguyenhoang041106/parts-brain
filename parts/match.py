"""Finds the part in the vault that a line of a parts list means. If it is not certain, it suggests and does not choose."""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache

from .names import PACKAGES, close, fold, read_name

MOST = 5


@dataclass
class Match:
    part: object = None
    maybe: list = field(default_factory=list)
    say: str = ""


def match(parts, row):
    """Each part has `named`, `name`, `stem` (its file) and `labels` (what it was chosen for before)."""
    found = _match(parts, row)
    found.maybe.sort(key=lambda p: (-SequenceMatcher(None, fold(p.name), fold(row.name)).ratio(), fold(p.name)))
    found.maybe = found.maybe[:MOST]
    return found


def _match(parts, row):
    if row.link and (linked := [p for p in parts if fold(p.stem) == fold(row.link)]):
        return Match(linked[0])
    if row.label and (chosen := [p for p in parts if row.label in p.labels]):
        return Match(chosen[0]) if len(chosen) == 1 else Match(maybe=chosen)
    want = read_name(row.name)
    if same := [p for p in parts if p.named.key == want.key]:
        return Match(same[0]) if len(same) == 1 else Match(maybe=same)
    if not want.value:
        near = [p for p in parts if close(p.named, want) or _begins(p.named, want)]
        return Match(maybe=near)
    alike = [p for p in parts if (p.named.kind, p.named.value) == (want.kind, want.value)]
    size = want.words & PACKAGES
    fits = [p for p in alike if not size or not p.named.words & PACKAGES or p.named.words & PACKAGES == size]
    sure = [p for p in fits if want.words <= p.named.words and p.named.words & PACKAGES == size]
    if len(sure) == 1:
        return Match(sure[0])
    others = sorted((p.name for p in alike if p not in fits), key=fold)
    return Match(maybe=sure or fits, say=f"There is one of another size: {others[0]}." if others and not fits else "")


def _begins(a, b):
    """“LM358” and “LM358N”: a type number that goes on."""
    return any(x.startswith(y) or y.startswith(x) for x in _types(a) for y in _types(b))


@lru_cache(20_000)
def _types(named):
    return [w for w in named.words if len(w) > 3 and re.search(r"[^\W\d_]", w) and re.search(r"\d\d", w)]
