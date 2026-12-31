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
| `parts/work.py` | one part while a change is worked out, and its note |
| `parts/bom.py` | reads a parts list from KiCad |
| `parts/match.py` | finds the part that a line of such a list means |
| `parts/project.py` | the note of a parts list, and what is missing |
| `parts/labels.py` | the page with labels |
| `parts/files.py` | writes all or nothing, and undo |
| `parts/search.py`, `parts/sheet.py` | search, and the list to count with |
| `parts/table.py` | the two tables for Obsidian |
| `parts/commands.py`, `parts/window.py` | the two ways to use it |
| `lab/drive.py` | stands in for a person in the vault test lab |
| `lab/pictures.py` | makes the pictures of the guide |

## Rules it keeps

- A line with two meanings is a question, not a guess. One such line stops the whole list.
- Empty is not zero. A part that was never counted cannot go up or down.
- The amount is one number for all places. Amounts for each place would need a form that Obsidian tables cannot show.
- A new note never takes the name of another note in the vault, because links would then lead to the wrong one. It gets " (part)" at the end.
- Every write goes to a second file first and is put in place whole. A save by Obsidian in the same moment wins, and the list stops.
- On Windows a file is often held for a moment by Obsidian, OneDrive or a virus scanner. Every step tries again for half a second before it gives up.
- What undo could not put back stays in its record, so that the next undo does the rest.
- What undo needs is written before the first note is touched. After a sudden stop the next start takes the half-done list back.
- A line from KiCad gets a part only if the names are the same, if one part says the same and more, or if a person chose it before. Everything else is a suggestion.
- Not counted is not missing. Such a line stands under `to_check`.
- What a project needs stands in one table in one note, for one board. Obsidian and the person may change it, and the program reads it back.
- `missing` and `to_check` are written into the note, because a Bases table can only show properties. Every save brings them up to date in the same step, so one undo takes back both.
- All open parts lists are looked up once for each preview, and names are read once. With 500 parts and 20 projects a preview takes less than a second.
- The project note itself is never touched.
- The label page is plain HTML with sizes in mm. The browser prints it, so no printer driver and no PDF library is needed.

## What KiCad writes

Read on 31 December 2026: the page on the Bill of Materials in the KiCad documentation, and the presets in its source. The schematic editor writes CSV with commas, semicolons or
tabs, with columns that the person chooses (Reference, Value, Datasheet, Footprint, Qty, DNP by default), and can shorten `R1,R2,R3` to `R1-R3`. The older scripts put lines about the
file on top and name the columns Ref, Qnty, Value. The board editor writes Id, Designator, Footprint, Quantity, Designation with semicolons. All of these are in the tests, written by
hand after the documentation. No file from a real KiCad was at hand.
