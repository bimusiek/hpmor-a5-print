#!/usr/bin/env python3
"""Typeset the three A5 volumes with Tectonic. Output: out/<n>-contents-A5.pdf"""
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
VOLUMES = json.loads((ROOT / "volumes.json").read_text())


def tex(v):
    body = [f"\\hpstartat{{{v['first'] - 1}}}"]
    if v["number"] == 1:
        body.insert(0, r"\hpch{000}")
    for n in range(v["first"], v["last"] + 1):
        if n in v.get("appendix", []):
            body.append(r"\stepcounter{chapter}")  # keep hpmor.com numbering
        else:
            body.append(f"\\hpch{{{n:03d}}}")
    # Omake chapters keep their own number but sit at the back, as upstream does
    for n in v.get("appendix", []):
        body += [f"\\hpstartat{{{n - 1}}}", f"\\hpch{{{n:03d}}}"]
    if v.get("exam"):
        body += [r"\appendix\renewcommand\chaptername{Appendix}", r"\input{chapters/hp-exam}"]
    return "\n".join([
        f"\\def\\volumetitle{{Harry Potter {v['subtitle']}}}",
        f"\\def\\volumesubtitle{{{v['subtitle']}}}",
        f"\\def\\volumeword{{{v['word']}}}",
        f"\\def\\volumerange{{{v['first']}–{v['last']}}}",
        r"\input{preamble}",
        r"\begin{document}", r"\hpfrontmatter", *body, r"\end{document}", ""])


def main():
    build, out = ROOT / "build", ROOT / "out"
    out.mkdir(exist_ok=True)
    wanted = [int(a) for a in sys.argv[1:]] or [1, 2, 3]
    for v in VOLUMES:
        n = v["number"]
        if n not in wanted:
            continue
        d = build / f"v{n}"
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        for name in ("chapters", "layout", "images"):
            shutil.copytree(ROOT / "upstream" / name, d / name)
        for f in (ROOT / "upstream" / "fonts").iterdir():
            shutil.copy(f, d)
        shutil.copy(ROOT / "book" / "preamble.tex", d)
        # Git stamps and page colours are unused here; gitinfo2 fails outside a checkout
        fmt = d / "layout" / "hp-format.tex"
        fmt.write_text("\n".join(l for l in fmt.read_text().splitlines()
                                 if "gitinfo2" not in l and "{pagecolor}" not in l)
                       .replace("{Lumos}", "{LumosPrint.otf}")
                       .replace("{AlegreyaSans-Italic}", "{HPParsel.otf}") + "\n")
        # Tectonic's bundle has another AlegreyaSans-Italic with a different glyph
        # order. Under its own name the text was laid out with one file and embedded
        # from the other, which printed all Parseltongue as garbage.
        shutil.copy(ROOT / "upstream/fonts/AlegreyaSans-Italic.otf", d / "HPParsel.otf")
        # Contents: small caps for "part X" only, not for the whole title
        markup = d / "layout" / "hp-markup.tex"
        old = r"\abbrev{#3, part #4}: #5}"
        assert markup.read_text().count(old) == 1
        markup.write_text(markup.read_text().replace(old, r"#3, \abbrev{part #4}: #5}"))
        shutil.copy(ROOT / "book" / "LumosPrint.otf", d)
        # This font forbids embedding, and print files need every font embedded
        omake = d / "chapters" / "hpmor-chapter-064.tex"
        hamlet = r"\OmakeIVsection[1.2]{Prince Hamlet"
        text = omake.read_text().replace("{Thundercats}", "{LumosPrint.otf}")
        assert text.count(hamlet) == 1
        # keep this heading off the foot of the page before its text
        omake.write_text(text.replace(hamlet, "\\clearpage\n" + hamlet))
        # The closing emblem is RGB black upstream; the interior prints in black only
        sign = "images/Deathly_Hallows_Sign.pdf"
        subprocess.run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite",
                        "-sColorConversionStrategy=Gray", "-dProcessColorModel=/DeviceGray",
                        f"-sOutputFile={d / sign}", str(ROOT / "upstream" / sign)], check=True)
        (d / "volume.tex").write_text(tex(v))
        r = subprocess.run(["tectonic", "--keep-logs", "volume.tex"], cwd=d, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (d / "tectonic.txt").write_text(r.stdout)
        if r.returncode:
            sys.exit(f"volume {n} failed:\n" + r.stdout[-3000:])
        shutil.copy(d / "volume.pdf", out / f"{n}-contents-A5.pdf")
        print(f"volume {n}: built")


main()
