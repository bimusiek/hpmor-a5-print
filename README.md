# HPMOR, three A5 volumes

Private print edition of *Harry Potter and the Methods of Rationality*. Not for sale.

| Vol. | Title | Chapters | Pages | Spine |
|---|---|---|---|---|
| I | Harry Potter and the Laws of Magic | 1–37 | 480 | 31.5 mm |
| II | Harry Potter and the Light in Azkaban | 38–77 | 464 | 30.5 mm |
| III | Harry Potter and the Enemy of Death | 78–122 | 524 | 34.0 mm |

Chapters keep their hpmor.com numbers. The two Omake chapters (11 and 64) sit at
the back of volumes I and II; the "Final Exam" post is an appendix to volume III.

## Build

    brew install tectonic ghostscript
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    python3 build_books.py            # out/<n>-contents-A5.pdf
    .venv/bin/python build_covers.py  # out/<n>-cover-A5.pdf (reads page counts)

- **Interior:** 148 × 210 mm, no bleed, black only, all fonts embedded.
- **Cover:** back + spine + front, 5 mm bleed, DeviceCMYK, text as outlines.
- **Spine:** linear fit to the six widths the print shop quoted for satin 100 g.
  Another paper means other widths: edit `SHOP_SPINES` in `build_covers.py`.

`upstream/` is an unmodified copy of github.com/hpmor-book/hpmor (0086a89), with the
fonts gathered in one folder.
