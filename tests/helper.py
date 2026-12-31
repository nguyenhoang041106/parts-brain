import os
import shutil
import tempfile
import unittest


class WithVault(unittest.TestCase):
    """A small made-up vault for each test."""
    files = {"wiki/projects/Line robot.md": "---\ntags: [project]\n---\n# Line robot\n",
             "wiki/projects/Trạm thời tiết.md": "---\ntags: [project]\n---\n",
             "index.md": "- [[Line robot]]\n"}

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        self.vault = os.path.join(self.top, "My vault")
        os.makedirs(os.path.join(self.vault, ".obsidian"))
        for path, text in self.files.items():
            self.write(path, text)

    def write(self, path, text):
        full = os.path.join(self.vault, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode())

    def read(self, path):
        with open(os.path.join(self.vault, path), "rb") as f:
            return f.read().decode()

    def part(self, name, file=None, body="", **props):
        lines = [f"part: {name}"]
        for key, value in props.items():
            lines += [f"{key}:"] + [f'  - "{v}"' for v in value] if isinstance(value, list) else [f"{key}: {value}"]
        self.write(f"wiki/parts/{file or name}.md", "---\ntags: [part]\n" + "\n".join(lines) + f"\n---\n# {name}\n{body}")

    def everything(self):
        found = {}
        for folder, _, names in os.walk(self.vault):
            for name in names:
                full = os.path.join(folder, name)
                with open(full, "rb") as f:
                    found[os.path.relpath(full, self.vault).replace(os.sep, "/")] = f.read()
        return found
