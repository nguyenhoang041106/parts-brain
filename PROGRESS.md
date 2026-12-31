# Progress

Batch 1 of 3 is done: version 0.1.0, 31 December 2026. Batches 2 and 3 wait for a "continue".

- [x] Batch 1: part notes, quick entry, search, stock count, undo, window, commands. Tested in the vault test lab, see RESULT.md
- [ ] Batch 2: read a KiCad parts list, say what is missing for a project, printable labels
- [ ] Batch 3: guide with pictures, review, version 1.0.0

To go on: git clone parts-brain.bundle parts-brain, read docs/design.md and RESULT.md, run
`python3 -m unittest discover -s tests -t .` and make the ZIP with `python3 pack.py`.

The vault test lab runs `lab/drive.py`: `--prepare` before, `{vault} --keep {work}` as the run, the same with `--undo` to take it back, with the
rules of `upgrade-rules.json`.
