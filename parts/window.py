"""The window: enter and count, find, undo."""
import contextlib
import datetime
import json
import os
import re
import tkinter as tk
import webbrowser
from tkinter import filedialog, font, messagebox, ttk
from urllib.parse import quote

from . import VERSION, Problem
from .commands import amount, many, summary
from .entry import read_list
from .files import Keep
from .plan import make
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
        self.root = root = tk.Tk()
        root.title(f"Parts brain {VERSION}")
        self.scale = max(1, root.winfo_fpixels("1i") / 96)  # tables do not grow by themselves on a sharp screen
        ttk.Style(root).configure("Treeview", rowheight=int(font.nametofont("TkDefaultFont", root).metrics("linespace") * 1.4))
        root.minsize(int(900 * self.scale), int(560 * self.scale))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.vault_name, self.said, self.place, self.words = (tk.StringVar(root) for _ in range(4))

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
        self._find_tab(tabs)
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
        with contextlib.suppress(OSError, ValueError):
            with open(self.settings_file, encoding="utf-8") as f:
                found = json.load(f)
            self.settings = found if isinstance(found, dict) else {}
        if self.settings.get("vault"):
            self._open(self.settings["vault"])
        else:
            self.said.set("Choose the vault first. It is the folder that you open in Obsidian. For a first try, take a copy.")
        self.preview()

    def choose(self):
        vault = filedialog.askdirectory(title="The folder that you open in Obsidian", mustexist=True, parent=self.root)
        if vault and self._open(vault):
            self.settings["vault"] = self.store.vault
            try:
                with open(self.settings_file, "w", encoding="utf-8") as f:
                    json.dump(self.settings, f, ensure_ascii=False, indent=1)
            except OSError:
                self.said.set("The vault is open, but the program could not remember it for next time.")

    def _open(self, vault):
        try:
            store, keep = Store(vault, self.settings.get("folder")), Keep(vault, self.settings.get("keep"))
            said = keep.recover()
        except Problem as e:
            self.said.set(str(e))
            return False
        self.store, self.keep = store, keep
        self.look()
        if said:
            self.said.set(" ".join(said))
        return True

    def look(self):
        """Reads the vault again."""
        self.store = Store(self.store.vault, self.settings.get("folder"))
        self.vault_name.set(self.store.vault)
        self.place_box["values"] = ["(everything)", *sorted(self.store.places.values(), key=str.casefold)]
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

    # find

    def search(self):
        self.found.delete(*self.found.get_children())
        self.hits = {}
        for part in find(self.store, self.words.get()) if self.store else []:
            projects = ", ".join(re.sub(r"[\[\]]|^\[\[.*\|", "", p) for p in part.projects)
            row = self.found.insert("", "end", values=(part.name, "?" if part.have is None else part.have, ", ".join(part.places), projects, part.counted))
            self.hits[row] = part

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
        if self.text.get("1.0", "end").strip() and not messagebox.askyesno("Parts brain", "The list is not saved. Close anyway?", parent=self.root):
            return
        self.alive = False
        self.root.destroy()
