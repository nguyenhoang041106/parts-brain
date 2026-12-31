# Result: parts brain 0.1.0

31 December 2026. Part 1 of 3. For the made-up vault or a copy, not for the real vault yet.

## What works

- One plain note for each part in `wiki/parts`, with amount, places, projects, datasheet and the day it was counted. A table for Obsidian comes with the first part.
- Quick entry: one line for each part, with a preview of every change. Counted, bought (`+`), used (`-`), or not counted yet (`?`).
- `10k resistor`, `điện trở 10k` and `Resistor 10K` are one part. So are `tụ 104` and `0.1uF capacitor`. Close names are pointed out.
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
| Own tests | 153 of 153 pass on Python 3.12. On 3.10, 3.11 and 3.13 the 142 without the window pass |
| Vault test lab 1.0.0, two made-up vaults, all 11 situations each | All fine, nothing to look at, no damage |
| The list in those trials | 93 notes at once: 60 changed and 33 new ones |
| Large vault of 5,479 files | 2.4 seconds for that list |
| Random lists, saved and taken back | 18,048 lists: 4,991 saved, and every byte and file date the same after undo. The others changed nothing or were refused in words. No crash |
| Somebody saves a note again and again while lists are saved and taken back | 575 saves, none lost |
| Program ended before every single step of saving and of undo | The next start puts it right each time |
| The window | Tried by a program on Linux and looked at in pictures |

The reports are in `test-report`.

## Not tested

- **Windows and Thonny.** Written for them, but run on Linux only. A note held by another program was imitated.
- **Obsidian.** The table `Parts.base` follows the documentation, but was not opened. The views "By project" and "Not counted yet" depend on how Obsidian treats empty properties. The buttons that open a note or a datasheet were tried only up to the link.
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

## Open, for Hoàng to decide

- **How the places are named.** They are free text. A short pattern such as `Box 1`, `Box 2` is quickest to type.
- Whether new parts should also get a line in `index.md` and `log.md`. Now they do not.
- Whether `wiki/parts` is the right folder in the real vault.

## Next

- Part 2: read a KiCad parts list, say what is missing for a project, printable labels.
- Part 3: guide with pictures, review, version 1.0.0.
