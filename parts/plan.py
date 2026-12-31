"""Works out what a list changes, before anything is written."""
import copy
import hashlib
import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from . import Problem
from .names import close, fold
from .note import Date, Note
from .store import target
from .table import TABLE


@dataclass
class Row:
    line: object
    what: str = ""  # "new", "counted", "bought", "used", "changed", "nothing new" or "problem"
    name: str = ""
    before: int | None = None
    after: int | None = None
    places: list = field(default_factory=list)
    hints: list = field(default_factory=list)
    problem: str = ""


@dataclass
class Plan:
    rows: list
    changes: list  # (path in the vault, bytes before or None, bytes after)
    problems: list
    mark: str  # known again if the same list with + or - comes a second time


class _Work:
    """One part while the list goes over it."""

    def __init__(self, named, part=None):
        self.named, self.part = named, part
        self.have = part.have if part else None
        self.places = list(part.places) if part else []
        self.projects = list(part.projects) if part else []
        self.datasheet = part.datasheet if part else ""
        self.remarks, self.counted = [], False

    @property
    def name(self):
        return self.part.name if self.part else self.named.name

    def state(self):
        return self.have, tuple(self.places), tuple(self.projects), self.datasheet, tuple(self.remarks), self.counted


def make(store, lines, today):
    store = copy.copy(store)
    store.places, store.taken = dict(store.places), set(store.taken)
    known = {}
    for part in store.parts:
        known.setdefault(part.named.key, _Work(part.named, part))
    rows, problems = [], []
    for line in lines:
        row = Row(line)
        try:
            if line.problem:
                raise Problem(line.problem)
            _go(store, known, line, row, today)
        except Problem as e:
            row.what, row.problem = "problem", str(e)
            problems.append(f"Line {line.number}: {e}")
        rows.append(row)
    changes = [] if problems else _changes(store, known, today)
    text = "\n".join(line.text for line in lines)
    mark = hashlib.sha256(text.encode()).hexdigest() if any(x.how in ("add", "use") for x in lines) else ""
    return Plan(rows, changes, problems, mark)


def _go(store, known, line, row, today):
    key = line.part.key
    if key in store.doubles:
        raise Problem(f"{' and '.join(store.doubles[key])} are the same part. Put them together in one note first.")
    work = known.get(key)
    row.name = (work or line.part).name
    projects = [store.project(p) for p in line.projects]
    if work is None:
        if line.how == "use":
            names = {fold(w.name): w.name for w in known.values()}
            near = [w.name for w in known.values() if close(w.named, line.part)] or [names[n] for n in get_close_matches(fold(row.name), names, 1, 0.7)]
            raise Problem(f"There is no part “{row.name}” to take from." + (f" Is it “{near[0]}”?" if near else ""))
        near = [w.name for w in known.values() if close(w.named, line.part)]
        if near:
            row.hints.append(f"Close to “{near[0]}”. If it is the same part, write that name.")
        work = known[key] = _Work(line.part)
        row.what = "new"
    old, place = work.state(), None
    row.before = work.have
    if line.place:
        place, unknown = store.place(line.place)
        if unknown and store.places:
            row.hints.append(f"“{place}” is a new place.")
        store.places.setdefault(fold(place), place)
    _amount(work, line, place, row)
    for link in projects:
        if target(link) not in map(target, work.projects):
            work.projects.append(link)
    if line.datasheet and line.datasheet != work.datasheet:
        if work.datasheet:
            row.hints.append(f"Takes the place of the datasheet {work.datasheet}.")
        work.datasheet = line.datasheet
    if line.remark and line.remark not in work.remarks and not (work.part and line.remark in work.part.note.body):
        work.remarks.append(line.remark)
    row.after, row.places = work.have, list(work.places)
    if not row.what:
        fresh = work.state() != old and _new_bytes(work, today) != work.part.raw if work.part else work.state() != old
        row.what = {"count": "counted", "add": "bought", "use": "used", "": "changed"}[line.how] if fresh else "nothing new"


def _amount(work, line, place, row):
    if line.how == "count" and work.counted:
        work.have += line.amount
        row.hints.append("This part is in the list twice, so the amounts are added together.")
    elif line.how == "count":
        work.have, work.counted = line.amount, True
        others = [p for p in work.places if p != place]
        if place and place not in work.places:
            if others:
                row.hints.append(f"Was in {', '.join(others)}. If that pile is still there, count it in this list too.")
            work.places = []
        elif others and place:
            row.hints.append(f"Also in {', '.join(others)}. The amount is for all places together, so count the others in this list too.")
    elif line.how:
        if work.have is None and work.part:
            raise Problem(f"“{work.name}” is not counted yet. Write how many there are now, without + or -.")
        if line.how == "use":
            if line.amount > (work.have or 0):
                raise Problem(f"There are only {work.have or 0} of “{work.name}”.")
            work.have -= line.amount
            return
        work.have = (work.have or 0) + line.amount
    elif place and place not in work.places:
        if work.places:
            row.hints.append(f"Moved from {', '.join(work.places)}.")
        work.places = []
    if place and place not in work.places:
        work.places.append(place)


def _changes(store, known, today):
    changes = []
    for work in known.values():
        old = work.part.raw if work.part else None
        new = _new_bytes(work, today)
        if new != old:
            changes.append((work.part.path if work.part else store.new_path(work.name), old, new))
    if changes and not store.parts and not store.exists(f"{store.folder}/Parts.base"):
        changes.append((f"{store.folder}/Parts.base", None, TABLE.replace("FOLDER", store.folder).encode()))
    return changes


def _new_bytes(work, today):
    """The note as it will be. The same bytes if there is nothing new to say."""
    today = Date(today)
    if not work.part:
        note = Note(b"")
        note.set("tags", ["part"])
        for key, value in (("part", work.name), ("kind", work.named.kind), ("have", work.have), ("places", work.places), ("projects", work.projects),
                           ("datasheet", work.datasheet or None), ("counted", today if work.counted else None), ("updated", today)):
            note.set(key, value)
        note.body = f"# {work.name}\n"
    else:
        part, note = work.part, Note(work.part.raw)
        for key, value, was in (("have", work.have, part.have), ("places", work.places, part.places), ("projects", work.projects, part.projects),
                                ("datasheet", work.datasheet, part.datasheet)):
            if value != was:
                note.set(key, value)
        if work.counted and part.counted != today:
            note.set("counted", today)
        if note.data() == part.raw and not work.remarks:
            return part.raw
        note.set("updated", today)
    if work.remarks:
        body = note.body.rstrip()
        joined = note.end if re.search(r"(^|\n)- .*$", body) and body.splitlines()[-1].startswith("- 2") else note.end * 2
        note.body = body + joined + "".join(f"- {today}: {r}{note.end}" for r in work.remarks)
    return note.data()
