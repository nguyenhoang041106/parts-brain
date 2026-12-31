"""Makes the pictures of the guide from the made-up vault. Needs Linux with a screen, ImageMagick, WeasyPrint and pdftoppm:
python3 lab/pictures.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from parts import window as w  # noqa: E402
from parts.labels import Sheet, for_parts, html  # noqa: E402

EXAMPLES, TARGET = os.path.join(HERE, "examples"), os.path.join(HERE, "docs", "pictures")


def text(name):
    with open(os.path.join(EXAMPLES, name), encoding="utf-8") as f:
        return f.read()


def main():
    folder = tempfile.mkdtemp()
    vault, settings = os.path.join(folder, "Made-up vault"), os.path.join(folder, "settings.json")
    shutil.copytree(os.path.join(EXAMPLES, "Made-up vault"), vault)
    with open(settings, "w", encoding="utf-8") as f:
        json.dump({"vault": vault}, f)
    os.makedirs(TARGET, exist_ok=True)
    window = w.Window(settings)
    root = window.root
    root.geometry("1000x600+0+0")
    tabs = next(c for c in root.winfo_children() if isinstance(c, w.ttk.Notebook))

    def picture(name):
        root.after(500, root.quit)
        root.mainloop()
        window.vault_name.set("C:/Users/me/Documents/parts-brain/examples/Made-up vault")
        root.update()
        size = f"{root.winfo_width()}x{root.winfo_height()}+{root.winfo_rootx()}+{root.winfo_rooty()}"
        subprocess.run(["import", "-window", "root", "-crop", size, "+repage", "-colors", "64", os.path.join(TARGET, name + ".png")], check=True)

    def enter(words):
        window.text.delete("1.0", "end")
        window.text.insert("1.0", words)
        window.preview()

    enter(text("first count.txt"))
    picture("1-the-first-count")
    window.save()
    enter("5 resistor 10k @box 1\n+10 điện trở 1k 1/4W\n1 HC-SR04 #Line robbot\n")
    picture("2-questions")
    tabs.select(1)
    window.project.set("Line robot")
    with mock.patch.object(w.filedialog, "askopenfilename", lambda **_: os.path.join(EXAMPLES, "line robot from KiCad.csv")):
        window.open_list()
    window.more.set("2x N20 motor")
    window.add_need()
    for row in window.needs.get_children():
        if window.needs.item(row, "values")[0] == "LED":
            window.needs.selection_set(row)
    picture("3-what-is-missing")
    window.take()
    window.save_project()
    tabs.select(0)
    enter("-2 ESP32 DevKit\n")
    window.save()
    picture("4-a-warning")
    tabs.select(2)
    window.words.set("@Box 1")
    picture("5-find")
    page = os.path.join(folder, "labels")
    with open(page + ".html", "w", encoding="utf-8") as f:
        f.write(html(for_parts(window.store.parts), Sheet()))
    subprocess.run(["weasyprint", page + ".html", page + ".pdf"], check=True, stderr=subprocess.DEVNULL)
    subprocess.run(["pdftoppm", "-r", "110", "-png", "-singlefile", page + ".pdf", page], check=True)
    subprocess.run(["convert", page + ".png", "-trim", "-bordercolor", "white", "-border", "12", "-colors", "32", os.path.join(TARGET, "6-labels.png")], check=True)
    shutil.rmtree(folder)


if __name__ == "__main__":
    main()
