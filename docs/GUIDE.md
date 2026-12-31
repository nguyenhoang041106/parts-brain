# Guide with pictures

This goes once through everything with the made-up vault that comes in the folder `examples`. Every rule and every sign is in the
[README](../README.md). The pictures were taken on Linux. On Windows the buttons look different, the words are the same.

## 1. Start

1. Unpack the ZIP into a normal folder, for example `Documents\parts-brain`.
2. Open `parts_brain.py` in Thonny and press F5.
3. Press **Choose vault…** and take the folder `examples\Made-up vault`. The program remembers it.

## 2. The first count

Take one box, type its name with `@` in front, then one line for each thing in it. Here the text of `examples\first count.txt` was pasted.

![On the left the typed list, on the right a table with fourteen new parts](pictures/1-the-first-count.png)

- On the right you see what the program understood: `điện trở 220 ohm` became Resistor 220R, `tụ 104` became Capacitor 100nF.
- `20x 1k, 4.7k, 22k resistor` gave three parts of 20.
- `? breadboard` means: I have one, and will count it later.
- Nothing is written until you press **Save in the vault**.

## 3. When the program asks

![Three lines, one of them in brown and one in red](pictures/2-questions.png)

- **Brown** is something to look at. Line 1 would be a second part beside Resistor 10k 1/4W. Click the line to read the whole sentence at the bottom. If it is
  the same part, write its full name.
- **Red** has to be put right first. Line 3 names a project without a note. The bottom line asks "Is it Line robot?". One red line stops the
  whole list, so nothing is ever half entered.
- Line 2 is fine: 10 were bought, so 20 become 30.

## 4. What a project is missing

Open the tab **Projects**, choose `Line robot`, press **Open a list from KiCad…** and take `examples\line robot from KiCad.csv`. Then type `2x N20 motor`
below the table and press **Add**, because motors are not on the board.

![The parts list of the project, missing parts in red, the line LED marked](pictures/3-what-is-missing.png)

- **Red** is missing: four things to buy.
- **LED** is not certain, because KiCad only says "LED". Mark the line, look at the part that is suggested below, and press **Take it**. The program remembers
  the answer.
- For three boards, write 3 at **Boards**.
- **Copy what to buy** puts the shopping list on the clipboard. When the parts arrive, paste the same lines under **Enter and count**.
- Press **Save in the vault** to keep all this in a note beside the parts.

## 5. The warning

From now on every saved list checks the projects again. Here both ESP32 boards were used for something else, with the line `-2 ESP32 DevKit`.

![At the bottom: Line robot is missing 1x Capacitor 100uF, 1x Header 1x4, 1x ESP32 DevKit, 1x LM7805, 2x N20 motor](pictures/4-a-warning.png)

The table `Missing parts.base` in the folder `wiki/parts` is made to show the same for all projects in Obsidian.

## 6. Find

![All parts in Box 1](pictures/5-find.png)

Type a value, a kind, a name, `@` with a place or `#` with a project. A double click opens the note in Obsidian.

## 7. Labels

Search for what you want, then press **Labels for these parts**. With an empty search you get all of them. The page opens in the browser: Ctrl+P, A4, scale 100 %, no margins.

![Labels with a large value and the place below](pictures/6-labels.png)

**Labels for the places** makes labels for the boxes themselves. For sheets of stickers, see "Labels" in the README.

## 8. Take it back

**Undo last save** takes back one list after the other, also after the program was closed. Press it until the program says that there is nothing left, and the
made-up vault is as it was at the start.

## 9. Your own parts

1. Make a copy of the vault, and use the program on the copy first.
2. Decide how your places are called. Short names such as `Box 1` are quickest to type.
3. Do one box each evening. `?` is fine for bags that you do not want to count now.
4. Every few months choose a place beside **Count a place** and press **Make the list**. Put the numbers in where you see `?`.

## If something goes wrong

| What you see | What to do |
|---|---|
| "Choose the vault first" | Press **Choose vault…** and take the folder that you open in Obsidian |
| A line stays red | Click it and read the sentence at the bottom |
| A note cannot be written, or could not be put back | Another program holds it. Close that note, wait a moment, and press the button again |
| "a fault in the program" | Look at the notes before you go on. **Undo last save** takes back the last list. The details are in the Shell of Thonny |
| `settings.json` cannot be read | A sign is wrong in it. Write `/` in paths, or delete the file: then only the vault has to be chosen again, and your sizes for labels |
| The labels come out too small or too large | Set the scale in the print window to 100 %, not "fit to page" |
