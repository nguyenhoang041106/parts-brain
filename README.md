# Parts brain

Version 1.0.1, 1 January 2027. **Try it on the made-up vault first, then on a copy of yours. Make a backup before you use it on
the real vault.** It was tested on Linux and on a Windows test machine of GitHub,
with made-up vaults. Nobody has used it on a laptop yet.

It keeps your electronic parts as notes in Obsidian: how many there are, where they lie, the datasheet, and the
projects that use them. You type a short list, one part on each line. The program shows what it understood, and
writes the notes when you press Save. Give it a parts list from KiCad, and it says what is missing for that project.
It also makes labels to print.

It installs nothing and needs no internet. It needs Python 3.10 or newer, which Thonny brings along.

The [guide with pictures](docs/GUIDE.md) goes once through everything.

![What a project is missing](docs/pictures/3-what-is-missing.png)

## Try it on Windows, in five minutes

1. Unpack the ZIP into a normal folder, for example `Documents\parts-brain`.
2. Open `parts_brain.py` in Thonny and press F5. A window opens.
3. **Choose vault…** and take the folder `examples\Made-up vault`.
4. Open `examples\first count.txt` in Notepad, copy everything and paste it on the left. The table on the right shows
   what will happen. Nothing is written yet.
5. Press **Save in the vault**. Open the folder `Made-up vault` in Obsidian: the parts are in `wiki/parts`, and
   `Parts.base` shows them as a table.
6. In the tab **Projects** choose `Line robot`, press **Open a list from KiCad…** and take
   `examples\line robot from KiCad.csv`. Red lines are missing. Press **Save in the vault**.
7. In the tab **Find** press **Labels for these parts**. A page opens in the browser.
8. Press **Undo last save** twice. The vault is as it was before.

## How to write the list

| You write | It means |
|---|---|
| `25 10k resistor @Box 1` | 25 counted, they are in Box 1 |
| `+10 10k resistor` | 10 bought |
| `-3 10k resistor` | 3 used |
| `? LDR` | you have it, but did not count it yet |
| `LDR @Box 2` | no change of the amount, it is in Box 2 now |
| `20x 1k, 4.7k, 22k resistor` | three parts, 20 of each |
| `1x 12V relay` | with an `x` if the name starts with a number |
| `1x ESP32 DevKit #Line robot` | the project that uses it. Its note has to exist |
| `2 LM7805 https://…/lm7805.pdf` | the datasheet, a link or a file in the vault such as `[[lm7805.pdf]]` |
| `3 DHT22 // one is slow` | a remark, written at the end of the note |
| `@Box 1` alone on a line | goes for all lines below it. `@` alone ends that |

- `10k resistor`, `Resistor 10K` and `điện trở 10k` are the same part. So are `tụ 104` and `0.1uF capacitor`.
- `10k resistor` and `10k resistor 1/4W` are two parts. The program says so when names are close.
- A part that is twice in one list is added together, for two piles in two boxes.
- If a line has two meanings, the program asks for a clearer one and writes nothing until it is.

**Places are free text.** `Box 1`, `Hộp đỏ, ngăn 2` or `Desk`: you decide. A new spelling of a place is pointed out, so that
`box 1` and `Box 1` stay one place.

## The first count, quickly

Go box by box. Type `@Box 1`, then one line for each thing in it, and save. Write `?` for bags that you do not want to count now:
they are in the vault, and the view "Not counted yet" keeps them in sight.

Later, choose a place beside **Count a place** and press **Make the list**. You get every part that should be there with a `?` in
front. Put the numbers in. Lines that keep their `?` stay as they are.

## Find

The tab **Find** looks for values, kinds, names, places and projects while you type: `10k`, `điện trở`, `esp32`, `@Box 1`, `#Line robot`,
`resistor @Box 1`. `10k` does not find 110k. A double click opens the note in Obsidian.

## What a project needs

**From KiCad.** In the schematic editor choose Tools, Generate Bill of Materials, and export a CSV file. The columns Reference and
Value are enough; with Footprint and DNP the program knows more. Lists from the board editor and from older versions of KiCad work too. Parts
marked "do not place", holes and test points are left out, and the program says so.

In the tab **Projects** choose the project, open that file, and write how many boards you build. Then:

| Colour | It means |
|---|---|
| black | you have enough |
| red | something is missing, the column Missing says how many |
| brown | the program is not certain. It asks "is it LM358N?", or the part is not counted yet |

- **For a brown line:** mark it, choose the right part below the table and press **Take it**. Choose the last line of that list if you do not have the part
  at all. The program remembers it, also for the next board.
- **Things that are not on the board**, such as motors or screws: type `2x N20 motor` below and press Add. `0x N20 motor` takes it off the list again.
- **Copy what to buy** gives lines such as `+3x Resistor 10k #Line robot`. Keep them where you shop. When the parts are there, paste the same lines
  under **Enter and count**.
- **It is built** takes the parts out of the counts, once nothing is missing. After that the list is not checked any more.
- A new list from KiCad takes the place of the old one. What you added by hand stays.

Whenever you save a count, a purchase or a use, every project that is not built yet is checked again, and the program says what changed:
"Line robot is missing 1x LM358." If two projects want the same part and there is not enough for both, both say so.

## Labels

In the tab **Find** search for what you want, then press **Labels for these parts**, or **Labels for the places** for your boxes. The page opens in the
browser: press Ctrl+P, choose A4, scale 100 % and no margins, and switch headers and footers off.

Without anything else you get labels of 50 x 20 mm with thin lines to cut along, on plain paper. For a sheet of stickers, measure it with a
ruler and write into `settings.json` beside the program how far the first sticker is from the left and the top edge, and the gaps between two stickers:

```
{"vault": "…", "labels": {"size": "38.1x21.2", "edge": "4.7x10.7", "gap": "2.5x0"}}
```

If some stickers of the first sheet are gone, write how many beside **Used up on the sheet**. Print on plain paper first and hold it against the stickers.

## The notes

One plain note for each part, which you can read and change without this program:

```
---
tags:
  - part
part: ESP32 DevKit
kind: board
have: 2
places:
  - Hộp 2
projects:
  - "[[Line robot]]"
datasheet:
counted: 2026-12-31
updated: 2026-12-31
---
# ESP32 DevKit
```

`have` is the amount in all places together. Empty means not counted. Add your own properties and text as you like. The program only
changes the properties above and adds remarks at the end. A part that you chose for a line from KiCad also gets the property `kicad`.

Each project with a list gets one more note there, for example `Parts for Line robot.md`:

```
---
tags:
  - parts-list
project: "[[Line robot]]"
boards: 1
built: false
missing:
  - "1x LM7805"
to_check:
  - "LED: is it LED red 5mm?"
updated: 2026-12-31
---
# Parts for Line robot

| Part | Need | On the board | KiCad |
|---|---|---|---|
| [[ESP32 DevKit]] | 1 | U1 | ESP32 DevKit |
| LM7805 | 1 | U2 | LM7805, TO-220-3_Vertical |
```

You can change the numbers at `Need`, add lines and add columns yourself. `Need` is for one board. `Missing parts.base` shows all projects in one table.

It never touches a note outside its folder. So your project notes, `index.md` and `log.md` stay as they are.

## Undo

**Undo last save** takes back the last list, then the one before it, and so on. What you wrote in those notes yourself stays, and the
program says what it could not take back.

The copies for undo are in a folder next to the vault, named like the vault with ` - parts undo` at the end. They hold text
from your notes, so treat the folder like the vault. If you delete it, the notes stay, but older lists can no longer be taken back.

If a note could not be put back because another program held it, press **Undo last save** again: only that note is left to do.

Undo is not a backup. Keep a copy of the vault as well.

## Remove it

Delete the folder of the program and the ` - parts undo` folder. Nothing else was put on the computer. The notes in `wiki/parts`
are yours: keep them, or delete that folder too.

## With commands

```
python parts_brain.py check VAULT LIST.txt      shows what would change, writes nothing
python parts_brain.py save  VAULT LIST.txt      writes it
python parts_brain.py find  VAULT 10k resistor
python parts_brain.py sheet VAULT Box 1         prints a list to count with
python parts_brain.py undo  VAULT

python parts_brain.py need   VAULT                       how every project stands
python parts_brain.py need   VAULT "Line robot"          one project
python parts_brain.py need   VAULT "Line robot" BOM.csv --boards 2        shows what would change, writes nothing
python parts_brain.py need   VAULT "Line robot" BOM.csv --boards 2 --save writes it
python parts_brain.py need   VAULT "Line robot" --take "LM358=LM358N" --save
python parts_brain.py buy    VAULT "Line robot"          what is missing, ready to enter later
python parts_brain.py built  VAULT "Line robot"          takes the parts out of the counts
python parts_brain.py labels VAULT @Box 1 --to labels.html
python parts_brain.py labels VAULT --places --to labels.html --size 38.1x21.2 --edge 4.7x10.7 --gap 2.5x0 --skip 3
```

A list with `+` or `-` is not entered twice by accident. `--again` does it on purpose. `--folder` chooses another folder for
the parts and `--keep` another one for undo. To set them for the window, write them in `settings.json` beside the
program: `{"vault": "…", "folder": "wiki/parts", "keep": "…"}`.

`lab/pictures.py` makes the pictures of the guide, on Linux. `python3 -m unittest discover -s tests -t .` runs the tests.

The commands end with 0 if all is well, 1 if nothing was done or found, 2 if the command itself was wrong.

MIT license, Nguyễn Hoàng.
