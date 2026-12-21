# HPMOR, three A5 volumes

Private print edition of *Harry Potter and the Methods of Rationality*. Not for sale.

| Vol. | Title | Chapters | Pages | Spine |
|---|---|---|---|---|
| I | Harry Potter and the Laws of Magic | 1–37 | 480 | 33 mm |
| II | Harry Potter and the Light in Azkaban | 38–77 | 464 | 32 mm |
| III | Harry Potter and the Enemy of Death | 78–122 | 524 | 36 mm |

Chapters keep their hpmor.com numbers. The two Omake chapters (11 and 64) sit at
the back of volumes I and II; the "Final Exam" post is an appendix to volume III.

## Build

    brew install tectonic ghostscript
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    python3 build_books.py            # out/<n>-contents-A5.pdf
    python3 check_books.py            # source text against the PDFs
    .venv/bin/python build_covers.py  # out/<n>-hardcover-A5.pdf (reads page counts)

- **Interior:** 148 × 210 mm, no bleed, black only, all fonts embedded.
- **Cover:** hard case wrap: each side 152 x 216 mm, spine, 18 mm turn-in all round;
  DeviceCMYK, text as outlines, art centred on the board beside a 7 mm hinge.
- **Spine:** widths quoted by the print shop per page count (`SHOP_SPINES`). The other
  case sizes are usual values, not the shop's: have them confirmed before printing.
- **Check:** `check_books.py` lists source passages it cannot find. The ones left are
  chapter-title macros, layout commands, the censor bars of chapter 89, a few very
  short openings, and chapter 64, where footnotes and section order lose its place.

`upstream/` is an unmodified copy of github.com/hpmor-book/hpmor (0086a89), with the
fonts gathered in one folder.
