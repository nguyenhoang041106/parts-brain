"""The commands, for those who prefer them to the window, and for the vault test lab."""
import argparse
import datetime
import sys

from . import VERSION, Problem
from .entry import decode, read_list
from .files import Keep
from .plan import make
from .search import find
from .sheet import sheet
from .store import Store


def main(words):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not words:
        from .window import show
        return show()
    ask = argparse.ArgumentParser(prog="parts_brain.py", description="Keeps your electronic parts as notes in an Obsidian vault.")
    ask.add_argument("--version", action="version", version=f"Parts brain {VERSION}")
    does = ask.add_subparsers(dest="do", required=True, metavar="COMMAND")
    for name, text in (("check", "show what a list would change, and write nothing"), ("save", "write a list into the vault"),
                       ("find", "find parts"), ("sheet", "print a list to count with"), ("undo", "take the last save back")):
        one = does.add_parser(name, help=text, description=text)
        one.add_argument("vault")
        one.add_argument("--folder", help="the folder for parts inside the vault (wiki/parts, or parts if there is no wiki)")
        one.add_argument("--keep", help="the folder for undo, outside the vault")
        if name in ("check", "save"):
            one.add_argument("list", help="a text file with one part on each line")
            one.add_argument("--today", type=_day, default=str(datetime.date.today()), help="the date to write, as 2026-12-31")
        if name == "save":
            one.add_argument("--again", action="store_true", help="enter a list with + or - a second time")
        if name in ("find", "sheet"):
            one.add_argument("words", nargs="*")
    try:
        return _do(ask.parse_args(words))
    except Problem as e:
        print(e)
        return 1


def _day(text):
    return str(datetime.date.fromisoformat(text))


def _do(ask):
    keep = Keep(ask.vault, ask.keep)
    if ask.do == "undo":
        Store(ask.vault, ask.folder)
        print("\n".join(["The last save was taken back.", *keep.undo()]))
        return 0
    if ask.do == "save":
        for said in keep.recover():
            print(said)
    store = Store(ask.vault, ask.folder)
    for trouble in store.trouble:
        print(f"! {trouble}")
    if ask.do == "find":
        found = find(store, " ".join(ask.words))
        for part in found:
            print(" | ".join([part.name, "not counted" if part.have is None else str(part.have), ", ".join(part.places) or "no place", *part.projects]))
        print(f"{many(len(found), 'part')} found.")
        return 0 if found else 1
    if ask.do == "sheet":
        text = sheet(store, " ".join(ask.words))
        if text is None:
            raise Problem(f"There is no place “{' '.join(ask.words)}”. Known places: {', '.join(store.places.values()) or 'none yet'}.")
        print(text, end="")
        return 0
    lines = load(ask.list)
    plan = make(store, lines, ask.today)
    if ask.do == "save" and not ask.again and (day := keep.entered(plan.mark)):
        print(f"This list has + or - in it and was already entered on {day}, so nothing was written. Add --again to enter it a second time.")
        return 0
    print("\n".join(describe(plan)))
    if plan.problems:
        raise Problem(f"{many(len(plan.problems), 'line')} with a problem. Nothing was written.")
    if ask.do == "check":
        print(f"{summary(plan)} Nothing was written: this was only a check.")
        return 0
    if plan.changes:
        keep.save(plan.changes, ask.today, plan.mark)
    print(f"{summary(plan)} " + (f"Saved in {store.folder}." if plan.changes else "Everything is in the vault already."))
    return 0


def load(path):
    try:
        with open(path, "rb") as f:
            lines = read_list(decode(f.read()))
    except OSError as e:
        raise Problem(f"The list {path} could not be read: {e.strerror}.") from None
    if not lines:
        raise Problem("The list is empty.")
    return lines


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def summary(plan):
    notes = [c for c in plan.changes if c[0].endswith(".md")]
    new = sum(old is None for _, old, _ in notes)
    return f"{len(plan.rows)} {'entry' if len(plan.rows) == 1 else 'entries'}: {many(new, 'new part')}, {many(len(notes) - new, 'changed part')}."


def amount(row):
    now = "?" if row.after is None else str(row.after)
    return now if row.what == "new" or row.before == row.after else f"{'?' if row.before is None else row.before} → {now}"


def describe(plan):
    text = []
    for row in plan.rows:
        if row.problem:
            text += [f"Line {row.line.number}: PROBLEM  {row.line.text}", f"    {row.problem}"]
        else:
            text.append(f"Line {row.line.number}: {row.what:<11} {row.name}  [{amount(row)}]" + (f"  @{', '.join(row.places)}" if row.places else ""))
            text += [f"    {hint}" for hint in row.hints]
    return text
