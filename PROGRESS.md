# Progress

All three batches are done: version 1.0.0, 31 December 2026. Version 1.0.1, 1 January 2027: checked on Windows, tests corrected.

- [x] Batch 1: part notes, quick entry, search, stock count, undo, window, commands. Tested in the vault test lab, see RESULT.md
- [x] Batch 2: read a KiCad parts list, say what is missing for a project, what to buy, finished projects, printable labels. Tested the same way
- [x] Batch 3: review with fixes, guide with pictures, everything tested again, version 1.0.0

To change something later: git clone parts-brain.bundle parts-brain, read docs/design.md and RESULT.md, run
`python3 -m unittest discover -s tests -t .` and make the ZIP with `python3 pack.py`.

The vault test lab runs `lab/drive.py`: `--prepare` before, `{vault} --keep {work}` as the run, the same with `--undo` to take it back, with the
rules of `upgrade-rules.json`.
