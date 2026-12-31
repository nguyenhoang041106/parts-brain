"""What a project needs, and what of it is missing. One note for each project, with a table that can be changed by hand."""
import re
from copy import copy
from dataclasses import dataclass, field, replace

from . import Problem
from .bom import Row, read_bom
from .entry import read_list
from .match import match
from .names import fold, read_name
from .note import Date, Note, table_in
from .store import PartsList, as_list, target
from .table import MISSING
from .work import Work, new_bytes

NEW = "new"
HEAD = ["Part", "Need", "On the board", "KiCad"]


@dataclass
class Line:
    """One line of the list, looked up in the vault."""
    row: Row
    part: Work | None
    name: str
    need: int  # for all boards
    have: int | None
    missing: int
    maybe: list
    say: str


@dataclass
class ProjectPlan:
    project: str
    boards: int
    built: bool
    lines: list
    missing: list
    to_check: list
    changes: list = field(default_factory=list)
    hints: list = field(default_factory=list)


def typed(lines):
    """The needs in a list that was typed: “2x N20 motor”."""
    for line in lines:
        if line.problem or line.how != "count":
            raise Problem(f"Line {line.number}: {line.problem or 'Write how many the project needs, for example “2x N20 motor”.'}")
    return [Row(line.part.name, line.amount) for line in lines]


def read_needs(text):
    """The needs in a file, from KiCad or typed: what make_list takes, and what there is to say about it."""
    if bom := read_bom(text):
        return {"kicad": bom.rows}, [*bom.hints, *(f"Left out: {x}." for x in bom.left_out)]
    return {"add": typed(read_list(text))}, []


def look(store, project):
    """How a project stands, from its note. Works out no changes but those that make the note true again."""
    return make_list(store, project, None)


def make_list(store, project, today, kicad=None, add=None, boards=None, take=None):
    """The parts list of a project with new rows: those from KiCad take the place of the ones that came from KiCad before, typed ones are added.

    `take` says which part of the vault is meant by a line: {name in the list: name of the part, or NEW if none of them is}.
    """
    store = copy(store)
    store.taken = set(store.taken)
    link, own = _own(store, project)
    if own is None:
        if kicad is None and add is None:
            raise Problem(f"There is no parts list for “{_shown(link)}” yet.")
        note = Note(b"")
        for key, value in (("tags", ["parts-list"]), ("project", link), ("boards", 1), ("built", Date("false")), ("missing", []), ("to_check", []),
                           ("updated", Date(today))):
            note.set(key, value)
        note.body = f"# Parts for {_shown(link)}\n\n{_table([], store, chr(10))}\n"
        own = PartsList("", b"", note)
    else:
        own = PartsList(own.path, own.raw, Note(own.raw))
    works = [Work(p.named, p) for p in store.parts]
    old = _rows(own)
    rows = old if kicad is None else [*(r for r in old if not (r.refs or r.label)), *map(replace, kicad)]
    rows = _added(rows, map(replace, add or ()))
    for row in rows:
        row.more = row.more or next((r.more for r in old if (r.label or r.name) == (row.label or row.name)), [])
    if boards is not None and boards != _boards(own):
        own.note.set("boards", boards)
    for name, part in (take or {}).items():
        _take(store, rows, works, name, part)
    lines = _lines(rows, works, _boards(own))
    if today:
        for line in lines:
            if line.part:
                line.row.link = line.part.stem
                if target(link) not in map(target, line.part.projects):
                    line.part.projects.append(link)
        if [_as_text(r) for r in rows] != [_as_text(r) for r in _rows(own)]:
            _put(own, rows, store)
    return _finish(store, own, works, today, lines)


def build(store, project, today):
    """The project is built: its parts are taken out, and its list is no longer checked."""
    link, own = _own(store, project)
    if own is None:
        raise Problem(f"There is no parts list for “{_shown(link)}” yet.")
    if own.built:
        raise Problem(f"“{_shown(link)}” is already marked as built. To build it again, take away the tick at “built” in {own.path} first.")
    works = [Work(p.named, p) for p in store.parts]
    now = _lines(_rows(own), works, _boards(own))
    if missing := _missing(now):
        raise Problem(f"Still missing: {', '.join(missing)}. Enter what you bought, or count again.")
    hints = []
    for line in now:
        if line.part and line.have is not None:
            line.part.have -= line.need
        elif line.need:
            hints.append(f"{line.name} was not taken out: {line.say or 'it is not certain which part it is'}.")
    own = PartsList(own.path, own.raw, Note(own.raw))
    own.note.set("built", Date("true"))
    plan = _finish(store, own, works, today, now)
    plan.hints = hints
    return plan


def connect(store, works):
    """A part that was only a name in a parts list until now gets the project."""
    for one in store.lists:
        for line in _lines(_rows(one), works, 1) if not one.built else ():
            if line.part and not line.row.link and target(one.project) not in map(target, line.part.projects):
                line.part.projects.append(one.project)


def refresh(store, works, today):
    """Brings every parts list up to date: “missing”, “to_check”, and links to parts that are new. Gives the changes and what is new, in words."""
    changes, news = [], []
    lists = [PartsList(x.path, x.raw, Note(x.raw)) for x in store.lists]
    looked_up = _look_up(lists, works)
    for one in lists:
        missing, to_check = _state(one, lists, looked_up)
        before = as_list(one.note.get("missing"))
        new = [line for line in looked_up.get(one.path, ()) if line.part and not line.row.link]
        for line in new:
            line.row.link = line.part.stem
        if new:
            _put(one, [line.row for line in looked_up[one.path]], store)
        if _set_state(one, missing, to_check, today):
            changes.append((one.path, one.raw, one.note.data()))
        if missing != before:
            news.append(f"{_shown(one.project)} is missing {', '.join(missing)}." if missing else f"{_shown(one.project)}: nothing is missing any more.")
    return changes, news


def to_buy(plan):
    """What is missing, as a list to enter once it has arrived."""
    text = ""
    for one in plan.missing:
        name = one.split("x ", 1)[1]
        line = f"+{one} #{plan.project}"
        back = read_list(line)
        good = len(back) == 1 and not back[0].problem and back[0].part.key == read_name(name).key and back[0].projects == (plan.project,)
        text += f"{line}\n" if good else f"/// {one}: write this one in your own words\n"
    return text


def _own(store, project):
    if not project.strip():
        raise Problem("Which project? Write the name of its note.")
    link = store.project(project)
    found = [x for x in store.lists if target(x.project) == target(link)]
    if len(found) > 1:
        raise Problem(f"{' and '.join(x.path for x in found)} are both for “{_shown(link)}”. Keep one of them.")
    return link, found[0] if found else None


def _shown(link):
    return re.sub(r"[\[\]]", "", link).rsplit("|", 1)[-1].rsplit("/", 1)[-1]


def _boards(one):
    boards = one.note.get("boards")
    return int(boards) if isinstance(boards, str) and re.fullmatch(r"\d{1,4}", boards) else 1


def _finish(store, own, works, today, lines):
    new_note = not own.path
    if new_note:
        own.path = store.new_path(f"Parts for {_shown(own.project)}")
    lists = [own if x.path == own.path else PartsList(x.path, x.raw, Note(x.raw)) for x in store.lists] + ([own] if new_note else [])
    changes = [(w.path, w.part and w.part.raw, new) for w in works if today and (new := new_bytes(w, today)) != (w.part and w.part.raw)]
    looked_up = _look_up(lists, works)
    for one in lists if today else ():
        _set_state(one, *_state(one, lists, looked_up), today)
        if one.note.data() != one.raw:
            changes.append((one.path, one.raw if one.raw else None, one.note.data()))
    base = f"{store.folder}/Missing parts.base"
    if new_note and not store.lists and not store.exists(base):
        changes.append((base, None, MISSING.replace("FOLDER", store.folder).encode()))
    return ProjectPlan(_shown(own.project), _boards(own), own.built, lines, *_state(own, lists, looked_up), changes)


def _look_up(lists, works):
    """The lines of every list that is not built yet."""
    return {x.path: _lines(_rows(x), works, _boards(x)) for x in lists if not x.built}


def _state(one, lists, looked_up):
    """What is missing for one list, and what cannot be said."""
    if one.built:
        return [], []
    lines = looked_up[one.path]
    to_check = [] if lines else ["the parts list is empty"]
    for line in lines:
        if line.say:
            to_check.append(f"{line.name}: {line.say}")
    own = _needs(lines)
    others = {path: _needs(found) for path, found in looked_up.items() if path != one.path}
    for path, (part, need) in own.items():
        too = [(_shown(x.project), others[x.path][path][1]) for x in lists if x.path in others and path in others[x.path]]
        short = need + sum(n for _, n in too) - (part.have or 0)
        if too and part.have is not None and need <= part.have and short > 0:
            to_check.append(f"{part.name}: {' and '.join(f'{name} needs {n}' for name, n in too)} too, together {short} too few")
    return _missing(lines), to_check


def _set_state(one, missing, to_check, today):
    before = one.raw
    for key, value in (("missing", missing), ("to_check", to_check)):
        if as_list(one.note.get(key)) != value:
            one.note.set(key, value)
    if one.note.data() == before:
        return False
    one.note.set("updated", Date(today))
    return True


def _needs(lines):
    needs = {}
    for line in lines:
        if line.part and line.need:
            needs[line.part.path] = (line.part, needs.get(line.part.path, (None, 0))[1] + line.need)
    return needs


def _missing(lines):
    together = {}
    for line in lines:
        if line.missing:
            together[line.name] = together.get(line.name, 0) + line.missing
    return [f"{n}x {name}" for name, n in together.items()]


def _lines(rows, works, boards):
    lines, taken = [], {}
    for row in rows:
        found = match(works, row)
        part, need = found.part, (row.need or 0) * boards
        name, have, missing, say = part.name if part else row.name, part.have if part else 0, 0, ""
        if row.need is None:
            say = f"“{row.written}” at “Need” is not a number"
        elif found.maybe:
            names = list(dict.fromkeys(p.name for p in found.maybe))
            have, say = None, f"is it {' or '.join(names)}?" if len(names) == len(found.maybe) else "it has more than one note, put them together in one"
        elif part and part.have is None:
            say = "not counted yet"
        elif part:
            left = max(0, part.have - taken.get(part.path, 0))
            taken[part.path] = taken.get(part.path, 0) + need
            missing = max(0, need - left)
        else:
            missing, say = need, found.say
        lines.append(Line(row, part, name, need, have, missing, found.maybe, say))
    return lines


def _take(store, rows, works, name, part):
    ways = (lambda x: x.row.label, lambda x: x.name, lambda x: x.row.name, lambda x: x.row.label.split(", ")[0])
    now = _lines(rows, works, 1)
    lines = next(filter(None, ([x for x in now if fold(way(x)) == fold(name)] for way in ways)), [])
    if not lines:
        raise Problem(f"There is no line “{name}” in the parts list.")
    if part == NEW:
        named = read_name(lines[0].row.name)
        found = [w for w in works if w.named.key == named.key][:1] or [Work(named)]
        if not found[0].path:
            found[0].have, found[0].path = 0, store.new_path(named.name)
            works.append(found[0])
    else:
        wanted = read_name(part)
        found = [w for w in works if w.named.key == wanted.key] or [w for w in works if fold(w.stem) == fold(part)]
        if len(found) != 1:
            raise Problem(f"There is no part “{part}”." if not found else f"“{part}” is there more than once.")
    for line in lines:
        line.row.link, label = found[0].stem, line.row.label
        if label:
            for work in works:
                if work is not found[0] and label in work.labels:
                    work.labels.remove(label)
            if label not in found[0].labels:
                found[0].labels.append(label)


def _added(old, new):
    rows = list(old)
    for row in new:
        same = next((i for i, r in enumerate(rows) if not (r.refs or r.label) and read_name(r.name).key == read_name(row.name).key), None)
        if same is None:
            rows.append(row)
        else:
            row.link = rows[same].link
            rows[same] = row
    return [r for r in rows if r.need != 0]


# the table in the note

def _rows(one):
    at = table_in(one.note.body)
    if not at:
        return []
    head, *lines = [_cells(line) for line in one.note.body[slice(*at)].splitlines()]
    places = {fold(cell): i for i, cell in enumerate(head)}
    added = [i for i, cell in enumerate(head) if cell not in HEAD]
    rows = []
    for cells in lines:
        part, need, refs, label = (cells[i] if (i := places.get(fold(h), 99)) < len(cells) else "" for h in HEAD)
        if not part or re.fullmatch(r":?-+:?", part):
            continue
        linked = re.fullmatch(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|([^\[\]]*))?\]\]", part)
        link = linked[1].rsplit("/", 1)[-1].strip() if linked else ""
        rows.append(Row(link or part, int(need) if re.fullmatch(r"\d{1,6}", need) else None, refs, label, link,
                        "" if re.fullmatch(r"\d{1,6}", need) else need, [cells[i] if i < len(cells) else "" for i in added]))
    return rows


def _put(one, rows, store):
    start, end = table_in(one.note.body) or (len(one.note.body), len(one.note.body))
    one.note.body = one.note.body[:start] + _table(rows, store, one.note.end, _more(one)) + one.note.body[end:]


def _more(one):
    at = table_in(one.note.body)
    return [cell for cell in _cells(one.note.body[slice(*at)].splitlines()[0]) if cell not in HEAD] if at else []


def _cells(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.replace("\\|", "|").strip() for c in cells[1:-1 if line.rstrip().endswith("|") else None]]


def _table(rows, store, end, more=()):
    lines = [[*HEAD, *more], ["---"] * (len(HEAD) + len(more))]
    for row in rows:
        path = next((p.path for p in store.parts if p.stem == row.link), "") if row.link else ""
        lines.append([store.link(path) if path else f"[[{row.link}]]" if row.link else row.name, row.written if row.need is None else str(row.need), row.refs, row.label, *(row.more or [""] * len(more))])
    return end.join("|" + "|".join(c if c == "---" else f" {c.replace('|', chr(92) + '|')} " for c in cells) + "|" for cells in lines)


def _as_text(row):
    return row.link or row.name, bool(row.link), row.need, row.refs, row.label
