# Design

## Why not Part-DB

Part-DB is free, good, and does more: stock, categories, labels with barcodes, KiCad 8 libraries, KiCad parts lists, projects, prices.
Its documentation (read on 31 December 2026) gives these ways to install it: Docker, Debian, Helm, Proxmox. None is for Windows alone, and
nothing in it speaks of Obsidian or Markdown. The Obsidian plugin "Inventory UI" counts things in notes, but knows no projects and no parts list.

So this program does only what is missing between them: parts as plain notes in the vault, linked to project notes, entered quickly and offline.
Anyone who runs a server at home is better off with Part-DB.

## The files

| File | Job |
|---|---|
| `parts/names.py` | one name for one part, in English and Vietnamese |
| `parts/entry.py` | reads the typed list |
| `parts/note.py` | changes properties, every other byte stays |
| `parts/store.py` | reads the vault, changes nothing |
| `parts/plan.py` | works out every change before anything is written |
| `parts/files.py` | writes all or nothing, and undo |
| `parts/search.py`, `parts/sheet.py` | search, and the list to count with |
| `parts/table.py` | the table for Obsidian |
| `parts/commands.py`, `parts/window.py` | the two ways to use it |
| `lab/drive.py` | stands in for a person in the vault test lab |

## Rules it keeps

- A line with two meanings is a question, not a guess. One such line stops the whole list.
- Empty is not zero. A part that was never counted cannot go up or down.
- The amount is one number for all places. Amounts for each place would need a form that Obsidian tables cannot show.
- A new note never takes the name of another note in the vault, because links would then lead to the wrong one. It gets " (part)" at the end.
- Every write goes to a second file first and is put in place whole. A save by Obsidian in the same moment wins, and the list stops.
- What undo needs is written before the first note is touched. After a sudden stop the next start takes the half-done list back.
