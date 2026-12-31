"""The window: enter and count, projects, find, undo."""
import contextlib
import datetime
import json
import os
import re
import tkinter as tk
import traceback
import webbrowser
from tkinter import filedialog, font, messagebox, ttk
from urllib.parse import quote

from . import VERSION, Problem
from .commands import amount, changed, many, standing, summary, text_of
from .entry import read_list
from .files import Keep
from .labels import Sheet, for_parts, for_places, html, write
from .plan import make
from .project import NEW, build, make_list, read_needs, to_buy, typed
from .search import find
from .sheet import sheet
from .store import Store

SETTINGS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json")
HELP = """One part on each line:

25 10k resistor @Box 1       25 counted, in Box 1
+10 10k resistor             10 bought
-3 10k resistor              3 used
? LDR                        not counted yet
1x 12V relay                 with x if the name starts with a number
20x 10k, 22k resistor        two parts, 20 of each
1x ESP32 #Line robot         used in this project
2 LM7805 https://… // spare  its datasheet, then a remark

A line with only @Box 1 goes for all lines below it."""


def show():
    Window().root.mainloop()
    return 0


def open_link(link):
    if os.name == "nt":
        os.startfile(link)
    else:
        webbrowser.open(link)


class Window:
    def __init__(self, settings=SETTINGS):
        if os.name == "nt":
            with contextlib.suppress(Exception):  # sharp letters on a screen with 125 % or 150 %
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
        self.settings_file, self.settings = settings, {}
        self.store = self.keep = self.waiting = self.shown = None
        self.last_text, self.told, self.alive = "", None, True
        self.needs_plan = None
        self.root = root = tk.Tk()
        root.title(f"Parts brain {VERSION}")
        self.scale = max(1, root.winfo_fpixels("1i") / 96)  # tables do not grow by themselves on a sharp screen
        ttk.Style(root).configure("Treeview", rowheight=int(font.nametofont("TkDefaultFont", root).metrics("linespace") * 1.4))
        root.minsize(int(900 * self.scale), int(560 * self.scale))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.fault
        self.vault_name, self.said, self.place, self.words, self.project, self.boards, self.more, self.meant, self.size, self.skip = (tk.StringVar(root) for _ in range(10))

        top = ttk.Frame(root, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        ttk.Label(top, text="Vault:").pack(side="left")
        ttk.Label(top, textvariable=self.vault_name).pack(side="left", padx=6)
        ttk.Button(top, text="Choose vault…", command=self.choose).pack(side="right")
        bottom = ttk.Label(root, textvariable=self.said, padding=(12, 6, 12, 10), justify="left")
        bottom.pack(side="bottom", fill="x")
        bottom.bind("<Configure>", lambda e: bottom.configure(wraplength=e.width - 24))
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=12)
        self._enter_tab(tabs)
        self._project_tab(tabs)
        self._find_tab(tabs)
        self._forget()
        self._load()

    def _enter_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="Enter and count")
        buttons = ttk.Frame(tab)
        buttons.pack(side="bottom", fill="x", pady=(10, 0))
        self.save_button = ttk.Button(buttons, text="Save in the vault", command=self.save)
        self.save_button.pack(side="right")
        ttk.Button(buttons, text="Undo last save", command=self.undo).pack(side="right", padx=8)
        ttk.Label(buttons, text="Count a place:").pack(side="left")
        self.place_box = ttk.Combobox(buttons, textvariable=self.place, state="readonly", width=24)
        self.place_box.pack(side="left", padx=6)
        ttk.Button(buttons, text="Make the list", command=self.count).pack(side="left")
        halves = ttk.Panedwindow(tab, orient="horizontal")
        halves.pack(fill="both", expand=True)
        left, right = ttk.Frame(halves), ttk.Frame(halves)
        halves.add(left, weight=2)
        halves.add(right, weight=3)
        self.text = tk.Text(left, width=44, height=20, undo=True, wrap="none", font="TkFixedFont", padx=8, pady=8)
        self.text.pack(fill="both", expand=True)
        self.text.bind("<<Modified>>", self._typed)
        self.help = tk.Label(right, text=HELP, justify="left", anchor="nw", font="TkFixedFont", padx=14, pady=8)
        self.preview_frame, self.table = self._table(right, {"line": ("Line", 45), "what": ("What", 90), "part": ("Part", 190), "amount": ("Amount", 80), "place": ("Place", 110), "say": ("Look at", 210)})
        self.table.tag_configure("problem", foreground="#a9341f")
        self.table.tag_configure("hint", foreground="#7a5600")
        self.table.bind("<<TreeviewSelect>>", self._row_chosen)

    def _project_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="Projects")
        line = ttk.Frame(tab)
        line.pack(fill="x", pady=(0, 8))
        ttk.Label(line, text="Project:").pack(side="left")
        self.project_box = ttk.Combobox(line, textvariable=self.project, width=28)
        self.project_box.pack(side="left", padx=6)
        for event in ("<<ComboboxSelected>>", "<Return>"):
            self.project_box.bind(event, lambda _: self.project_chosen())
        ttk.Button(line, text="Open a list from KiCad…", command=self.open_list).pack(side="left", padx=(0, 14))
        ttk.Label(line, text="Boards:").pack(side="left")
        ttk.Spinbox(line, textvariable=self.boards, from_=1, to=999, width=4).pack(side="left", padx=6)
        self.boards.trace_add("write", lambda *_: self.boards_typed())
        buttons = ttk.Frame(tab)
        buttons.pack(side="bottom", fill="x", pady=(10, 0))
        self.save_needs = ttk.Button(buttons, text="Save in the vault", command=self.save_project)
        self.save_needs.pack(side="right")
        ttk.Button(buttons, text="Undo last save", command=self.undo).pack(side="right", padx=8)
        ttk.Button(buttons, text="Copy what to buy", command=self.buy).pack(side="left")
        ttk.Button(buttons, text="It is built", command=self.built).pack(side="left", padx=8)
        by_hand = ttk.Frame(tab)
        by_hand.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Label(by_hand, text="It also needs, for example 2x N20 motor:").pack(side="left")
        entry = ttk.Entry(by_hand, textvariable=self.more, width=30)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda _: self.add_need())
        ttk.Button(by_hand, text="Add", command=self.add_need).pack(side="left")
        choice = ttk.Frame(tab)
        choice.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Label(choice, text="The marked line is this part:").pack(side="left")
        self.meant_box = ttk.Combobox(choice, textvariable=self.meant, state="readonly", width=40)
        self.meant_box.pack(side="left", padx=6)
        ttk.Button(choice, text="Take it", command=self.take).pack(side="left")
        frame, self.needs = self._table(tab, {"part": ("Part", 210), "need": ("Need", 60), "have": ("Have", 60), "missing": ("Missing", 70), "board": ("On the board", 150), "say": ("Look at", 230)})
        self.needs.tag_configure("missing", foreground="#a9341f")
        self.needs.tag_configure("hint", foreground="#7a5600")
        self.needs.bind("<<TreeviewSelect>>", self._line_chosen)
        frame.pack(fill="both", expand=True)

    def _find_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="Find")
        line = ttk.Frame(tab)
        line.pack(fill="x", pady=(0, 8))
        entry = ttk.Entry(line, textvariable=self.words)
        entry.pack(side="left", fill="x", expand=True)
        ttk.Label(line, text="for example:  10k   điện trở   esp32   @Box 1   #Line robot").pack(side="left", padx=10)
        self.words.trace_add("write", lambda *_: self.search())
        buttons = ttk.Frame(tab)
        buttons.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Open the note in Obsidian", command=self.open_note).pack(side="right")
        ttk.Button(buttons, text="Open the datasheet", command=self.open_sheet).pack(side="right", padx=8)
        labels = ttk.Frame(tab)
        labels.pack(side="bottom", fill="x", pady=(10, 0))
        for text, do in (("Labels for these parts", self.print_labels), ("Labels for the places", self.print_places)):
            ttk.Button(labels, text=text, command=do).pack(side="left", padx=(0, 8))
        for text, words, width in (("Size in mm:", self.size, 10), ("Used up on the sheet:", self.skip, 4)):
            ttk.Label(labels, text=text).pack(side="left", padx=(6, 4))
            ttk.Entry(labels, textvariable=words, width=width).pack(side="left")
        frame, self.found = self._table(tab, {"part": ("Part", 260), "have": ("Have", 70), "place": ("Place", 170), "project": ("Project", 190), "counted": ("Counted", 100)})
        frame.pack(fill="both", expand=True)
        self.found.bind("<Double-1>", lambda _: self.open_note())

    def _table(self, parent, columns):
        frame = ttk.Frame(parent)
        table = ttk.Treeview(frame, columns=list(columns), show="headings", selectmode="browse")
        bar = ttk.Scrollbar(frame, command=table.yview)
        table.configure(yscrollcommand=bar.set)
        for name, (title, width) in columns.items():
            table.heading(name, text=title, anchor="w")
            table.column(name, width=int(width * self.scale), minwidth=40, stretch=name in ("part", "place", "say", "project"))
        bar.pack(side="right", fill="y")
        table.pack(fill="both", expand=True)
        return frame, table

    # the vault

    def _load(self):
        try:
            with open(self.settings_file, encoding="utf-8-sig") as f:
                self.settings = json.load(f)
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            self.settings = None
        self.damaged = not isinstance(self.settings, dict)
        if self.damaged:
            self.settings = {}
        if not isinstance(self.settings.get("labels"), dict):
            self.settings["labels"] = {}
        self.size.set(self.settings["labels"].get("size", "50x20"))
        self.skip.set("0")
        if self.settings.get("vault"):
            self._open(self.settings["vault"])
        else:
            self.said.set(("The file settings.json cannot be read, so it is left alone. In paths write / in place of \\. " if self.damaged else "") + "Choose the vault first. It is the folder that you open in Obsidian. For a first try, take a copy.")
        self.preview()

    def choose(self):
        vault = filedialog.askdirectory(title="The folder that you open in Obsidian", mustexist=True, parent=self.root)
        if vault and self._open(vault):
            self.settings["vault"] = self.store.vault
            if not self._remember():
                self.said.set("The vault is open, but the program could not remember it for next time.")

    def _remember(self):
        if self.damaged:
            return False
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=1)
            return True
        except OSError:
            return False

    def _open(self, vault):
        try:
            store, keep = Store(vault, self.settings.get("folder")), Keep(vault, self.settings.get("keep"))
            said = keep.recover()
        except Problem as e:
            self.said.set(str(e))
            return False
        self.store, self.keep = store, keep
        self.project.set("")
        self._forget()
        self.look()
        if said:
            self.said.set(" ".join(said))
        return True

    def look(self):
        """Reads the vault again."""
        self.store = Store(self.store.vault, self.settings.get("folder"))
        self.vault_name.set(self.store.vault)
        self.place_box["values"] = ["(everything)", *sorted(self.store.places.values(), key=str.casefold)]
        self.project_box["values"] = self.store.projects()
        self.show_project(quiet=True)
        counted = sum(p.have is not None for p in self.store.parts)
        self.said.set(" ".join([f"{many(len(self.store.parts), 'part')} in {self.store.folder}, {counted} counted.", *self.store.trouble]))
        self.search()
        self.preview(quiet=True)

    # enter and count

    def _typed(self, _):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            if self.waiting:
                self.root.after_cancel(self.waiting)
            self.waiting = self.root.after(300, self.preview)

    def _plan(self):
        lines = read_list(self.text.get("1.0", "end-1c"))
        return make(self.store, lines, str(datetime.date.today())) if self.store and lines else None

    def preview(self, quiet=False):
        self.waiting = None
        plan = self.plan = self._plan()
        self.table.delete(*self.table.get_children())
        self.save_button.state(["!disabled" if plan and plan.changes else "disabled"])
        if not plan:
            if self.said.get() == self.told:
                self.said.set("")
            self.preview_frame.pack_forget()
            self.help.pack(fill="both", expand=True)
            return
        self.help.pack_forget()
        self.preview_frame.pack(fill="both", expand=True)
        for row in plan.rows:
            say = row.problem or " ".join(row.hints)
            self.table.insert("", "end", values=(row.line.number, row.what, row.line.text if row.problem else row.name, "" if row.problem else amount(row), ", ".join(row.places), say),
                              tags=("problem",) if row.problem else ("hint",) if say else ())
        if not quiet:
            day = plan.problems and self.keep.entered(plan.mark)
            self.said.set(f"This list was already entered on {day}. {plan.problems[0]}" if day else plan.problems[0] if plan.problems else f"{summary(plan)} Nothing is written until you press Save." if plan.changes else "Everything in this list is in the vault already.")
            self.told = self.said.get()

    def _row_chosen(self, _):
        chosen = self.table.selection()
        if chosen and (say := self.table.item(chosen[0], "values")[5]):
            self.said.set(say)

    def save(self):
        before = self.plan
        try:
            self.look()
            plan = self.plan
            if not plan or plan.problems or not plan.changes:
                self.preview()
                return
            if before is None or before.changes != plan.changes:
                self.said.set("The list or the vault has changed since the preview. Please look again, then press Save.")
                return
            day = self.keep.entered(plan.mark)
            if day and not messagebox.askyesno("Parts brain", f"This list has + or - in it and was already entered on {day}. Enter it a second time?", parent=self.root):
                return
            self.keep.save(plan.changes, str(datetime.date.today()), plan.mark)
        except Problem as e:
            self.said.set(str(e))
            return
        self.last_text = self.text.get("1.0", "end-1c")
        self.text.delete("1.0", "end")
        self.look()
        self.said.set(f"Saved in {self.store.folder}: {summary(plan)}")

    def undo(self):
        if not self.store:
            return
        try:
            said = self.keep.undo()
            self.look()
        except Problem as e:
            self.said.set(str(e))
            return
        if self.last_text and not self.text.get("1.0", "end").strip():
            self.text.insert("1.0", self.last_text)
            self.last_text = ""
        self.said.set(" ".join(["The last save was taken back.", *said]))

    def count(self):
        if not self.store or not self.store.parts:
            self.said.set("There are no parts to count yet. Type the first ones on the left.")
            return
        if self.text.get("1.0", "end").strip() and not messagebox.askyesno("Parts brain", "Put the counting list in place of what is typed?", parent=self.root):
            return
        place = self.place.get()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", sheet(self.store, None if place in ("", "(everything)") else place) or "")

    # projects

    def _forget(self):
        """What was opened or chosen for a project, but not saved."""
        self.kicad, self.added, self.taken, self.about = None, [], {}, []
        self.boards_wanted = None
        self._set_boards("1")

    def _set_boards(self, text):
        self.setting = True
        self.boards.set(text)
        self.setting = False

    def project_chosen(self):
        self._forget()
        self.show_project()

    def boards_typed(self):
        if self.setting:
            return
        text = self.boards.get()
        self.boards_wanted = int(text) if text.isdecimal() and 0 < int(text) < 10_000 else 0
        self.show_project()

    def _project_plan(self):
        if self.boards_wanted == 0:
            raise Problem("Write at “Boards” how many you build, for example 1.")
        return make_list(self.store, self.project.get(), str(datetime.date.today()), self.kicad, self.added or None, self.boards_wanted, self.taken)

    def show_project(self, quiet=False):
        self.needs.delete(*self.needs.get_children())
        self.save_needs.state(["disabled"])
        self.needs_plan, self.lines = None, {}
        self.meant.set("")
        self.meant_box["values"] = []
        if not self.store or not self.project.get().strip():
            return
        try:
            plan = self._project_plan()
        except Problem as e:
            if not quiet:
                self.said.set(f"{e} Open one from KiCad, or add the parts by hand." if "no parts list" in str(e) else str(e))
            return
        self.needs_plan = plan
        if not self.boards_wanted:
            self._set_boards(str(plan.boards))
        for line in plan.lines:
            row = self.needs.insert("", "end", values=(line.name, line.need, "?" if line.have is None else line.have, line.missing or ("?" if line.have is None else 0), line.row.refs, line.say),
                                    tags=("missing",) if line.missing else ("hint",) if line.say else ())
            self.lines[row] = line
        self.save_needs.state(["!disabled" if plan.changes else "disabled"])
        if not quiet:
            self.said.set(" ".join([standing(plan), *self.about, *(["Nothing is written until you press Save."] if plan.changes else [])]))

    def open_list(self):
        if not self.project.get().strip():
            self.said.set("Choose the project first.")
            return
        path = filedialog.askopenfilename(title="A parts list from KiCad", filetypes=[("Parts lists", "*.csv *.tsv *.txt"), ("All files", "*.*")], parent=self.root)
        if not path:
            return
        try:
            needs, about = read_needs(text_of(path))
        except Problem as e:
            self.said.set(str(e))
            return
        self.kicad, self.about = needs.get("kicad", self.kicad), about
        self.added += needs.get("add", [])
        self.show_project()

    def add_need(self):
        if not self.project.get().strip():
            self.said.set("Choose the project first.")
            return
        try:
            self.added += typed(read_list(self.more.get()))
        except Problem as e:
            self.said.set(re.sub(r"^Line 1: ", "", str(e)))
            return
        self.more.set("")
        self.show_project()

    def _line_chosen(self, _):
        chosen = self.needs.selection()
        line = chosen and self.lines.get(chosen[0])
        if not line:
            return
        others = sorted({p.name for p in self.store.parts} - {p.name for p in line.maybe}, key=str.casefold)
        self.new_part = f"none of these: {line.name} is a part I do not have yet"
        self.meant_box["values"] = [*(p.name for p in line.maybe), *others, *([] if line.part else [self.new_part])]
        self.meant.set(line.part.name if line.part else line.maybe[0].name if line.maybe else "")
        if line.say:
            self.said.set(f"{line.name}: {line.say}")

    def take(self):
        chosen = self.needs.selection()
        if not chosen or not self.meant.get():
            self.said.set("Choose a line in the table first, and then the part that it means.")
            return
        line = self.lines[chosen[0]]
        self.taken[line.row.label or line.row.name] = NEW if self.meant.get() == self.new_part else self.meant.get()
        self.show_project()

    def save_project(self):
        before = self.needs_plan
        try:
            self.look()
            plan = self.needs_plan
            if not plan or not plan.changes:
                self.show_project()
                return
            if before is None or before.changes != plan.changes:
                self.said.set("The vault has changed since the preview. Please look again, then press Save.")
                return
            self.keep.save(plan.changes, str(datetime.date.today()))
        except Problem as e:
            self.said.set(str(e))
            return
        self._saved(f"Saved in {self.store.folder}: {changed(plan)} {standing(plan)}")

    def _saved(self, said):
        self.last_text = ""
        self._forget()
        self.look()
        self.said.set(said)

    def buy(self):
        text = to_buy(self.needs_plan) if self.needs_plan else ""
        if not text:
            self.said.set("There is nothing to buy for this project." if self.needs_plan else "Choose a project with a parts list first.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.said.set(f"{many(len(text.splitlines()), 'line')} copied. Paste them where you keep your shopping list. When the parts are there, paste the same lines under “Enter and count”.")

    def built(self):
        if not self.needs_plan or self.needs_plan.changes:
            self.said.set("Save this list first." if self.needs_plan else "Choose a project with a parts list first.")
            return
        try:
            self.look()
            plan = build(self.store, self.project.get(), str(datetime.date.today()))
            if not messagebox.askyesno("Parts brain", f"Take the parts for {many(plan.boards, 'board')} of {plan.project} out of the counts?", parent=self.root):
                return
            self.keep.save(plan.changes, str(datetime.date.today()))
        except Problem as e:
            self.said.set(str(e))
            return
        self._saved(" ".join([f"{plan.project} is built, and its parts are taken out of the counts.", *plan.hints]))

    # find

    def search(self):
        self.found.delete(*self.found.get_children())
        self.hits = {}
        for part in find(self.store, self.words.get()) if self.store else []:
            projects = ", ".join(re.sub(r"[\[\]]|^\[\[.*\|", "", p) for p in part.projects)
            row = self.found.insert("", "end", values=(part.name, "?" if part.have is None else part.have, ", ".join(part.places), projects, part.counted))
            self.hits[row] = part

    def print_labels(self):
        self._labels(for_parts(self.hits.values()))

    def print_places(self):
        self._labels(for_places(self.store) if self.store else [])

    def _labels(self, labels):
        size, more = self.size.get(), self.settings["labels"]
        try:
            page = html(labels, Sheet(size, more.get("edge", "10x10"), more.get("gap", "0x0")), int(self.skip.get()) if self.skip.get().isdecimal() else 0)
            path = write(os.path.join(os.path.dirname(self.settings_file), "labels.html"), page, self.store.vault)
        except Problem as e:
            self.said.set(str(e))
            return
        more["size"] = size
        self._remember()
        self.said.set(f"{many(len(labels), 'label')} opened in the browser. Print them there.")
        self._go(path)

    def fault(self, kind, error, trace):
        """Called for whatever nobody thought of. Without this the window would just do nothing."""
        traceback.print_exception(kind, error, trace)
        self.said.set(f"This did not work, because of a fault in the program ({kind.__name__}: {error}). The details are in the Shell of Thonny.")

    def _chosen(self):
        chosen = self.found.selection()
        if not chosen:
            self.said.set("Choose a part in the table first.")
        return self.hits[chosen[0]] if chosen else None

    def open_note(self):
        if part := self._chosen():
            self._go(f"obsidian://open?path={quote(os.path.join(self.store.vault, *part.path.split('/')), safe='')}")

    def open_sheet(self):
        if part := self._chosen():
            if re.match(r"https?://", part.datasheet):
                self._go(part.datasheet)
            elif part.datasheet:
                file = re.sub(r"[\[\]]|[|#].*", "", part.datasheet)
                self._go(f"obsidian://open?vault={quote(os.path.basename(self.store.vault), safe='')}&file={quote(file, safe='')}")
            else:
                self.said.set(f"{part.name} has no datasheet yet. Type its name with a link behind it in the other tab.")

    def _go(self, link):
        try:
            open_link(link)
        except OSError as e:
            self.said.set(f"It could not be opened: {e.strerror}.")

    def close(self):
        open_project = (self.kicad or self.added or self.taken) and self.needs_plan and self.needs_plan.changes
        if (self.text.get("1.0", "end").strip() or open_project) and not messagebox.askyesno("Parts brain", "The list is not saved. Close anyway?", parent=self.root):
            return
        self.alive = False
        self.root.destroy()
