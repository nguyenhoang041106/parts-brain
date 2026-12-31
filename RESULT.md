# Result: parts brain 1.0.1

31 December 2026. All three parts are done. Try it on the made-up vault first, then on a copy, and only then on the real vault, after a backup.

## What works

- One plain note for each part in `wiki/parts`, with amount, places, projects, datasheet and the day it was counted. A table for Obsidian comes with the first part.
- Quick entry: one line for each part, with a preview of every change. Counted, bought (`+`), used (`-`), or not counted yet (`?`).
- `10k resistor`, `điện trở 10k` and `Resistor 10K` are one part. So are `tụ 104` and `0.1uF capacitor`. Close names are pointed out.
- **Parts lists from KiCad.** One note for each project says what it needs, what is missing and what is not certain, for as many boards as you like. Parts that are not on the board can be added by hand.
- **A warning when something runs out.** Every saved list checks all projects that are not built yet and says what changed.
- **A list of what to buy**, which can be entered as it is when the parts arrive. "It is built" takes the parts out of the counts.
- **Labels to print** for parts and for places, in any size, on plain paper or on sheets of stickers.
- Search by value, kind, name, place, project and the words in a note.
- Stock count: a ready list for one place, to be filled with numbers.
- A whole list is written or nothing is. Undo takes back one list after the other and keeps what was written by hand since then.
- A window after F5 in Thonny, and commands.
- A guide with pictures, `docs/GUIDE.md`.

## What Part-DB already does

Part-DB is free and does more: stock, labels with barcodes, KiCad libraries and parts lists, projects, prices. Its documentation gives no
way to install it on Windows alone (it needs Docker or a Linux server), and it has no link to Obsidian. This program fills only that gap. See `docs/design.md`.

## Tests

| Test | Result |
|---|---|
| Own tests on Windows | 230 of 230 pass on a Windows test machine of GitHub with Python 3.10, the version Thonny brings, window included. A note held open by another program was really met there |
| Own tests on Linux | 229 of 229 pass on Python 3.12. On 3.10, 3.11 and 3.13 the 210 without the window pass |
| Vault test lab 1.0.0, two made-up vaults, all 11 situations each | All fine, nothing to look at, no damage |
| What was saved in those trials | A long list, a parts list from KiCad for two boards, and a purchase: 97 files |
| Large vault of 5,479 files | 3.0 seconds for all three |
| Random lists, saved and taken back | 13,304 lists: 3,662 saved, and every byte and file date the same after undo. The others changed nothing or were refused in words. No crash |
| Random parts lists, choices, purchases and finished projects | 6,902 saves, all taken back to the same bytes. After each one the notes said what was really missing |
| Somebody saves a note again and again while lists are saved and taken back | 580 saves, none lost |
| Program ended before every single step of saving and of undo | The next start puts it right each time |
| 499 parts and 20 projects with 32 lines each | A preview takes about half a second |
| The window | Tried by a program on Linux and looked at in pictures |
| Labels | Turned into a PDF by another program and looked at, 50 x 20 mm and a sheet with 65 stickers |

The reports are in `test-report`.

## Not tested

- **Thonny and a real laptop.** The Windows tests ran on a test machine, not in Thonny and not on the laptop it is meant for.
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

## What the last review found and fixed

- With many projects a preview looked up every list again for every other list and took minutes. Now it takes about half a second.
- If Windows held a file at the wrong moment during a save, text of one note could have come into another one on the way back. Every step now tries
  again for half a second, and a file that was left behind can no longer be taken for another note.
- A note that undo could not put back was forgotten. Now the next undo does it.
- A damaged `settings.json` was overwritten. Now it is left alone, and the window says so. A file saved by an old Notepad is read.
- A fault in the program did nothing visible in the window. Now it is told.
- The window closed without a question when a project was not saved yet.
- A number such as `²` stopped the program, and an odd number at "Need" was shown as empty.
- The column "Look at" was often outside the window.

No second person has reviewed the code.

## New in version 1.0.1

The program is the same as 1.0.0. Four of its own tests assumed Linux and failed on Windows, for example because Windows does not delete a
read-only file. They are corrected, and one test with a note that is really held open is new.

## Next

- Nothing more is planned. First the five minutes in `README.md` on Windows, then a copy of the vault.
