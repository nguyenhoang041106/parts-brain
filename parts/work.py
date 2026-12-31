"""One part while something is worked out, and the note that comes out of it."""
import re

from .note import Date, Note


class Work:
    """One part while a list goes over it."""

    def __init__(self, named, part=None):
        self.named, self.part = named, part
        self.have = part.have if part else None
        self.places = list(part.places) if part else []
        self.projects = list(part.projects) if part else []
        self.datasheet = part.datasheet if part else ""
        self.labels = list(part.labels) if part else []
        self.path = part.path if part else ""
        self.remarks, self.counted = [], False

    @property
    def name(self):
        return self.part.name if self.part else self.named.name

    @property
    def stem(self):
        return self.path.rsplit("/", 1)[-1][:-3]

    def state(self):
        return self.have, tuple(self.places), tuple(self.projects), self.datasheet, tuple(self.remarks), self.counted


def new_bytes(work, today):
    """The note as it will be. The same bytes if there is nothing new to say."""
    today = Date(today)
    if not work.part:
        note = Note(b"")
        note.set("tags", ["part"])
        for key, value in (("part", work.name), ("kind", work.named.kind), ("have", work.have), ("places", work.places), ("projects", work.projects),
                           ("datasheet", work.datasheet or None), ("counted", today if work.counted else None), ("updated", today), *([("kicad", work.labels)] if work.labels else [])):
            note.set(key, value)
        note.body = f"# {work.name}\n"
    else:
        part, note = work.part, Note(work.part.raw)
        for key, value, was in (("have", work.have, part.have), ("places", work.places, part.places), ("projects", work.projects, part.projects),
                                ("datasheet", work.datasheet, part.datasheet), ("kicad", work.labels, part.labels)):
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
