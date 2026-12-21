#!/usr/bin/env python3
"""Check that every paragraph of the LaTeX source is readable in the finished PDFs.

The PDF text layer comes from the embedded fonts, so a paragraph that prints as
wrong glyphs does not match its source. Exit status 1 if anything is missing.
"""
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent
SKIP = re.compile(r"\\(label|vspace|hspace|vskip|hskip|includegraphics|setlength|setcounter|input|fontspec|"
                  r"begin|end|pagebreak|nopagebreak|needspace|enlargethispage|hypertarget|penalty)\*?"
                  r"(\[[^\]]*\])*(\{[^{}]*\})?")


def norm(s):
    s = unicodedata.normalize("NFKD", s.replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae").replace("Æ", "ae"))
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    return re.sub(r"s+", "s", s)  # \parsel doubles every s


def source(path):
    note = False
    for i, line in enumerate(path.read_text().splitlines(), 1):
        line = re.sub(r"(?<!\\)%.*", "", line)
        line = re.sub(r"\\authorsnotetext\{.*", "", line)
        if r"\begin{chapterOpeningAuthorNote}" in line:  # upstream leaves these out of print
            note = True
        if note:
            note = r"\end{chapterOpeningAuthorNote}" not in line
            continue
        # the drop capital sits out of line in the PDF text, so start after it
        line = re.sub(r"\\lettrine\s*(\[[^\]]*\])?\s*\{(?:[^{}]|\{[^{}]*\})*\}\s*\{(?:[^{}]|\{[^{}]*\})*\}", " ", line)
        line = re.sub(r"\\am\b", " am ", re.sub(r"\\pm\b", " pm ", line))
        line = SKIP.sub(" ", line)
        # break at commands that take several arguments or add their own text
        for part in re.split(r"\\\\|&|\\(?:partchapter|namedpartchapter|chapter|lettrine)\b|\$", line):
            part = re.sub(r"\[[^\]]*\]", " ", part) if "\\" in part else part
            part = re.sub(r"\\[a-zA-Z]+\*?", " ", part)
            t = norm(part)
            if len(t) > 3:
                yield i, part.strip(), t


bad = 0
for v in json.loads((ROOT / "volumes.json").read_text()):
    n = v["number"]
    raw = subprocess.run(["pdftotext", str(ROOT / f"out/{n}-contents-A5.pdf"), "-"],
                         capture_output=True, text=True, check=True).stdout
    pages = []
    for k, p in enumerate(raw.split("\f")[4:]):
        rows = [r for r in p.split("\n") if r.strip()]
        rows = [r for r in rows if norm(r) != str(k + 1)]
        if rows and rows[0].replace(" ", "").upper().startswith(("HARRYPOTTERAND", "CHAPTER", "APPENDIX")) and len(rows) > 5:
            rows = rows[1:]
        pages.append(norm("".join(rows)))
    text = "".join(pages)
    ids = [c for c in range(v["first"], v["last"] + 1) if c not in v["appendix"]] if "appendix" in v else list(range(v["first"], v["last"] + 1))
    ids += v.get("appendix", [])
    split = []
    pos = total = missed = chars = 0
    for c in ids:
        start = pos
        for i, shown, t in source(ROOT / f"upstream/chapters/hpmor-chapter-{c:03d}.tex"):
            total += 1
            chars += len(t)
            at = text.find(t, max(0, pos - 400))
            if at < 0 or (len(t) > 25 and at > pos + 6000):
                # a figure, page number or running head can split a passage: accept it
                # only if all of it is there in two pieces that are close together
                cut = next((k for k in range(len(t) - 1, 0, -1) if text.find(t[:k], max(0, pos - 400), pos + 9000) >= 0), 0)
                a = text.find(t[:cut], max(0, pos - 400)) + cut
                b = text.find(t[cut:], a) if cut else -1
                if 0 <= b - a < 60:
                    split.append((c, i, text[a:b]))
                    pos = b + len(t) - cut
                    continue
                missed += 1
                print(f"  vol {n} ch {c} line {i}: {shown[:90]!r}\n      source …{t[max(0,cut-15):cut+25]}  pdf …{text[max(0,a-15):a+25]}")
            elif len(t) > 25:
                pos = at + len(t)
        if pos == start:
            print(f"  vol {n} ch {c}: NOTHING FOUND")
            missed += 1
    print(f"volume {n}: {len(ids)} chapters, {total} source passages, {missed} not found; "
          f"source {chars} characters, PDF {len(text)}")
    print('  split by:', split)
    bad += missed
sys.exit(bool(bad))
