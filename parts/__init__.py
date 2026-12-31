"""Keeps the electronic parts of an Obsidian vault: one note for each part."""
VERSION = "1.0.1"


class Problem(Exception):
    """Something the person has to know or decide. The text is shown as it is."""
