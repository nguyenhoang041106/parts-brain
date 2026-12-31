"""Writes the notes, all of them or none, and takes the last save back.

What is needed for that is kept in a folder beside the vault, never inside it. The way one file is put in place comes
from the safe-edit guard 0.1.0 by the same author, in a shorter form.
"""
import base64
import contextlib
import errno
import json
import os
import stat
import time

from . import Problem
from .note import Note, table_in


class Changed(Exception):
    """The file is not what it was expected to be. What was found there is still there."""


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


class Keep:
    def __init__(self, vault, folder=None):
        self.vault = os.path.abspath(vault)
        self.folder = os.path.abspath(folder) if folder else self.vault.rstrip("\\/") + " - parts undo"
        if _inside(self.folder, self.vault):
            raise Problem("The folder for undo has to be outside the vault.")

    def save(self, changes, today, mark=""):
        """Writes every change, or none and raises a Problem. A change is (path in the vault, bytes before or None, bytes after)."""
        with self.alone():
            self._recover()
            made = []
            for path, _, _ in changes:
                folder = os.path.dirname(path)
                while folder and folder not in made and not os.path.isdir(self._full(folder)):
                    made.append(folder)
                    folder = os.path.dirname(folder)
            name = f"{max([int(n[:-5]) for n in self._names()] or [0]) + 1:04}.json"
            record = {"vault": self.vault, "today": today, "mark": mark, "state": "started", "folders": sorted(made, key=len, reverse=True),
                      "files": [{"path": p, "old": _pack(old), "new": _pack(new), "date": self._date(p)} for p, old, new in changes]}
            self._write_record(name, record)
            for path, old, new in changes:
                try:
                    os.makedirs(os.path.dirname(self._full(path)), exist_ok=True)
                    self._put(path, new, old)
                except (Changed, OSError) as e:
                    left = self._take_back(name, record)
                    why = "it was changed while this list was open" if isinstance(e, Changed) else _why(e)
                    raise Problem(" ".join([f"{path} could not be written: {why}.", *(left or ["Nothing was changed."])])) from None
            record["state"] = "done"
            self._write_record(name, record)

    def undo(self):
        """Takes the last save back. Gives what could not be taken back."""
        if self._last("done", "started", "taking back"):
            with self.alone():
                if said := self._recover():  # the last save or undo was interrupted, and is put right now
                    return said
                if last := self._last("done"):
                    last[1]["state"] = "taking back"
                    self._write_record(*last)
                    return self._take_back(*last)
        raise Problem("There is nothing to undo.")

    def recover(self):
        """Puts right what a sudden stop left behind. Gives what there is to say about it."""
        if not os.path.isdir(self.folder):
            return []
        with self.alone():
            return self._recover()

    def entered(self, mark):
        """The day on which this list was saved, if it was."""
        return next((r["today"] for _, r in self._records() if mark and r["mark"] == mark and r["state"] == "done"), None)

    @contextlib.contextmanager
    def alone(self):
        try:
            os.makedirs(self.folder, exist_ok=True)
            lock = open(os.path.join(self.folder, "lock"), "a+b")
        except OSError as e:
            raise Problem(f"The folder for undo, {self.folder}, cannot be used: {_why(e)}. Nothing was changed.") from None
        with lock:
            try:
                if os.name == "nt":
                    import msvcrt
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise Problem("Parts brain is busy with this vault in another window. Nothing was changed.") from None
            try:
                yield
            finally:
                if os.name == "nt":
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)

    # what is kept

    def _names(self):
        return sorted(n for n in os.listdir(self.folder) if n.endswith(".json") and n[:-5].isdecimal()) if os.path.isdir(self.folder) else []

    def _records(self):
        for name in reversed(self._names()):
            try:
                record = json.loads(read(os.path.join(self.folder, name)))
                if os.path.normcase(record["vault"]) == os.path.normcase(self.vault):
                    yield name, record
            except (ValueError, KeyError, TypeError):
                pass

    def _last(self, *states):
        return next(((n, r) for n, r in self._records() if r["state"] in states), None)

    def _write_record(self, name, record):
        path = os.path.join(self.folder, "record.tmp")
        try:
            _write(path, json.dumps(record, ensure_ascii=False).encode())
            _patiently(os.replace, path, os.path.join(self.folder, name))
        except OSError as e:
            raise Problem(f"The folder for undo, {self.folder}, cannot be used: {_why(e)}.") from None

    def _recover(self):
        try:
            return self._put_right()
        except OSError as e:
            raise Problem(f"The folder for undo, {self.folder}, cannot be used: {_why(e)}.") from None

    def _put_right(self):
        said = []
        open_records = [(n, r) for n, r in self._records() if r["state"] in ("started", "taking back")]
        held = os.path.join(self.folder, "held.tmp")
        if (late := read(held)) is not None:
            last = self._last("done")
            known = [_unpack(f[k]) for _, r in [*open_records, *([last] if last else [])] for f in r["files"] for k in ("old", "new")]
            if late not in known:
                _patiently(os.replace, held, os.path.join(self.folder, f"rescued {time.time_ns()}.md"))
                said.append(f"A text that was saved in the very moment of the stop is kept in {self.folder}.")
        for name in ("held.tmp", "ready.tmp", "record.tmp"):
            _remove(os.path.join(self.folder, name))
        for name, record in open_records:
            began = "The last save" if record["state"] == "started" else "The last undo"
            said += [f"{began} was interrupted. " + ("It is taken back, so save the list again." if record["state"] == "started" else "It is finished now."),
                     *self._take_back(name, record)]
        return said

    def _take_back(self, name, record):
        said, left = [], []
        for file in reversed(record["files"]):
            try:
                said += self._restore(file["path"], _unpack(file["old"]), _unpack(file["new"]), file["date"])
            except Changed:
                said.append(f"{file['path']} was changed at this very moment, so it stays as it is.")
            except OSError as e:
                said.append(f"{file['path']} could not be put back: {_why(e)}. When that is solved, undo again.")
                left.insert(0, file)
        for folder in record["folders"]:
            with contextlib.suppress(OSError):
                os.rmdir(self._full(folder))
        record.update({"state": "done", "files": left, "mark": ""} if left else {"state": "undone"})
        self._write_record(name, record)
        return said

    def _restore(self, path, old, new, date):
        now = read(self._full(path))
        if now == old:
            return []
        if now == new:
            self._put(path, old, new, date)
            return []
        if now is None:
            return [f"{path} is not there any more, so it was left out."]
        if old is None:
            return [f"{path} was changed after it was made, so it stays."]
        try:
            before, after, note = Note(old), Note(new), Note(now)
            stays = [key for key in after.keys() if after.lines_of(key) != before.lines_of(key) and note.lines_of(key) not in (before.lines_of(key), after.lines_of(key))]
            for key in dict.fromkeys([*after.keys(), *before.keys()]):
                if key not in stays and after.lines_of(key) != before.lines_of(key):
                    note.put_lines(key, before.lines_of(key))
        except Problem as e:
            return [f"{path} was changed since then and stays as it is: {e}."]
        said = [f"{path} was changed by hand since then, so {' and '.join(f'“{k}”' for k in stays)} stays as it is."] if stays else []
        tables = [(at := table_in(n.body)) and n.body[slice(*at)] for n in (before, after, note)]
        if tables[0] and tables[0] != tables[1] and tables[2] != tables[0]:
            if tables[2] == tables[1]:
                note.body = note.body.replace(tables[1], tables[0], 1)
            else:
                said.append(f"{path} was changed by hand since then, so its table stays as it is.")
        if note.data() != now:
            self._put(path, note.data(), now)
        if not tables[1] and (added := after.body[len(before.body.rstrip()):].strip()) and added in note.body:
            said.append(f"{path} was changed by hand since then, so the remark in it stays.")
        return said

    # one file

    def _full(self, path):
        return os.path.join(self.vault, *path.split("/"))

    def _date(self, path):
        try:
            return os.stat(self._full(path)).st_mtime_ns
        except OSError:
            return None

    def _put(self, path, new, old, date=None):
        """Makes `new` of `old`. None means that there is no file.

        A save by Obsidian can fall between the look and the replacement. So the file that is replaced is held by a second
        name for a moment, and goes back if a late save landed in it.
        """
        path, ready, held = self._full(path), os.path.join(self.folder, "ready.tmp"), os.path.join(self.folder, "held.tmp")
        if old is not None and os.path.exists(path) and not os.access(path, os.W_OK):
            raise PermissionError(errno.EACCES, "it is marked as read-only", path)
        _remove(held)  # one that was left there would be taken for the text of this note
        try:
            if new is not None:
                _write(ready, new)
                if old is not None and os.path.exists(path):
                    os.chmod(ready, stat.S_IMODE(os.stat(path).st_mode))
                if date is not None:
                    os.utime(ready, ns=(date, date))
            if old is None:
                self._create(ready, path, new)
                return
            if read(path) != old:
                raise Changed
            if new is None:
                _patiently(os.replace, path, held)
            else:
                with contextlib.suppress(OSError):  # a drive without second names
                    os.link(path, held)
                _patiently(os.replace, ready, path)
            time.sleep(0.03)
            late = read(held)
            if late is not None and late != old:
                if new is None and os.path.exists(path):
                    _patiently(os.replace, held, os.path.join(self.folder, f"rescued {time.time_ns()}.md"))
                elif read(path) == new:
                    _patiently(os.replace, held, path)
                raise Changed
        finally:
            for name in (ready, held):
                with contextlib.suppress(OSError):
                    _remove(name)

    def _create(self, ready, path, new):
        try:
            os.link(ready, path)  # unlike a replacement, this fails if a file is there
        except FileExistsError:
            raise Changed from None
        except OSError:
            try:
                with open(path, "xb") as f:
                    f.write(new)
            except FileExistsError:
                raise Changed from None


def _inside(path, folder):
    path, folder = (os.path.normcase(os.path.realpath(p)) for p in (path, folder))
    return path == folder or path.startswith(folder.rstrip("\\/") + os.sep)


def _why(e):
    if isinstance(e, PermissionError) and "read-only" not in (e.strerror or ""):
        return "Windows did not allow it. It may be open in another program"
    return e.strerror or str(e)


def _pack(data):
    return None if data is None else base64.b64encode(data).decode()


def _unpack(text):
    return None if text is None else base64.b64decode(text)


def _write(path, data):
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def _remove(path):
    with contextlib.suppress(FileNotFoundError):
        _patiently(os.remove, path)


def _patiently(do, *paths):
    """On Windows a file is often held for a moment: by Obsidian, OneDrive or a virus scanner."""
    for _ in range(5):
        try:
            return do(*paths)
        except PermissionError:
            time.sleep(0.1)
    return do(*paths)
