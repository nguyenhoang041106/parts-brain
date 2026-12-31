"""The commands, for those who prefer them to the window, and for the vault test lab."""
import argparse
import datetime
import sys

from . import VERSION, Problem
from .entry import decode, read_list
from .files import Keep
from .labels import Sheet, for_parts, for_places, html, write
from .plan import make
from .project import NEW, build, look, make_list, read_needs, to_buy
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
                       ("find", "find parts"), ("sheet", "print a list to count with"), ("undo", "take the last save back"),
                       ("need", "show what a project needs and what is missing, from KiCad or typed"), ("buy", "print what is missing, ready to enter when it is there"),
                       ("built", "take the parts of a finished project out"), ("labels", "make a page with labels to print")):
        one = does.add_parser(name, help=text, description=text)
        one.add_argument("vault")
        one.add_argument("--folder", help="the folder for parts inside the vault (wiki/parts, or parts if there is no wiki)")
        one.add_argument("--keep", help="the folder for undo, outside the vault")
        if name in ("check", "save"):
            one.add_argument("list", help="a text file with one part on each line")
        if name in ("need", "buy", "built"):
            one.add_argument("project", nargs=None if name == "built" else "?", help="the name of the project note")
        if name == "need":
            one.add_argument("list", nargs="?", help="a parts list from KiCad (CSV), or a text file with lines like 2x N20 motor")
            one.add_argument("--boards", type=_boards, help="how many of it you build")
            one.add_argument("--take", action="append", default=[], metavar="LINE=PART", help=f"which part a line means, or LINE={NEW} if you do not have it yet")
            one.add_argument("--save", action="store_true", help="write it into the vault")
        if name == "labels":
            one.add_argument("--to", required=True, help="the page to write, for example labels.html, outside the vault")
            one.add_argument("--places", action="store_true", help="labels for boxes instead of parts")
            for option, value, text in (("size", "50x20", "one label"), ("edge", "10x10", "the edge of the paper, left x top"), ("gap", "0x0", "between two labels")):
                one.add_argument(f"--{option}", default=value, metavar="WxH", help=f"{text}, in mm ({value})")
            one.add_argument("--skip", type=int, default=0, help="how many labels of the first sheet are used up")
        if name in ("check", "save", "need", "built"):
            one.add_argument("--today", type=_day, default=str(datetime.date.today()), help="the date to write, as 2026-12-31")
        if name == "save":
            one.add_argument("--again", action="store_true", help="enter a list with + or - a second time")
        if name in ("find", "sheet", "labels"):
            one.add_argument("words", nargs="*")
    try:
        return _do(ask.parse_args(words))
    except Problem as e:
        print(e)
        return 1


def _day(text):
    return str(datetime.date.fromisoformat(text))


def _boards(text):
    if not text.isdecimal() or not 0 < int(text) < 10_000:
        raise argparse.ArgumentTypeError(f"{text} is not a number of boards")
    return int(text)


def _do(ask):
    keep = Keep(ask.vault, ask.keep)
    if ask.do == "undo":
        Store(ask.vault, ask.folder)
        print("\n".join(["The last save was taken back.", *keep.undo()]))
        return 0
    if ask.do in ("save", "need", "built"):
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
    if ask.do == "labels":
        labels = for_places(store) if ask.places else for_parts(find(store, " ".join(ask.words)))
        path = write(ask.to, html(labels, Sheet(ask.size, ask.edge, ask.gap), max(0, ask.skip)), store.vault)
        print(f"{many(len(labels), 'label')} in {path}. Open it in the browser and print it.")
        return 0
    if ask.do == "buy":
        projects = [ask.project] if ask.project else [x.project for x in store.lists if not x.built]
        return _each(projects, lambda p: print(to_buy(look(store, p)), end=""))
    if ask.do in ("need", "built"):
        return _project(ask, store, keep)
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


def _each(projects, do):
    """A project with a problem does not keep the others from being shown."""
    code = 0
    for project in projects:
        try:
            do(project)
        except Problem as e:
            print(f"! {e}")
            code = 1
    return code


def _project(ask, store, keep):
    if ask.do == "built":
        plan = build(store, ask.project, ask.today)
        keep.save(plan.changes, ask.today)
        taken = len({line.part.path for line in plan.lines if line.part and line.have is not None})
        print("\n".join([f"{plan.project} is built. {many(taken, 'part')} {'was' if taken == 1 else 'were'} taken out of the counts.", *plan.hints]))
        return 0
    if not ask.project:
        if not store.lists:
            print("There is no parts list yet. Give the name of a project and a list from KiCad.")
        return _each([x.project for x in store.lists], lambda p: print(standing(look(store, p))))
    if any("=" not in t for t in ask.take):
        raise Problem("Write --take as LINE=PART, for example --take \"LM358=LM358N\".")
    take = dict(t.split("=", 1) for t in ask.take)
    needs, said = read_needs(text_of(ask.list)) if ask.list else ({}, [])
    if not (needs or take or ask.boards):
        plan = look(store, ask.project)
    else:
        plan = make_list(store, ask.project, ask.today, boards=ask.boards, take=take, **needs)
    for line in plan.lines:
        numbers = f"need {line.need}" + ("" if line.have is None else f", have {line.have}, missing {line.missing}")
        print(f"{line.name}  [{numbers}]" + (f"  {line.say}" if line.say else ""))
    print("\n".join([*said, standing(plan)]))
    if any(line.maybe for line in plan.lines):
        print(f'Say which part is meant with --take "LINE=PART", or --take "LINE={NEW}" if you do not have it yet.')
    if not plan.changes:
        print("Everything is in the vault already.")
    elif ask.save:
        keep.save(plan.changes, ask.today)
        print(f"{changed(plan)} Saved in {store.folder}.")
    else:
        print(f"{changed(plan)} Nothing was written: this was only a check. Add --save to write it.")
    return 0


def standing(plan):
    """How a project stands, in one or two sentences."""
    if plan.built:
        return f"{plan.project} is built."
    boards = f" for {plan.boards} boards" if plan.boards > 1 else ""
    text = f"{plan.project} is missing {', '.join(plan.missing)}{boards}." if plan.missing else f"Nothing is missing{boards} for {plan.project}." if not plan.to_check else ""
    return " ".join([text or f"{plan.project} is not certain yet.", *(["To check: " + "; ".join(plan.to_check) + ("" if plan.to_check[-1][-1] in ".?" else ".")] if plan.to_check else [])])


def changed(plan):
    notes = [c for c in plan.changes if c[0].endswith(".md")]
    lists = [c for c in notes if b"parts-list" in c[2]]
    new = sum(old is None for _, old, _ in lists)
    return " and ".join(filter(None, [many(new, "new parts list") if new else "", many(len(lists) - new, "changed parts list") if len(lists) > new else "",
                                      many(len(notes) - len(lists), "changed part") if len(notes) > len(lists) else ""])) + "."


def text_of(path):
    try:
        with open(path, "rb") as f:
            return decode(f.read())
    except OSError as e:
        raise Problem(f"The list {path} could not be read: {e.strerror}.") from None


def load(path):
    lines = read_list(text_of(path))
    if not lines:
        raise Problem("The list is empty.")
    return lines


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def summary(plan):
    return " ".join([f"{len(plan.rows)} {'entry' if len(plan.rows) == 1 else 'entries'}: {many(plan.new, 'new part')}, {many(plan.changed, 'changed part')}.", *plan.news])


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
