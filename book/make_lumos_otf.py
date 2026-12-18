"""Convert upstream Lumos.ttf to CFF outlines: xdvipdfmx cannot embed the original."""
import pathlib
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

here = pathlib.Path(__file__).resolve().parent
src = TTFont(here.parent / "upstream/fonts/Lumos.ttf")
gs, order = src.getGlyphSet(), src.getGlyphOrder()
fb = FontBuilder(src["head"].unitsPerEm, isTTF=False)
fb.setupGlyphOrder(order)
fb.setupCharacterMap(src.getBestCmap())
cs = {}
for g in order:
    rec = DecomposingRecordingPen(gs)
    gs[g].draw(rec)
    pen = T2CharStringPen(gs[g].width, gs)
    rec.replay(pen)
    cs[g] = pen.getCharString()
fb.setupCFF("LumosPrint", {"FullName": "Lumos Print"}, cs, {})
fb.setupHorizontalMetrics({g: (src["hmtx"][g][0], src["hmtx"][g][1]) for g in order})
hh = src["hhea"]
fb.setupHorizontalHeader(ascent=hh.ascent, descent=hh.descent)
fb.setupNameTable({"familyName": "Lumos Print", "styleName": "Regular", "psName": "LumosPrint"})
fb.setupOS2(sTypoAscender=hh.ascent, sTypoDescender=hh.descent, usWinAscent=hh.ascent, usWinDescent=-hh.descent)
fb.setupPost()
for t in ("GPOS", "GSUB", "GDEF"):  # keep kerning and ligatures
    if t in src:
        fb.font[t] = src[t]
fb.save(here / "LumosPrint.otf")
