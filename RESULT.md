# Result: parts brain 0.2.0

31 December 2026. Part 2 of 3. For the made-up vault or a copy, not for the real vault yet.

## What works

- One plain note for each part in `wiki/parts`, with amount, places, projects, datasheet and the day it was counted. A table for Obsidian comes with the first part.
- Quick entry: one line for each part, with a preview of every change. Counted, bought (`+`), used (`-`), or not counted yet (`?`).
- `10k resistor`, `điện trở 10k` and `Resistor 10K` are one part. So are `tụ 104` and `0.1uF capacitor`. Close names are pointed out.
- **New: parts lists from KiCad.** One note for each project says what it needs, what is missing and what is not certain, for as many boards as you like. Parts that are not on the board can be added by hand.
- **New: a warning when something runs out.** Every saved list checks all projects that are not built yet and says what changed.
- **New: a list of what to buy**, which can be entered as it is when the parts arrive. "It is built" takes the parts out of the counts.
- **New: labels to print** for parts and for places, in any size, on plain paper or on sheets of stickers.
- Search by value, kind, name, place, project and the words in a note.
- Stock count: a ready list for one place, to be filled with numbers.
- A whole list is written or nothing is. Undo takes back one list after the other and keeps what was written by hand since then.
- A window after F5 in Thonny, and commands.

## What Part-DB already does

Part-DB is free and does more: stock, labels with barcodes, KiCad libraries and parts lists, projects, prices. Its documentation gives no
way to install it on Windows alone (it needs Docker or a Linux server), and it has no link to Obsidian. This program fills only that gap. See `docs/design.md`.

## Tests

| Test | Result |
|---|---|
| Own tests | 221 of 221 pass on Python 3.12. On 3.10, 3.11 and 3.13 the 205 without the window pass |
| Vault test lab 1.0.0, two made-up vaults, all 11 situations each | All fine, nothing to look at, no damage |
| What was saved in those trials | A long list, a parts list from KiCad for two boards, and a purchase: 97 files |
| Large vault of 5,479 files | 3.2 seconds for all three |
| Random lists, saved and taken back | 7,528 lists: 2,071 saved, and every byte and file date the same after undo. The others changed nothing or were refused in words. No crash |
| Random parts lists, choices, purchases and finished projects | 3,651 saves, all taken back to the same bytes. After each one the notes said what was really missing |
| Somebody saves a note again and again while lists are saved and taken back | 554 saves, none lost |
| Program ended before every single step of saving and of undo | The next start puts it right each time |
| The window | Tried by a program on Linux and looked at in pictures |
| Labels | Turned into a PDF by another program and looked at, 50 x 20 mm and a sheet with 65 stickers |

The reports are in `test-report`.

## Not tested

- **Windows and Thonny.** Written for them, but run on Linux only. A note held by another program was imitated.
- **Obsidian.** The tables `Parts.base` and `Missing parts.base` follow the documentation, but were not opened. The views "By project" and "Not counted yet" depend on how Obsidian treats empty properties. The buttons that open a note or a datasheet were tried only up to the link.
- **A file from a real KiCad.** The lists in the tests were written by hand after the documentation of KiCad.
- **Labels in a real browser and on a real printer.** Print one sheet of plain paper first.
- **The real vault or a copy of it.**
- OneDrive folders, paths longer than 260 signs, a real power cut.

## Choices made

- The amount is one number for all places together.
- Empty means not counted. `+` and `-` need a count first, unless the part is new.
- A place that is counted anew takes the place of the old one, and the preview says so.
- A project needs its note. A wrong name stops the list and shows the closest ones.
- A line with two meanings stops the whole list until it is clearer.
- The same list with `+` or `-` is not entered twice without a question.
- Only notes in the parts folder are written.
- A line from KiCad gets a part only when that is certain. Otherwise the program asks, and remembers the answer.
- Not counted is not the same as missing. Such parts are listed to be checked.
- A project is marked as built only when nothing is missing.
- Labels have no barcode, because no other program here would read it.

## Open, for Hoàng to decide

- **How the places are named.** They are free text. A short pattern such as `Box 1`, `Box 2` is quickest to type.
- Whether new parts should also get a line in `index.md` and `log.md`. Now they do not.
- Whether `wiki/parts` is the right folder in the real vault.

## Next

- Part 3: guide with pictures, review, version 1.0.0.
