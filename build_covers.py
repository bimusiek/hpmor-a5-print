#!/usr/bin/env python3
"""Draw the three A5 hardcover case wraps in CMYK. Output: out/<n>-cover-A5.pdf

Everything is DeviceCMYK. Text and shapes are vector outlines (no fonts in the
file); only the soft glow behind them is an image, at 300 ppi.
"""
import json
import math
import pathlib
import sys

import numpy as np
import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject
from reportlab.lib.colors import CMYKColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = pathlib.Path(__file__).resolve().parent
MM = 72 / 25.4
# Hard case for a 148 x 210 mm block. The shop gave only the spine widths; the
# rest are usual case-binding sizes, to be confirmed by the shop before printing.
W, H = 152.0, 216.0   # one side from spine edge to fore edge; boards 3 mm over the block
WRAP = 18.0           # turned over the board edges and glued inside, on all four sides
JOINT = 7.0           # hinge groove beside the spine: the art is centred on the flat board
PPI = 300

# spine in mm by page count, quoted by the print shop on 2026-12-21 for hard cases
SHOP_SPINES = {480: 33.0, 464: 32.0, 524: 36.0}

BG = (.65, .60, .45, .85)       # rich black, 255 % total ink
GLOW = (.78, .74, .00, .08)     # violet halo
PALE = (.10, .08, .04, .00)
COLOURS = {                     # gradient start, end
    1: ((.00, .88, .45, 0), (.00, .50, .90, 0)),
    2: ((.66, .40, .00, 0), (.62, .00, .18, 0)),
    3: ((.62, .00, .75, 0), (.04, .12, .90, 0)),
}
BACK = {
    1: ("Petunia married a scientist, and Harry Potter grew up in a house filled to the brim "
        "with books. Then the letter came, and with it a world where the laws of physics "
        "are more like suggestions. Harry means to find out why. He has a notebook, a "
        "Time-Turner, a Slytherin for a research partner, and no intention of "
        "leaving the universe the way he found it.",
        "It’s a terrific series, subtle and dramatic and stimulating.", "David Brin"),
    2: ("Winter at Hogwarts. In a cage, beneath a tattered cloak, waits the thing that every "
        "wizard fears and none will name. Harry looks, and understands what it is. But there "
        "are more of them, around a prison in the North Sea, and the Defence Professor "
        "has a favour to ask. Meanwhile Hermione Granger has had quite enough of "
        "being somebody’s sidekick.",
        "I have not laughed so hard in years! … Read it and laugh. Read it and learn.",
        "Eric S. Raymond"),
    3: ("The games are over. There is a trial in the Wizengamot, a price that no sane person "
        "would pay, and something moving in the corridors that the wards do not see. Harry "
        "has said that he will not accept the way the world is. Now the world is going to "
        "ask him whether he meant it. The final exam is not on the timetable.",
        "Poses hugely terrific questions that I, too, had thought of… and a number that I hadn’t.",
        "David Brin"),
}


class PathPen(BasePen):
    """Glyph outlines -> reportlab path, through an affine map to PDF points."""

    def __init__(self, gs, path, m):
        super().__init__(gs)
        self.p, self.m = path, m

    def t(self, pt):
        a, b, c, d, e, f = self.m
        return a * pt[0] + c * pt[1] + e, b * pt[0] + d * pt[1] + f

    def _moveTo(self, p): self.p.moveTo(*self.t(p))
    def _lineTo(self, p): self.p.lineTo(*self.t(p))
    def _curveToOne(self, a, b, c): self.p.curveTo(*self.t(a), *self.t(b), *self.t(c))
    def _closePath(self): self.p.close()


class Face:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.gs, self.order = self.tt.getGlyphSet(), self.tt.getGlyphOrder()
        self.upm = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def shape(self, text, size, track=0.0):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": track == 0})
        k, x, out = size / self.upm, 0.0, []
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((self.order[i.codepoint], x + p.x_offset * k))
            x += p.x_advance * k + track * size
        return out, x - track * size

    def width(self, text, size, track=0.0):
        return self.shape(text, size, track)[1]


LUMOS = Face(ROOT / "book/LumosPrint.otf")
ALEG = Face(ROOT / "upstream/fonts/Alegreya-Regular.otf")
ALEG_I = Face(ROOT / "upstream/fonts/Alegreya-Italic.otf")


def outline(path, face, text, size, x, y, track=0.0, down=False):
    """Append text outlines; origin in points. down=True reads top to bottom."""
    k = size / face.upm
    for g, dx in face.shape(text, size, track)[0]:
        m = (0, -k, k, 0, x, y - dx) if down else (k, 0, 0, k, x + dx, y)
        face.gs[g].draw(PathPen(face.gs, path, m))


def shape_points(n, cx, cy, r):
    """Closed outlines (mm) for the volume symbol: wand, stone, cloak."""
    t = r * .17  # stroke
    if n == 1:
        a = math.radians(45)
        ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        L, w = r * 1.08, t * .62
        return [[(cx + i * L * ux + j * w * px, cy + i * L * uy + j * w * py)
                 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]
    sides, rot = (180, 0) if n == 2 else (3, 90)
    R = r * (.92 if n == 2 else 1.12)
    inner = R - t if n == 2 else R - 2 * t
    dy = 0 if n == 2 else -R * .25  # centre the triangle by its height
    ring = lambda q: [(cx + q * math.cos(math.radians(rot + 360 * i / sides)),
                       cy + dy + q * math.sin(math.radians(rot + 360 * i / sides))) for i in range(sides)]
    return [ring(R), ring(inner)[::-1]]


def build(v, pages):
    n = v["number"]
    sheets = pages // 2
    spine = SHOP_SPINES[pages]  # a new page count needs a new width from the shop
    pw, ph = 2 * W + spine + 2 * WRAP, H + 2 * WRAP
    back_c = WRAP + (W - JOINT) / 2
    spine_c = WRAP + W + spine / 2
    front_c = WRAP + W + spine + (W + JOINT) / 2
    c0, c1 = (CMYKColor(*c) for c in COLOURS[n])

    out = ROOT / "out" / f"{n}-hardcover-A5.pdf"
    c = canvas.Canvas(str(out), pagesize=(pw * MM, ph * MM), pageCompression=1, enforceColorSpace="CMYK")
    c.setTitle(f"Harry Potter {v['subtitle']} - cover")
    # The whole sheet is needed: a trim box at the board edge could lose the wrap
    c.setTrimBox((0, 0, pw * MM, ph * MM))
    c.setBleedBox((0, 0, pw * MM, ph * MM))

    glow = []  # (kind, data, blur mm, strength)
    art = []   # (path, x0, y0, x1, y1) gradient-filled
    up = lambda y_top: WRAP + H - 3 - y_top  # mm from the block's top edge -> mm from page bottom

    def line(text, size, cx, y_top, track=.05, halo=.16):
        p = c.beginPath()
        w = LUMOS.width(text, size, track)
        x = cx * MM - w / 2
        outline(p, LUMOS, text, size, x, up(y_top) * MM, track)
        art.append((p, x, 0, x + w, 0))
        glow.append(("box", (cx - w / MM / 2, up(y_top), cx + w / MM / 2, up(y_top) + size * .7 / MM), 4, halo))
        return w / MM

    def symbol(cx, cy, r, halo):
        p = c.beginPath()
        for ring in shape_points(n, cx, cy, r):
            p.moveTo(ring[0][0] * MM, ring[0][1] * MM)
            for pt in ring[1:]:
                p.lineTo(pt[0] * MM, pt[1] * MM)
            p.close()
        art.append((p, (cx - r) * MM, (cy + r * .4) * MM, (cx + r) * MM, (cy - r * .4) * MM))
        glow.append(("shape", shape_points(n, cx, cy, r), r * .34, halo))

    # ---- front
    title = v["subtitle"].removeprefix("and the ").upper()
    line("HARRY POTTER", 31, front_c, 35)
    line("AND THE", 13, front_c, 44)
    size = min(31, 31 * 112 / (LUMOS.width(title, 31, .05) / MM))
    line(title, size, front_c, 58)
    symbol(front_c, up(103), 18, 1.0)
    line("BY", 11, front_c, 153)
    line("ELIEZER YUDKOWSKY", 23, front_c, 163)
    line("BASED ON THE WORKS OF", 10.5, front_c, 171.5)
    line("J. K. ROWLING", 23, front_c, 182)

    # ---- spine, read top to bottom
    def down(text, size, y_top, track=.04):
        p = c.beginPath()
        w = LUMOS.width(text, size, track)
        outline(p, LUMOS, text, size, spine_c * MM - size * .34, up(y_top) * MM, track, down=True)
        art.append((p, 0, up(y_top) * MM, 0, up(y_top) * MM - w))
        glow.append(("box", (spine_c - size * .3 / MM, up(y_top) - w / MM, spine_c + size * .3 / MM, up(y_top)), 3, .16))
        return w / MM

    y = 14.0
    y += down("HARRY POTTER", 12.8, y) + 2.5
    y += down("AND THE", 7, y) + 2.5
    y += down(title, 12.8, y)
    author = LUMOS.width("ELIEZER YUDKOWSKY", 10.5, .04) / MM
    numeral_top = 210 - 17
    a_top = numeral_top - 8 - author
    assert a_top - y > 16, f"spine text too long: {a_top - y:.1f} mm left for the symbol"
    symbol(spine_c, up((y + a_top) / 2), 5, .9)
    down("ELIEZER YUDKOWSKY", 10.5, a_top)
    line("I" * n, 14, spine_c, 210 - 12, track=.12)

    # ---- back
    blurb, quote, who = BACK[n]
    size, lead, measure = 11.5, 15.6, 104 * MM
    left = back_c * MM - measure / 2
    text = c.beginPath()

    def para(face, s, size, lead, y_pt, centre=False, measure=measure):
        words, row, rows = s.split(), [], []
        for word in words:
            if row and face.width(" ".join(row + [word]), size) > measure:
                rows.append(row)
                row = []
            row.append(word)
        rows.append(row)
        for r in rows:
            t = " ".join(r)
            x = back_c * MM - face.width(t, size) / 2 if centre else left
            outline(text, face, t, size, x, y_pt)
            y_pt -= lead
        return y_pt

    y_pt = para(ALEG, blurb, size, lead, up(37) * MM)
    symbol(back_c, up(110), 9, .9)
    y_pt = para(ALEG_I, f"“{quote}”", size, lead, up(142) * MM, centre=True, measure=82 * MM)
    para(ALEG, f"— {who}", 10.5, lead, y_pt - 2, centre=True)

    # ---- glow image, mixed in ink space
    s = PPI / 25.4
    px = (round(pw * s), round(ph * s))
    field = np.zeros((px[1], px[0]), np.float32)
    low = 4  # blur at quarter size, then enlarge: the halo has no fine detail
    for kind, data, blur, strength in glow:
        m = Image.new("L", (px[0] // low, px[1] // low), 0)
        d = ImageDraw.Draw(m)
        q = s / low
        if kind == "box":
            x0, y0, x1, y1 = data
            d.rectangle([x0 * q, (ph - y1) * q, x1 * q, (ph - y0) * q], fill=255)
        else:
            d.polygon([(x * q, (ph - yy) * q) for x, yy in data[0]], fill=255)
        m = Image.fromarray(gauss(np.asarray(m, np.float32) / 255, blur * q))
        m = np.asarray(m.resize(px, Image.BICUBIC), np.float32)
        if kind == "shape":
            m = m / m.max()  # thin outlines blur away to nothing otherwise
        field = 1 - (1 - field) * (1 - np.clip(m, 0, 1) * strength * .85)
    rng = np.random.default_rng(n)
    inks = np.empty((px[1], px[0], 4), np.uint8)
    for i in range(4):
        # dither before rounding to 8 bits so the dark gradient cannot band;
        # the flat background stays noise-free, which also keeps the file small
        ch = (BG[i] + (GLOW[i] - BG[i]) * field) * 255
        soft = np.clip(ch + rng.random(field.shape, np.float32), 0, 255)
        inks[..., i] = np.where(field > .004, soft, round(BG[i] * 255)).astype(np.uint8)
    tac = inks.sum(2).max() / 2.55
    c.drawImage(ImageReader(Image.fromarray(inks, "CMYK")), 0, 0, pw * MM, ph * MM)

    for p, x0, y0, x1, y1 in art:
        c.saveState()
        c.clipPath(p, stroke=0, fill=0, fillMode=1)
        c.linearGradient(x0, y0, x1, y1, (c0, c1), extend=True)
        c.restoreState()
    c.setFillColor(CMYKColor(*PALE))
    c.drawPath(text, stroke=0, fill=1, fillMode=1)
    c.showPage()
    c.save()
    # reportlab always declares Helvetica; nothing uses it and it is not embedded
    w = PdfWriter(clone_from=str(out))
    page = w.pages[0]
    page["/Resources"].pop("/Font", None)
    data = page.get_contents().get_data().replace(b"BT /F1 12 Tf 14.4 TL ET", b"")
    assert b" Tf" not in data
    stream = DecodedStreamObject()
    stream.set_data(data)
    page[NameObject("/Contents")] = w._add_object(stream.flate_encode())
    w.compress_identical_objects(remove_unreferenced=True)
    w.write(str(out))
    print(f"volume {n}: {pages} pages = {sheets} sheets, spine {spine} mm "
          f"sheet {pw:.1f} x {ph:.1f} mm, max ink {tac:.0f} %")


def gauss(a, sigma):
    r = int(3 * sigma) + 1
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for ax in (0, 1):
        n = a.shape[ax] + 2 * r
        f = np.fft.rfft(a, n, axis=ax) * np.fft.rfft(k, n).reshape((-1, 1) if ax == 0 else (1, -1))
        a = np.take(np.fft.irfft(f, n, axis=ax), range(r, r + a.shape[ax]), axis=ax).astype(np.float32)
    return a


for vol in json.loads((ROOT / "volumes.json").read_text()):
    if len(sys.argv) == 1 or str(vol["number"]) in sys.argv[1:]:
        build(vol, len(PdfReader(ROOT / "out" / f"{vol['number']}-contents-A5.pdf").pages))
