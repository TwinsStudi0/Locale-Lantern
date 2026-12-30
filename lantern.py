"""Locale Lantern • offline QA for game localization tables. Python 3.10+."""
import argparse
from collections import Counter
import csv
from html import escape
import json
from pathlib import Path
import re
import sys

TOKEN = re.compile(
    r"\{\{[a-zA-Z_]\w*\}\}|(?<!\{)\{(?:\d+|[a-zA-Z_]\w*)?(?:,-?\d+)?(?::[^{}]+)?\}(?!\})"
    r"|%%|%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?[disufxX]"
)
TAG = re.compile(r"<(/?)(b|i|u|color|size|s|link)(=[^<>]*)?>", re.I)
AR = re.compile(r"[\u0621-\u063a\u0641-\u064a\u0671-\u06d3]")
DEMO = (
    {"welcome": "Hello {player}", "score": "Score {0}", "exit": "Exit",
     "shop": "<b>Buy</b>", "pause": "Pause", "resume": "Resume"},
    {"welcome": "أهلاً {player}", "score": "النقاط {1}", "exit": "خروج",
     "shop": "<b>شراء", "pause": "Pause"},
)


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate JSON key {name!r}")
        result[name] = value
    return result


def read_json(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(obj, dict):
        raise ValueError("Expected an object containing string translations")
    result = {}

    def walk(group, prefix):
        for key, value in group.items():
            name = prefix + "/" + key.replace("~", "~0").replace("/", "~1")
            if isinstance(value, dict):
                walk(value, name)
            elif isinstance(value, str):
                result[name] = value
            else:
                raise ValueError(f"Expected string at {name!r}")
    walk(obj, "")
    if not result:
        raise ValueError("Empty catalog")
    return result


def read_csv(path, source, target):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        header = next(rows, [])
        if len(header) != len(set(header)) or source == target or not {source, target} <= set(header[1:]):
            raise ValueError("Need distinct language columns following the key column")
        left, right = {}, {}
        for row in rows:
            if not row:
                continue
            if len(row) != len(header) or not row[0].strip() or row[0] in left:
                raise ValueError(f"Invalid row or duplicate key near line {rows.line_num}")
            left[row[0]], right[row[0]] = row[header.index(source)], row[header.index(target)]
        if not left:
            raise ValueError("Empty CSV")
        return left, right


def markup(text):
    stack, tags = [], Counter()
    for close, tag, attr in TAG.findall(text):
        tag = tag.lower()
        if close:
            if not stack or stack.pop() != tag:
                return None
        else:
            stack.append(tag)
            tags[tag + attr] += 1
    return None if stack else tags


def direction_ok(text):
    stack = []
    for ch in text:
        if ch in "\u202d\u202e":
            return False
        if ch in "\u2066\u2067\u2068":
            stack.append("\u2069")
        elif ch in "\u202a\u202b":
            stack.append("\u202c")
        elif ch in "\u202c\u2069" and (not stack or stack.pop() != ch):
            return False
    return not stack


def audit(left, right, arabic=True):
    findings = []

    def add(code, detail, severity="error"):
        findings.append(dict(key=key, code=code, detail=detail, severity=severity))

    for key in sorted(left.keys() | right.keys()):
        if key not in left:
            add("extra", "Check whether this key is obsolete.", "warning")
            continue
        if key not in right:
            add("missing", "Add the translated key.")
            continue
        a, b = left[key], right[key]
        if a.strip() and not b.strip():
            add("empty", "Translation is blank.")
            continue
        ta, tb = TOKEN.findall(a), TOKEN.findall(b)
        if Counter(ta) != Counter(tb):
            add("tokens", f"Expected {ta!r}, found {tb!r}.")
        elif [x for x in ta if x.startswith("%") and "$" not in x and x != "%%"] != [
                x for x in tb if x.startswith("%") and "$" not in x and x != "%%"]:
            add("order", "Keep unnumbered printf arguments in order.")
        if markup(a) is None:
            add("source_markup", "Repair the source tag nesting first.")
        if markup(b) is None or markup(a) != markup(b):
            add("markup", "Check formatting tags, attributes and closing order.")
        if not direction_ok(b):
            add("direction", "Review direction overrides or unpaired bidi controls.")
        plain = TOKEN.sub("", TAG.sub("", b))
        if arabic and re.search("[A-Za-z]{2}", plain) and not AR.search(plain):
            add("script", "No Arabic letters detected. Check names and acronyms manually.", "warning")
        if a.count("\n") != b.count("\n"):
            add("lines", "Line break count differs. Check layout.", "warning")
    errors = sum(f["severity"] == "error" for f in findings)
    return dict(source_keys=len(left), target_keys=len(right), errors=errors,
                warnings=len(findings)-errors, findings=findings)


def html(report):
    def safe(value):
        return escape(re.sub(r"[\u202a-\u202e\u2066-\u2069]", lambda m: ascii(m[0]), value))
    rows = "".join(
        f'<tr><td><bdi>{safe(f["key"])}</bdi></td><td class="{f["severity"]}">'
        f'{f["severity"]} / {f["code"]}</td><td>{safe(f["detail"])}</td></tr>'
        for f in report["findings"])
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Locale Lantern | QA report</title>
<style>body{background:#101722;color:#edf4ff;font:16px/1.6 system-ui;margin:5% auto;width:min(92%,960px)}
h1{letter-spacing:-1px}small{color:#6ce2cb;letter-spacing:2px}
table{background:#182434;border-collapse:collapse;width:100%;table-layout:fixed}
td,th{text-align:left;padding:12px;border-bottom:1px solid #354556;overflow-wrap:anywhere}
.error{color:#ff9790}.warning{color:#ffd27d}th{color:#a9c9ee}</style>
<small>LOCALE LANTERN / 0.1.0</small><h1>Translation checks</h1>""" + (
        f'<p>{report["source_keys"]} source keys · {report["target_keys"]} target keys · '
        f'{report["errors"]} errors · {report["warnings"]} warnings</p>'
        '<table><tr><th>Key</th><th>Finding</th><th>Action</th></tr>' + rows + '</table></html>')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--json", nargs=2, type=Path, metavar=("SOURCE", "TARGET"))
    group.add_argument("--csv", type=Path)
    parser.add_argument("--source", default="en")
    parser.add_argument("--target", default="ar")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings too")
    parser.add_argument("--html", type=Path, help="Create a new report without overwriting files")
    opts = parser.parse_args(argv)
    try:
        if opts.demo:
            pair = DEMO
        elif opts.json:
            pair = tuple(map(read_json, opts.json))
        else:
            pair = read_csv(opts.csv, opts.source, opts.target)
        report = audit(*pair, arabic=bool(re.match(r"^ar($|[-_])", opts.target, re.I)))
        if opts.html:
            with opts.html.open("x", encoding="utf-8") as stream:
                stream.write(html(report))
        print(json.dumps(report, indent=2, ensure_ascii=True))
        return int(bool(report["errors"] or (opts.strict and report["warnings"])))
    except (OSError, ValueError, csv.Error, RecursionError) as exc:
        print(f"Input/output error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
