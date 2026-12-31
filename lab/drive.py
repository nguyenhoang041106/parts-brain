"""Stands in for the person, so that the vault test lab can try parts brain. Only for made-up vaults.

--prepare puts sixty parts in the vault. Then the run saves one long list: a recount, bought and used parts, new
parts, projects, places, datasheets and remarks. If a note changes in that moment it does what a person would do: it saves again.
"""
import argparse
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parts.commands import main as parts  # noqa: E402

STEPS = ["1", "2.2", "4.7", "10", "22", "33", "47", "68", "82", "100"]
BEFORE = "@Box 1\n" + "".join(f"20 {s}k resistor\n" for s in STEPS) + "@Hộp 2\n" + "".join(f"5 tụ {s}nF\n" for s in STEPS) \
    + "@\n" + "".join(f"{n}x Test chip {n}\n" for n in range(1, 41))


def the_list(vault):
    projects = []
    for folder, below, names in os.walk(vault):
        below[:] = sorted(b for b in below if not b.startswith("."))
        if os.path.basename(folder) == "projects":
            projects += [n[:-3] for n in sorted(names) if n.endswith(".md") and not set(n) & set("#@[]|")]
    first = next((f" #{p}" for p in projects if sum(q.casefold().startswith(p.casefold()) for q in projects) == 1), "")
    return ("@Box 1\n" + "".join(f"{n + 3} {s}k resistor\n" for n, s in enumerate(STEPS))
            + "@Hộp 2\n" + "".join(f"+10 {s}nF capacitor\n" for s in STEPS)
            + "@Drawer 3\n" + "".join(f"-1 Test chip {n}\n" for n in range(1, 11))
            + "".join(f"? Test chip {n} https://example.com/{n}.pdf // tried on the bench, chạy tốt\n" for n in range(11, 41))
            + f"1x ESP32 DevKit{first}\n2 cảm biến siêu âm HC-SR04{first}\n? L298N module\n"
            + "".join(f"{n}x Relay 5V type {n}\n" for n in range(1, 31)))


def main():
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("vault")
    ask.add_argument("--keep")
    ask.add_argument("--undo", action="store_true")
    ask.add_argument("--prepare", action="store_true")
    ask = ask.parse_args()
    if ask.undo:
        return parts(["undo", ask.vault, "--keep", os.path.join(ask.keep, "undo")])
    with tempfile.TemporaryDirectory() as own:
        file = os.path.join(own, "list.txt")
        with open(file, "w", encoding="utf-8") as f:
            f.write(BEFORE if ask.prepare else the_list(ask.vault))
        if ask.prepare:
            return parts(["save", ask.vault, file, "--keep", os.path.join(own, "undo"), "--today", "2026-11-01"])
        for _ in range(6):
            code = parts(["save", ask.vault, file, "--keep", os.path.join(ask.keep, "undo"), "--today", "2026-12-31"])
            if code == 0:
                break
        return code


if __name__ == "__main__":
    sys.exit(main())
