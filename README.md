# Parts brain

Version 0.1.0, 31 December 2026. This is the first of three parts. **Use it on the made-up vault or on a copy, not on
the real vault yet.**

It keeps your electronic parts as notes in Obsidian: how many there are, where they lie, the datasheet, and the
projects that use them. You type a short list, one part on each line. The program shows what it understood, and
writes the notes when you press Save.

It installs nothing and needs no internet. It needs Python 3.10 or newer, which Thonny brings along.

## Try it on Windows, in five minutes

1. Unpack the ZIP into a normal folder, for example `Documents\parts-brain`.
2. Open `parts_brain.py` in Thonny and press F5. A window opens.
3. **Choose vault…** and take the folder `examples\Made-up vault`.
4. Open `examples\first count.txt` in Notepad, copy everything and paste it on the left. The table on the right shows
   what will happen. Nothing is written yet.
5. Press **Save in the vault**. Open the folder `Made-up vault` in Obsidian: the parts are in `wiki/parts`, and
   `Parts.base` shows them as a table.
6. Press **Undo last save**. The vault is as it was before.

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
changes the properties above and adds remarks at the end.

It never touches a note outside its folder. So your project notes, `index.md` and `log.md` stay as they are.

## Undo

**Undo last save** takes back the last list, then the one before it, and so on. What you wrote in those notes yourself stays, and the
program says what it could not take back.

The copies for undo are in a folder next to the vault, named like the vault with ` - parts undo` at the end. They hold text
from your notes, so treat the folder like the vault. If you delete it, the notes stay, but older lists can no longer be taken back.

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
```

A list with `+` or `-` is not entered twice by accident. `--again` does it on purpose. `--folder` chooses another folder for
the parts and `--keep` another one for undo. To set them for the window, write them in `settings.json` beside the
program: `{"vault": "…", "folder": "wiki/parts", "keep": "…"}`.

The commands end with 0 if all is well, 1 if nothing was done or found, 2 if the command itself was wrong.

MIT license, Nguyễn Hoàng.
