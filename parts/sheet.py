"""Writes a list to count with: every known part of a place, with a ? to put the number in."""
from .entry import read_list
from .names import fold
from .search import in_order

HEAD = "/// Put the number in place of each ? and leave the ? where you did not count.\n"


def sheet(store, place=None):
    """The list for one place or for all. None if there is no such place."""
    places = sorted(store.places.values(), key=in_order)
    if place:
        places = [p for p in places if fold(p) == fold(place)]
        if not places:
            return None
    elif any(not p.places for p in store.parts):
        places.append(None)
    text = HEAD
    for one in places:
        text += f"\n@{one or ''}\n"
        for part in sorted((p for p in store.parts if (one in p.places if one else not p.places)), key=lambda p: in_order(p.name)):
            others = [p for p in part.places if p != one]
            said = [f"was {part.have}" + (", all places together" if others else "")] if part.have is not None and one == (part.places or [None])[0] else []
            said += [f"also in {', '.join(others)}"] if others else []
            back = read_list(f"? {part.name}")
            fits = len(back) == 1 and back[0].part and back[0].part.key == part.named.key and not (back[0].place or back[0].projects)
            text += (f"? {part.name}" + (f" /// {'; '.join(said)}" if said else "") if fits else f"/// {part.name}: write the number in its note") + "\n"
    return text
