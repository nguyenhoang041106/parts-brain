"""Finds parts by value, kind, name, @place, #project and the words in their notes."""
import re

from .entry import MARK
from .names import _key_words, _tokens, fold, read_name, read_value


def find(store, words):
    rest, *marked = MARK.split(" ".join(words.split()))
    places = [fold(w).strip() for sign, w in zip(marked[::2], marked[1::2]) if sign == "@"]
    projects = [fold(w).strip() for sign, w in zip(marked[::2], marked[1::2]) if sign == "#"]
    asked = read_name(rest)
    tokens = _key_words([fold(t) for t in _tokens(rest)])
    values = {t: {read_value(raw, unit) for raw in _tokens(rest) if fold(raw) == t for unit in "RFH"} - {None} for t in tokens}
    found = []
    for part in store.parts:
        if not all(any(q in fold(p) for p in part.places) for q in places) or not all(any(q in fold(p) for p in part.projects) for q in projects):
            continue
        name = fold(" ".join([part.name, str(part.kind), *part.named.words]))
        if asked.value and (part.named.kind, part.named.value) == (asked.kind, asked.value):
            tokens_left = asked.words
        else:
            tokens_left = tokens
        if all(_holds(name, t) or part.named.value in values.get(t, ()) for t in tokens_left):
            found.append((0, in_order(part.name), part.path, part))
        elif all(_holds(name + " " + fold(" ".join([*part.places, *part.projects, part.note.body])), t) for t in tokens):
            found.append((1, in_order(part.name), part.path, part))
    return [part for *_, part in sorted(found, key=lambda f: f[:3])]


def _holds(text, token):
    return re.search(r"(?<![\d.])" + re.escape(token), text) is not None if token[0].isdigit() else token in text


def in_order(name):
    """So that 10k comes before 110k."""
    return [(0, int(x), "") if x.isdecimal() else (1, 0, x) for x in re.split(r"(\d+)", fold(name)) if x]
