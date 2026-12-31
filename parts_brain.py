"""Parts brain. Open this file in Thonny and press F5 for the window, or give a command (see README.md)."""
import os
import sys

if sys.version_info < (3, 10):
    sys.exit("Parts brain needs Python 3.10 or newer. Thonny 4 brings it along.")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parts.commands import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
