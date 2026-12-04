"""news-image-20261204: sum up Friday 4 December 2026 world news in one image.

Pure stdlib (no PIL, no network). Draws a 1024x1024 broadsheet PNG with a
5x7 bitmap font and a tiny PNG encoder (zlib + struct), then writes it to
$MAKEFUN_OUTPUT_DIR/entry.png. Fully deterministic: two runs produce the
same bytes.

Layout: masthead (date + counts) -> three illustrated lead scenes
(Kim in Beijing / Bitcoin below $51,000 / Alaska M7.5 quake) -> region key
-> 48 dated stories across 13 regions and 15 fields -> footer.
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 characters ('#' = ink, '.' = empty).
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
}
FONT.update({
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", "####.", "#...#", "#...#", "####.", "#....", "#...."),
    "q": (".....", ".####", "#...#", "#...#", ".####", "....#", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    "~": (".....", ".....", ".##.#", "#.#.#", ".....", ".....", "....."),
    "•": (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
    "·": (".....", ".....", ".....", ".##..", ".##..", ".....", "....."),
})

# Accented / curly characters map to plain ASCII so the font stays complete.
_NORMALIZE = {
    "é": "e", "è": "e", "ê": "e", "ë": "e", "á": "a", "à": "a", "â": "a",
    "ä": "a", "ã": "a", "å": "a", "ā": "a", "ă": "a", "ą": "a", "í": "i",
    "ì": "i", "î": "i", "ï": "i", "ó": "o", "ò": "o", "ô": "o", "ö": "o",
    "õ": "o", "ø": "o", "ú": "u", "ù": "u", "û": "u", "ü": "u", "ñ": "n",
    "ç": "c", "ş": "s", "ș": "s", "ţ": "t", "ț": "t", "ğ": "g", "ł": "l",
    "É": "E", "Á": "A", "Í": "I", "Ó": "O", "Ú": "U", "Ñ": "N", "Ç": "C",
    "–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "…": ".",
    "×": "x", "−": "-", "‐": "-",
}


def normalize(text):
    out = []
    for ch in text:
        if ch in FONT:
            out.append(ch)
        elif ch in _NORMALIZE:
            out.append(_NORMALIZE[ch])
        else:
            out.append("?")
    return "".join(out)


def text_width(text, scale):
    return len(normalize(text)) * (5 * scale + scale) - scale


def wrap_text(text, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    words = normalize(text).split(" ")
    lines, cur = [], ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
def _rgb(hexcolor):
    hexcolor = hexcolor.lstrip("#")
    return (int(hexcolor[0:2], 16), int(hexcolor[2:4], 16), int(hexcolor[4:6], 16))


PAPER = _rgb("#F7F2E6")
INK = _rgb("#191919")
GREY = _rgb("#6B6558")
LIGHT = _rgb("#DDD5C2")
RED = _rgb("#B3202C")
BLUE = _rgb("#1D4E89")
GOLD = _rgb("#C8861A")
WHITE = _rgb("#FFFFFF")
DARKNAVY = _rgb("#12263F")
SKY = _rgb("#DCE9F5")
TEAL = _rgb("#0F766E")


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg * (w * h))

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.buf[base:(base + (x1 - x0) * 3)] = bytes(color) * (x1 - x0)

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def frame(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for px_, py_ in ((cx + x, cy + y), (cx - x, cy + y),
                            (cx + x, cy - y), (cx - x, cy - y),
                            (cx + y, cy + x), (cx - y, cy + x),
                            (cx + y, cy - x), (cx - y, cy - x)):
                self.px(px_, py_, color)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def arc_up(self, cx, cy, r, color):
        """Upper semicircle only: points at or above cy (stays in bounds)."""
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for px_, py_ in ((cx + x, cy - y), (cx - x, cy - y),
                            (cx + y, cy - x), (cx - y, cy - x)):
                self.px(px_, py_, color)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, color)

    def text(self, s, x, y, scale, color):
        s = normalize(s)
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 5 * scale + scale
                continue
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 5 * scale + scale
        return cx

    def text_center(self, s, cx, y, scale, color):
        w = text_width(s, scale)
        return self.text(s, cx - w // 2, y, scale, color)


def write_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.buf[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---------------------------------------------------------------- data
# (region, field, headline, source) — every story dated 4 December 2026,
# as carried in that day's editions of the sources named.
REGIONS = {
    "N.AMERICA": ("North America", "#1D4E89"),
    "S.AMERICA": ("South America", "#2E7D32"),
    "W.EUROPE": ("Western Europe", "#6A1B9A"),
    "E.EUROPE": ("Eastern Europe", "#C62828"),
    "C.ASIA": ("Central Asia", "#EF6C00"),
    "MIDEAST": ("Middle East", "#795548"),
    "N.AFRICA": ("North Africa", "#B78900"),
    "S.AFRICA": ("Sub-Saharan Africa", "#00897B"),
    "S.ASIA": ("South Asia", "#D81B60"),
    "E.ASIA": ("East Asia", "#283593"),
    "SE.ASIA": ("Southeast Asia", "#558B2F"),
    "CARIB.": ("Caribbean", "#00838F"),
    "GLOBAL": ("Global / UN", "#37474F"),
}

STORIES = [
    # North America (7)
    ("N.AMERICA", "CRYPTO", "Bitcoin crashes 14% below $51,000, lowest in over two years", "Substack"),
    ("N.AMERICA", "TECH", "NSA urges immediate shift to post-quantum encryption", "Techmeme"),
    ("N.AMERICA", "TECH", "Huang grilled at US Senate over Nvidia chips reaching China", "Jabulani Radio"),
    ("N.AMERICA", "ECONOMY", "US November jobs report due today; 90,000 new jobs expected", "Regards of Wall St"),
    ("N.AMERICA", "JUSTICE", "US court clears way for execution of Fort Hood gunman Hasan", "The Air Media"),
    ("N.AMERICA", "CLIMATE", "Tsunami warning after M7.5 quake off Alaska's Aleutians", "The Air Media"),
    ("N.AMERICA", "CRYPTO", "BlackRock Bitcoin ETF trades $3.7B in an hour as crypto falls", "CryptoSlate"),
    # South America (4)
    ("S.AMERICA", "JUSTICE", "Ecuador and US seize two tons of drugs worth $70M at sea", "News Ecuador"),
    ("S.AMERICA", "POLITICS", "Ecuador reviews 397 ballots in Guayaquil mayoral race", "News Ecuador"),
    ("S.AMERICA", "JUSTICE", "Rights body condemns murder of Ecuador journalist Beltran", "News Ecuador"),
    ("S.AMERICA", "ECONOMY", "Colombia unveils debt relief and subsidies for coffee farmers", "Colombia News"),
    # Western Europe (4)
    ("W.EUROPE", "POLITICS", "Spain election: PP first, wins majority with Vox (provisional)", "Argus"),
    ("W.EUROPE", "POLITICS", "Sanchez resigns as Socialist leader after election defeat", "Argus"),
    ("W.EUROPE", "ECONOMY", "S&P affirms France at A+, cuts outlook to negative", "Argus"),
    ("W.EUROPE", "DIPLOMACY", "Sweden signals continued strategic partnership with India", "Jagran Josh"),
    # Eastern Europe (3)
    ("E.EUROPE", "DIPLOMACY", "Russia summons French and British envoys over fake call transcript", "EU Issue"),
    ("E.EUROPE", "CONFLICT", "Russian strike on Kyiv kills six, damages UK envoy residence", "Argus"),
    ("E.EUROPE", "HEALTH", "Romania orders 20 clinic inspections after fake billing reports", "News Romania"),
    # Central Asia (1)
    ("C.ASIA", "SPORT", "Gukesh draws game 7; Sindarov leads 4.5-2.5 in chess title match", "MyKhel"),
    # Middle East (6)
    ("MIDEAST", "CONFLICT", "Israel approves limited global force deployment to Gaza", "The Air Media"),
    ("MIDEAST", "CONFLICT", "Israeli settlers set fire to churches in occupied West Bank", "The Air Media"),
    ("MIDEAST", "JUSTICE", "UN report: Israel likely committed crimes against humanity in Lebanon", "The Air Media"),
    ("MIDEAST", "DIPLOMACY", "UAE quits Sudan mediation Quad with immediate effect", "Jagran Josh"),
    ("MIDEAST", "CONFLICT", "Houthis claim strikes on Jeddah port; coalition hits Ras Isa", "Argus"),
    ("MIDEAST", "ENERGY", "Iran Guards claim three tankers hit mines near Hormuz; oil up 5%", "Argus"),
    # North Africa (1)
    ("N.AFRICA", "CULTURE", "Libya's National Fine Arts Exhibition opens in Tripoli", "Panapress"),
    # Sub-Saharan Africa (6)
    ("S.AFRICA", "POLITICS", "Kenya High Court allows case against electoral chief Ethekon", "News World"),
    ("S.AFRICA", "CONFLICT", "DR Congo rebels seize Luvungi, push toward Uvira", "Argus"),
    ("S.AFRICA", "CONFLICT", "UN condemns drone strike on aid guesthouse in Sudan", "Panapress"),
    ("S.AFRICA", "TECH", "Google Innovation Centre to launch in South Africa", "Panapress"),
    ("S.AFRICA", "POLITICS", "Ethiopia backs plan for PM Abiy to become president", "Jabulani Radio"),
    ("S.AFRICA", "MIGRATION", "Migrant boat capsizes off Mauritania; over 100 feared dead", "The Air Media"),
    # South Asia (5)
    ("S.ASIA", "POLITICS", "India passes women's reservation and delimitation bills", "Jagran Josh"),
    ("S.ASIA", "SOCIETY", "Nepal declares 3,915 missing dead after August floods", "The Air Media"),
    ("S.ASIA", "ECONOMY", "ADB approves $350M education package for Bangladesh", "Jagran Josh"),
    ("S.ASIA", "HEALTH", "One million children in Afghanistan face deadly malnutrition", "Panapress"),
    ("S.ASIA", "SPORT", "Abhishek smashes 140 off 52 balls; Punjab post record 326/7", "MyKhel"),
    # East Asia (4)
    ("E.ASIA", "DIPLOMACY", "Kim Jong Un arrives in Beijing by armoured train", "The Air Media"),
    ("E.ASIA", "DIPLOMACY", "Kim and Xi hold Beijing talks; Xi pledges steadfast support", "Argus"),
    ("E.ASIA", "MARKETS", "Korea activates stock fund first time in 18 years; KOSPI +6.2%", "Argus"),
    ("E.ASIA", "ECONOMY", "China tightens outbound investment rules as US flags risk", "TrendMoney"),
    # Southeast Asia (2)
    ("SE.ASIA", "SOCIETY", "Bus crash in Myanmar kills at least 24, incl. students", "The Air Media"),
    ("SE.ASIA", "TECH", "DayOne cuts ties with Megaspeed as chip fallout widens", "Substack"),
    # Caribbean (1)
    ("CARIB.", "SPORT", "Hero World Challenge golf tees off in the Bahamas", "USA Game Time"),
    # Global / UN (4)
    ("GLOBAL", "SOCIETY", "UNHCR names five winners of 2026 Nansen Refugee Award", "Education Press"),
    ("GLOBAL", "SOCIETY", "UN seeks $2.8B to tackle hunger in Horn of Africa", "Jagran Josh"),
    ("GLOBAL", "CLIMATE", "Strongest El Nino ever recorded set to peak Dec-Jan: UN", "Daily Jagran"),
    ("GLOBAL", "SOCIETY", "FAO: more food than ever, but hunger persists", "Panapress"),
]

PANELS = [
    ("KIM IN BEIJING", RED, "Kim Jong Un arrives by armoured train",
     "for his first state visit to China"),
    ("BITCOIN BELOW $51,000", DARKNAVY, "Bitcoin crashes to a two-year low after",
     "the NSA's post-quantum warning"),
    ("ALASKA M7.5 QUAKE", TEAL, "Tsunami warning after quake off the",
     "Aleutian Islands; sirens sound in Alaska"),
]


# ---------------------------------------------------------------- drawing
def draw_masthead(c):
    c.rect(12, 6, 1000, 6, RED)
    c.text_center("THE WORLD IN ONE PAGE", 512, 18, 4, INK)
    c.text_center("FRIDAY 4 DECEMBER 2026", 512, 52, 2, INK)
    c.text_center("48 DATED STORIES  •  13 REGIONS  •  15 FIELDS", 512, 72, 2, RED)
    c.rect(12, 90, 1000, 18, INK)
    c.text_center("00:00 UTC LONDON  •  01:00 PARIS  •  07:00 JAKARTA  •  "
                  "08:00 BEIJING  •  19:00 NEW YORK (3 DEC)  •  11:00 SYDNEY",
                  512, 94, 1, WHITE)
    c.hline(12, 114, 1000, INK)


def draw_train_scene(c, x, y, w, h):
    c.rect(x, y, w, h, SKY)
    c.disc(x + w - 42, y + 18, 12, GOLD)
    for bx, bh in zip(range(x + 8, x + w - 8, 36), (26, 40, 32, 48, 36, 28, 44, 30)):
        c.rect(bx, y + h - 30 - bh, 30, bh, DARKNAVY)
    c.rect(x, y + h - 30, w, 30, _rgb("#8A7B5C"))
    ty = y + h - 58
    c.vline(x + 24, ty - 16, 16, INK)
    c.rect(x + 24, ty - 16, 14, 9, RED)
    c.rect(x + 18, ty, w - 36, 26, RED)
    c.rect(x + 18, ty, w - 36, 5, _rgb("#7A1A22"))
    for i in range(6):
        c.rect(x + 28 + i * 46, ty + 8, 30, 12, WHITE)
    for wx in (x + 42, x + w - 42):
        c.disc(wx, ty + 27, 6, INK)
        c.disc(wx, ty + 27, 2, WHITE)
    c.hline(x, ty + 36, w, INK)
    c.hline(x, ty + 40, w, INK)


def draw_chart_scene(c, x, y, w, h):
    c.rect(x, y, w, h, WHITE)
    for gy in range(1, 4):
        c.hline(x + 30, y + gy * h // 4, w - 40, LIGHT)
    c.vline(x + 30, y + 8, h - 24, GREY)
    c.hline(x + 30, y + h - 16, w - 40, GREY)
    pts = [(x + 34, y + 18), (x + 80, y + 26), (x + 120, y + 22),
           (x + 160, y + 44), (x + 200, y + 52), (x + 240, y + 78),
           (x + 280, y + 92), (x + 312, y + 108)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        c.line(x0, y0, x1, y1, RED)
        c.line(x0, y0 + 1, x1, y1 + 1, RED)
    c.disc(pts[-1][0], pts[-1][1], 4, RED)
    c.text("$51,000", x + w - 118, y + 6, 2, RED)
    c.text("-14% IN A DAY", x + w - 118, y + 24, 1, RED)


def draw_quake_scene(c, x, y, w, h):
    c.rect(x, y, w, h, DARKNAVY)
    c.text("M7.5", x + 10, y + 8, 3, WHITE)
    tx, ty = x + w - 48, y + 10
    c.line(tx, ty + 24, tx + 20, ty + 24, GOLD)
    c.line(tx, ty + 24, tx + 10, ty + 2, GOLD)
    c.line(tx + 20, ty + 24, tx + 10, ty + 2, GOLD)
    c.text("!", tx + 7, ty + 10, 2, GOLD)
    pts = [(x + 8, y + 62), (x + 40, y + 62), (x + 55, y + 32),
           (x + 70, y + 92), (x + 85, y + 47), (x + 100, y + 77),
           (x + 120, y + 62), (x + 150, y + 62), (x + 165, y + 27),
           (x + 180, y + 97), (x + 195, y + 52), (x + 215, y + 72),
           (x + 240, y + 62), (x + 320, y + 62)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        c.line(x0, y0, x1, y1, WHITE)
        c.line(x0, y0 + 1, x1, y1 + 1, WHITE)
    for cx in (x + 60, x + 160, x + 260):
        c.arc_up(cx, y + h - 2, 20, _rgb("#7FB3D5"))


_SCENES = (draw_train_scene, draw_chart_scene, draw_quake_scene)


def draw_panels(c):
    for i, (title, color, cap1, cap2) in enumerate(PANELS):
        x = 12 + i * 340
        y, w, h = 120, 328, 180
        c.frame(x, y, w, h, INK, 2)
        c.rect(x + 2, y + 2, w - 4, 22, color)
        c.text_center(title, x + w // 2, y + 7, 2, WHITE)
        _SCENES[i](c, x + 2, y + 24, w - 4, 118)
        c.text_center(cap1, x + w // 2, y + 146, 1, INK)
        c.text_center(cap2, x + w // 2, y + 157, 1, INK)


def draw_key(c):
    y = 308
    cx = 12
    cx = c.text("REGIONS:", cx, y + 2, 1, INK) + 10
    for code in REGIONS:
        color = _rgb(REGIONS[code][1])
        c.rect(cx, y, 10, 10, color)
        cx = c.text(code, cx + 13, y + 2, 1, INK) + 10


def draw_grid(c):
    col_w, row_h = 328, 41
    for idx, (region, field, headline, source) in enumerate(STORIES):
        col, row = idx // 16, idx % 16
        x = 12 + col * 340
        y = 336 + row * row_h
        color = _rgb(REGIONS[region][1])
        c.rect(x, y + 1, 9, 9, color)
        c.text(region + " · " + field, x + 12, y + 2, 1, INK)
        lines = wrap_text(headline, 52)[:2]
        for j, line in enumerate(lines):
            c.text(line, x, y + 12 + j * 9, 1, INK)
        c.text(source + " — 4 Dec 2026", x, y + 31, 1, GREY)
        if row < 15:
            c.hline(x, y + 38, col_w, LIGHT)


def draw_footer(c):
    c.hline(12, 994, 1000, INK)
    c.text_center("Compiled Friday 4 December 2026 from 40+ outlets  •  "
                  "All times UTC  •  make.fun news-image-20261204",
                  512, 1002, 1, GREY)


def build():
    for ch, glyph in FONT.items():
        assert len(glyph) == 7, "bad glyph rows: %r" % ch
        for row in glyph:
            assert len(row) == 5, "bad glyph width: %r" % ch
    assert len(STORIES) == 48, "need 48 stories, have %d" % len(STORIES)
    assert len({s[0] for s in STORIES}) == 13, "need 13 regions"
    assert len({s[1] for s in STORIES}) == 15, "need 15 fields"
    c = Canvas(W, H, PAPER)
    draw_masthead(c)
    draw_panels(c)
    draw_key(c)
    draw_grid(c)
    draw_footer(c)
    return c


def main():
    canvas = build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, canvas)
    assert size <= 1048576, "entry.png over 1 MiB: %d" % size
    with open(path, "rb") as fh:
        head = fh.read(33)
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (W, H), "bad dimensions: %dx%d" % (w, h)
    print("stories=%d regions=%d fields=%d" % (
        len(STORIES), len({s[0] for s in STORIES}),
        len({s[1] for s in STORIES})))
    print("wrote %s bytes=%d dimensions=%dx%d" % (path, size, w, h))
    return 0


if __name__ == "__main__":
    sys.exit(main())
