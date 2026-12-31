"""Looks at a vault: the parts, the places, the projects. Changes nothing."""
import os
import re
import unicodedata
from dataclasses import dataclass
from difflib import get_close_matches

from . import Problem
from .names import Named, fold, read_name
from .note import Note

RESERVED = {"con", "prn", "aux", "nul", *(f"{x}{n}" for x in ("com", "lpt") for n in range(1, 10))}


@dataclass
class Part:
    path: str
    raw: bytes
    note: Note
    named: Named
    have: int | None
    places: list
    projects: list
    datasheet: str

    @property
    def name(self):
        return self.named.name

    @property
    def kind(self):
        return self.note.get("kind") or self.named.kind

    @property
    def counted(self):
        return self.note.get("counted") or ""


    @property
    def stem(self):
        return _stem(self.path)

    @property
    def labels(self):
        """What KiCad calls this part, as it was chosen before."""
        return as_list(self.note.get("kicad"))


@dataclass
class PartsList:
    """The note that says what a project needs."""
    path: str
    raw: bytes
    note: Note

    @property
    def project(self):
        return (as_list(self.note.get("project")) or [""])[0]

    @property
    def built(self):
        return str(self.note.get("built")).casefold() in ("true", "yes")


def as_list(value):
    return [] if value is None else [value] if isinstance(value, str) else [v for v in value if v]


def target(link):
    """The note that a link leads to: “[[a/B|C]]” gives “b”."""
    return fold(re.sub(r"[\[\]]|[|#].*", "", link).rsplit("/", 1)[-1].strip())


class Store:
    def __init__(self, vault, folder=None):
        self.vault = os.path.abspath(vault)
        if not os.path.isdir(self.vault):
            raise Problem(f"There is no folder {self.vault}.")
        if not os.path.isdir(os.path.join(self.vault, ".obsidian")):
            raise Problem("This folder is not a vault: it has no folder .obsidian inside. Choose the folder that you open in Obsidian.")
        self.folder = self._folder(folder)
        self.parts, self.lists, self.trouble, self.notes = [], [], [], []
        for top, folders, names in os.walk(self.vault):
            folders[:] = sorted(f for f in folders if not f.startswith("."))
            here = os.path.relpath(top, self.vault).replace(os.sep, "/")
            self.notes += [n if here == "." else f"{here}/{n}" for n in sorted(names) if n.lower().endswith(".md") and not n.startswith(".")]
        self.taken = {_plain(_stem(n)) for n in self.notes}
        for path in self.notes:
            if path.startswith(self.folder + "/"):
                self._read(path)
        self._tell_doubles()
        self.places = {}
        for part in self.parts:
            for place in part.places:
                self.places.setdefault(fold(place), place)

    def _folder(self, folder):
        if folder is None:
            return "wiki/parts" if os.path.isdir(os.path.join(self.vault, "wiki")) else "parts"
        steps = folder.strip().replace("\\", "/").strip("/").split("/")
        if folder.strip()[:1] == "/" or any(not s or s.startswith(".") or re.search(r'[:*?"<>|]', s) for s in steps):
            raise Problem(f"“{folder}” cannot be the folder for parts. Write a folder inside the vault, for example wiki/parts.")
        return "/".join(steps)

    def _read(self, path):
        try:
            with open(os.path.join(self.vault, path), "rb") as f:
                raw = f.read()
            note = Note(raw)
        except Problem as e:
            self.trouble.append(f"{path} was left out: {e}.")
            return
        except OSError as e:
            self.trouble.append(f"{path} was left out: it could not be read ({e.strerror}).")
            return
        tags = [t.lstrip("#").casefold() for t in as_list(note.get("tags"))]
        if "parts-list" in tags:
            self.lists.append(PartsList(path, raw, note))
        if "part" not in tags or "parts-list" in tags:
            return
        name = note.get("part")
        have = note.get("have")
        if have is not None and not (isinstance(have, str) and re.fullmatch(r"\d{1,9}", have)):
            self.trouble.append(f"{path}: “have” is “{have}”, which is not a whole number. It counts as not counted.")
            have = None
        sheet = note.get("datasheet")
        self.parts.append(Part(path, raw, note, read_name(name if isinstance(name, str) else _stem(path)), int(have) if have else None,
                               as_list(note.get("places")), as_list(note.get("projects")), as_list(sheet)[0] if sheet else ""))

    def _tell_doubles(self):
        self.doubles = {}
        for part in self.parts:
            self.doubles.setdefault(part.named.key, []).append(part.path)
        self.doubles = {k: v for k, v in self.doubles.items() if len(v) > 1}
        self.trouble += [f"{' and '.join(v)} are the same part. Put them together in one note." for v in self.doubles.values()]

    def project(self, name):
        """The link to a project note."""
        wanted = target(name)
        own = [n for n in self.notes if any(fold(f) == "projects" for f in n.split("/")[:-1])]
        for notes, fits in ((own, str.__eq__), (self.notes, str.__eq__), (own, str.startswith)):
            found = [n for n in notes if wanted and fits(fold(_stem(n)), wanted)]
            if len(found) == 1:
                return self.link(found[0])
            if found:
                raise Problem(f"“{name}” fits more than one note: {', '.join(sorted(_stem(n) for n in found)[:5])}. Write more of the name.")
        names = {fold(_stem(n)): _stem(n) for n in own}
        near = [names[k] for k in get_close_matches(wanted, names, 3, 0.6)]
        raise Problem(f"There is no project note “{name}”." + (f" Is it {' or '.join(f'“{n}”' for n in near)}?" if near else " Make that note first."))

    def projects(self):
        """The names to choose from: every note in a folder “projects”, and what has a parts list."""
        names = {fold(_stem(n)): _stem(n) for n in self.notes if any(fold(f) == "projects" for f in n.split("/")[:-1])}
        for one in self.lists:
            names.setdefault(target(one.project), re.sub(r"[\[\]]", "", one.project).rsplit("|", 1)[-1].rsplit("/", 1)[-1])
        return sorted(names.values(), key=fold)

    def link(self, path):
        stem = _stem(path)
        return f"[[{path[:-3]}|{stem}]]" if sum(_plain(_stem(n)) == _plain(stem) for n in self.notes) > 1 else f"[[{stem}]]"

    def place(self, name):
        """The place as it is already written in the vault, and whether it is new."""
        known = self.places.get(fold(name))
        return (known or name), known is None

    def exists(self, path):
        return os.path.lexists(os.path.join(self.vault, path))

    def new_path(self, name):
        stem = re.sub(r'[:*?"<>|#^\[\]]', " ", name.replace("/", "-").replace("\\", "-"))
        stem = unicodedata.normalize("NFC", " ".join(stem.split()).strip(". ") or "Part")
        for ending in ("", " (part)", *(f" (part {n})" for n in range(2, 10_000))):
            if _plain(stem + ending) not in self.taken and (stem + ending).casefold().split(".")[0] not in RESERVED:
                self.taken.add(_plain(stem + ending))
                return f"{self.folder}/{stem}{ending}.md"


def _stem(path):
    return path.rsplit("/", 1)[-1][:-3]


def _plain(name):
    return unicodedata.normalize("NFC", name).casefold()
