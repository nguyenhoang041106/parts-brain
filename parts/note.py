"""Reads and changes the properties at the top of a note. Every line that is not meant stays as it is, to the byte."""
import re

from . import Problem

BOM = "\ufeff"
PLAIN = re.compile(r"[^\W\d_][\w .+/%()-]*[\w.+/%()]|[^\W\d_]|\d+(?:\.\d+)?[^\W\d_]{1,3}")
NOT_PLAIN = re.compile(r"(?i)y|n|yes|no|on|off|true|false|null|nan|inf|\d+e\d*")
KEY = re.compile(r"([^\s:#\-\[\]{}\"'][^:]*?|\"[^\"]+\"|'[^']+')\s*:(?:\s+(.*))?$")


class Note:
    ABSENT = object()

    def __init__(self, data):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise Problem("it is not stored as UTF-8 text") from None
        self.start = BOM if text.startswith(BOM) else ""
        lines = text[len(self.start):].splitlines(keepends=True) if "\n" in text else [text[len(self.start):]]
        lines = _only_real_ends(lines)
        self.end = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
        self.first, self.lines, self.last, self.body = "", [], "", "".join(lines)
        if lines and lines[0].rstrip() == "---":
            close = next((i for i, line in enumerate(lines[1:], 1) if line.rstrip() == "---"), None)
            if close is None:
                raise Problem("its properties have no line --- at the end")
            self.first, self.lines, self.last, self.body = lines[0], lines[1:close], lines[close], "".join(lines[close + 1:])
        keys = [k for k, _, _ in self._spans()]
        if len(keys) != len(set(keys)):
            raise Problem("a property is there twice")

    def data(self):
        return (self.start + self.first + "".join(self.lines) + self.last + self.body).encode("utf-8")

    def _spans(self):
        """Each property with its lines: (name in small letters, first, last + 1)."""
        spans = []
        for i, line in enumerate(self.lines):
            found = KEY.match(line.rstrip("\r\n"))
            if found:
                spans.append([found[1].strip("\"'").casefold(), i, i + 1])
            elif spans and re.match(r"\s+\S|-\s", line):
                spans[-1][2] = i + 1
        return spans

    def _span(self, key):
        return next(((a, b) for k, a, b in self._spans() if k == key.casefold()), None)

    def has(self, key):
        return self._span(key) is not None

    def keys(self):
        return [k for k, _, _ in self._spans()]

    def lines_of(self, key):
        """The lines of a property as they are written, or None."""
        span = self._span(key)
        return span and self.lines[span[0]:span[1]]

    def get(self, key):
        """A text, a list of texts, or None if it is empty or not there."""
        span = self._span(key)
        if not span:
            return None
        inline = _no_remark(KEY.match(self.lines[span[0]].rstrip("\r\n"))[2] or "")
        below = [line.strip() for line in self.lines[span[0] + 1:span[1]]]
        items = [_scalar(_no_remark(line[1:].strip())) for line in below if line == "-" or line.startswith("- ")]
        if inline.startswith("[") and not inline.startswith("[["):
            return [_scalar(x) for x in _split(" ".join([inline, *below]))]
        if inline:
            return _scalar(inline)
        return items or None

    def set(self, key, value):
        if value is self.ABSENT:
            new = None
        elif isinstance(value, (list, tuple)):
            new = [f"{key}:"] + [f"  - {_write(v)}" for v in value]
        else:
            new = [f"{key}: {_write(value)}".rstrip()]
        self.put_lines(key, new and [line + self.end for line in new])

    def put_lines(self, key, new):
        span = self._span(key)
        if span:
            after = self.lines[span[1]].strip() if span[1] < len(self.lines) else ""
            if after[:1] in ("]", "}"):
                raise Problem(f"its property “{key}” is written over several lines in a way this program does not change")
            self.lines[span[0]:span[1]] = new or []
        elif new:
            if not self.first:
                self.first = self.last = "---" + self.end
            self.lines += new


def table_in(body):
    """Where the table of a parts list stands in the text: (first, last + 1). None if there is none."""
    found = re.search(r"^[ \t]*\|[ \t]*Part[ \t]*\|.*(?:\n[ \t]*\|.*)*", body, re.M)
    return found and found.span()


def _only_real_ends(lines):
    """splitlines also cuts at rare signs that Obsidian does not count as the end of a line."""
    joined = []
    for line in lines:
        if joined and not joined[-1].endswith("\n"):
            joined[-1] += line
        else:
            joined.append(line)
    return joined


def _outside(text):
    """Every sign that is not inside quotes, with its place."""
    quote, skip = "", False
    for i, c in enumerate(text):
        if skip:
            skip = False
        elif quote == '"' and c == "\\" or quote == "'" and text[i:i + 2] == "''":
            skip = True
        elif quote:
            quote = "" if c == quote else quote
        elif c in "\"'" and (not text[:i].strip() or text[0] == "[" and text[:i].rstrip()[-1] in "[,"):
            quote = c
        else:
            yield i, c


def _no_remark(text):
    """Without “ # remark” at the end, unless that is inside quotes."""
    text = text.strip()
    cut = next((i for i, c in _outside(text) if c == "#" and text[i - 1:i] in ("", " ", "\t")), len(text))
    return text[:cut].rstrip()


def _split(text):
    """The items of “[a, b]”, without the brackets around them."""
    parts, start, depth = [], 1, 0
    for i, c in _outside(text):
        depth += (c == "[") - (c == "]")
        if c == "," and depth == 1 or depth == 0:
            parts.append(text[start:i])
            start = i + 1
    return [p.strip() for p in [*parts, text[start:]] if p.strip()]


def _scalar(text):
    if len(text) > 1 and text[0] == text[-1] == '"':
        return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), text[1:-1])
    if len(text) > 1 and text[0] == text[-1] == "'":
        return text[1:-1].replace("''", "'")
    return text


def _write(value):
    if value is None:
        return ""
    if isinstance(value, (int, Date)):
        return str(value)
    if PLAIN.fullmatch(value) and not NOT_PLAIN.fullmatch(value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


class Date(str):
    """A date, written without quotes, so that Obsidian knows it as one."""
