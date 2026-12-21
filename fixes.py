"""Corrections to the vendored source, applied to the build copy only.

Found in a page-by-page review of all 1468 pages. Every replacement states how
often it must match, so a changed source fails the build instead of passing by.
"""
import re

MARKUP = [
    # Three stars must stay with the scene they introduce, never end a page
    (r"""      \hfil \hbox{\lower14pt\hbox{\normalsize\Stars}}%
    }%
  }}""", r"""      \hfil \hbox{\lower14pt\hbox{\normalsize\Stars}}%
    }%
  }\par\nobreak}""", 1),
    (r"\par\rule{.5\textwidth}{.0pt}\vskip1pt\noindent}",
     r"\par\rule{.5\textwidth}{.0pt}\par\nobreak\vskip1pt\noindent}", 1),
    (r"\newcommand{\latersection}[1]{\sbre@k\section{#1}}",
     r"\newcommand{\latersection}[1]{\sbre@k\@secpenalty\@M\section{#1}\@secpenalty\z@}" "\n"
     # -300 upstream: with ragged pages that ends a page early for no reason
     r"\@secpenalty\z@", 1),
    # A letter stays with the line that introduces it.
    # Without \par the paragraph before a letter got the letter's tight line spacing
    ("\\newenvironment{writtenNote}{%\n", "\\newenvironment{writtenNote}{\\par\\nobreak\\csname @beginparpenalty\\endcsname=10000\\relax%\n", 1),
    # Same early page end as above
    (r"\pagebreak[1]", r"\pagebreak[0]", 1),
    # Contents: small caps for "part X" only, not for the whole title
    (r"\abbrev{#3, part #4}: #5}", r"#3, \abbrev{part #4}: #5}", 1),
]

CHAPTERS = {
    # typing errors
    13: [("the wrapper of one his cereal", "the wrapper of one of his cereal", 1)],
    # one line ran 2 mm into the margin
    61: [("She lowered her wand and stepped forward to receive her own Disillusionment—\n",
          "{\\sloppy She lowered her wand and stepped forward to receive her own Disillusionment—\\par}\n", 1)],
    82: [("\\emph{anywhere—} even", "\\emph{anywhere—}even", 1),
         ("remember where . “What", "remember where. “What", 1)],
    95: [("slowly began crawl to away from him", "slowly began to crawl away from him", 1)],
    100: [("into the woods,with the", "into the woods, with the", 1)],
    102: [("—”and Harry stopped", "—” and Harry stopped", 1), ("in a book,}”Harry", "in a book,}” Harry", 1)],
    111: [("sleeping from were torn", "sleeping form were torn", 1)],
    # a lone full stop left as a spacer in the Ghostbusters song
    11: [("sung by Lee Jordan.)}\n\n.\n\n", "sung by Lee Jordan.)}\n\n", 1)],
    # verse: first line flush like the others
    28: [("\\prophesy{The one with power", "\\noindent\\prophesy{The one with power", 1)],
    30: [("“\\emph{Don’t be frightened", "\\noindent“\\emph{Don’t be frightened", 1)],
    46: [("\\prophesy{Born to those", "\\noindent\\prophesy{Born to those", 1)],
    54: [("\\emph{WRONG\\\\", "\\noindent\\emph{WRONG\\\\", 1)],
    74: [("“\\emph{You who know the gate", "\\noindent“\\emph{You who know the gate", 1),
         ("“\\emph{Harry James Potter-Evans-Verres!\\\\", "\\noindent“\\emph{Harry James Potter-Evans-Verres!\\\\", 1)],
    # numbers in the text font
    86: [("$.01$", ".01", 1), ("$2 + 2 = $…", "2 + 2 = …", 1)],
    # gravestones on one page
    96: [("JAMES POTTER\\\\\nBORN 27 MARCH 1960\\\\\n", "JAMES POTTER\\\\*\nBORN 27 MARCH 1960\\\\*\n", 1),
         ("LILY POTTER\\\\\nBORN 30 JANUARY 1960\\\\\n", "LILY POTTER\\\\*\nBORN 30 JANUARY 1960\\\\*\n", 1)],
    119: [("put its back into the envelope", "put it back into the envelope", 1)],
    # the closing oath as verse
    122: [("\\begin{em}\n\\noindent{}Upon my life", "\\begin{verse}\\itshape\nUpon my life", 1),
          ("deal with that together.\n\\end{em}", "deal with that together.\n\\end{verse}", 1)],
    64: [
        # this font forbids embedding, and print files need every font embedded
        ("{Thundercats}", "{LumosPrint.otf}", 1),
        # keep headings with their text, without the part-empty pages of upstream
        ("\n\\clearpage\n", "\n\\needspace{11\\baselineskip}\n", 3),
        (r"\OmakeIVsection[1.2]{Prince Hamlet", "\\needspace{11\\baselineskip}\n" r"\OmakeIVsection[1.2]{Prince Hamlet", 1),
        (r"\OmakeIVsection{Tengen", "\\needspace{9\\baselineskip}\n" r"\OmakeIVsection{Tengen", 1),
    ],
}


def swap(text, rules, where):
    for old, new, times in rules:
        if text.count(old) != times:
            raise SystemExit(f"{where}: expected {times} x {old!r}, found {text.count(old)}")
        text = text.replace(old, new)
    return text


def opening(text):
    """Indent the second paragraph past the drop capital when the first is one line.

    \\hplettrineextrapara does nothing after a longer paragraph, so it is safe everywhere.
    """
    return re.sub(r"(\\lettrine(?:para)?\s*(?:\[[^\]]*\])?\{[^\n]*\n\n)(?=[^\\\s%]|\\(?:emph|parsel|shout|spell)\{)",
                  r"\1\\hplettrineextrapara\n", text, count=1)


def chapter(number, text):
    text = swap(text, CHAPTERS.get(number, []), f"chapter {number}")
    # the handwriting font squeezes œ until it cannot be read
    text = re.sub(r"\\begin\{writtenNote\}.*?\\end\{writtenNote\}",
                  lambda m: m.group(0).replace("œ", "oe"), text, flags=re.S)
    return opening(text)
