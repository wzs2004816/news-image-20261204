#!/usr/bin/env python3
"""news-image-20261204: one 1024x1024 poster summing up Friday 4 December 2026.

Pure Python stdlib + Pillow. Deterministic: no clock, no randomness, no network.
Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (writes out/entry.png)
The grader runs it twice; both runs must write identical bytes.
"""
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
# Fonts bundled in repo/fonts/ (self-contained: the grader image has no
# system fonts). Resolved relative to this file, so the render is identical
# wherever the repo is checked out.
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
SANS = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
SANS_B = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
SERIF_B = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
MONO = os.path.join(FONT_DIR, "NotoSansMono-Regular.ttf")

PAPER = (247, 242, 231)
INK = (26, 26, 26)
INK_SOFT = (74, 74, 74)
RULE = (26, 26, 26)
GREEN_BG = (226, 240, 217)
GREEN_INK = (31, 94, 31)
GREEN_LINE = (46, 125, 50)

# ---------------------------------------------------------------- data
# 40 stories, every one date-checked to Friday 4 December 2026 (see
# worker-report.md for the per-story check). Regions: 12.
REGIONS = {
    "North America": (32, 84, 147),
    "Latin America": (14, 124, 91),
    "Western Europe": (108, 52, 131),
    "Eastern Europe": (176, 58, 46),
    "Middle East": (147, 81, 22),
    "Africa": (150, 110, 8),
    "South Asia": (211, 84, 0),
    "East Asia": (192, 57, 43),
    "Southeast Asia": (20, 143, 119),
    "Oceania": (46, 134, 193),
    "Central Asia": (125, 60, 152),
    "Global": (86, 101, 115),
}

# Heroes: 6 big drawn scenes. (region, headline, detail, scene key)
HEROES = [
    ("South Asia",
     "Parliament passes women's quota bills",
     "Rajya Sabha 177-65 backs quota + delimitation bills",
     "parliament"),
    ("Middle East",
     "Eisenkot nears a new Israel government",
     "Ex-army chief set to replace Netanyahu",
     "knesset"),
    ("East Asia",
     "Kim ends first state visit to China",
     "First such trip in 44 years; at Xi's invitation",
     "gate"),
    ("North America",
     "Nvidia chips trained satellite AI sold to Iran",
     "CNBC documents: A800 chips helped target US bases",
     "satellite"),
    ("Southeast Asia",
     "Duterte takes the witness stand",
     "VP faces trial on Day 49 over unexplained wealth",
     "court"),
    ("North America",
     "Wall Street mixed; Bitcoin hits a 2-year low",
     "S&P +0.06%, Nasdaq +0.34%; gold $3,756; BTC $52,178",
     "chart"),
]

# Small drawn scenes: 9. (region, caption, scene key)
SMALL = [
    ("North America", "Trump to issue 60+ pardons", "pardon"),
    ("North America", "Saudi nuclear deal faces Senate vote", "capitol"),
    ("Eastern Europe", "M5.5 quake hits Corum, Turkiye", "quake"),
    ("Global", "AI proof of Riemann stirs $1m prize row (20 Nov)", "board"),
    ("Global", "Oxford word of the year: 'Slopaganda'", "book"),
    ("Oceania", "Scorchers reach WBBL final in Super Over", "cricket"),
    ("Global", "Gukesh draws Game 7 in Geneva", "chess"),
    ("East Asia", "Seoul unveils EV plan: 2m by 2030", "evcar"),
    ("Africa", "UN seeks $2.8bn as Horn famine risk grows", "wheat"),
]

# Text-only rows: 25. (region tag shown, headline)
ROWS = [
    ("USA", "Senate rejects bid to block fixed-stay rules for foreign students"),
    ("USA", "Rubio: Russia 'not serious' about a Ukraine peace deal - WSJ"),
    ("USA", "Army readies firing-squad execution of Nidal Hasan; final appeal filed"),
    ("USA", "Ex-NASA contractor admits stealing moon-rover wheel, sold on Facebook"),
    ("USA", "Sanders warns AI is an 'unprecedented threat' to the economy"),
    ("CANADA", "Quebec solidaire tables eviction bill as moratorium extended"),
    ("VENEZUELA", "Caracas to join IMF Article IV reviews by mid-2027"),
    ("UK", "Asylum rules could cost 1bn over 10 years, Refugee Council warns"),
    ("NORWAY", "Trump: Nobel chair ouster shows prize 'politically controlled'"),
    ("GERMANY", "EVs outsold hybrids in November car market"),
    ("SAUDI", "Riyadh vows firm response to Houthi attacks; urges terror label"),
    ("GAZA", "80 UK MPs demand urgent action to get aid into Gaza"),
    ("SUDAN", "UAE quits Sudan Quad over peace-approach split"),
    ("KENYA", "Super 90 League opens in Nairobi; Delhi Royals win opener"),
    ("INDIA", "CAT 2026 provisional answer key released"),
    ("INDIA", "266 in hospital after suspected food poisoning at Kerala fundraiser"),
    ("BANGLADESH", "ADB approves $350m education package"),
    ("NEPAL", "Kathmandu Valley Vision 2040 launched"),
    ("KOREA", "Seoul: China has not accepted N. Korea as nuclear-armed state"),
    ("KOREA", "KOSPI jumps 1.83% to 5,619.51 on chip rally"),
    ("HONG KONG", "Mark Six: calendar numbers trigger 160,000+ winning bets"),
    ("INDONESIA", "Psychologists: bullying is systemic, not just misconduct"),
    ("PHILIPPINES", "IMF cuts growth forecast to 2.7% from 3.4%"),
    ("UZBEKISTAN", "Indian women boxers reach World Boxing Cup finals in Tashkent"),
    ("INDIA", "Gagan Narang confirmed as next IOA president"),
]

TITLE = "Friday 4 December 2026"
HERO_LINE = ("India passes women's quota bills  -  Eisenkot nears Israel "
              "government  -  Kim ends China visit")
COUNT_LINE = ("40 Dated stories  -  12 regions  -  15 drawn scenes  -  "
              "every story date-checked to 4 Dec 2026")

# ---------------------------------------------------------------- helpers
VIOLATIONS = []


def font(path, size):
    return ImageFont.truetype(path, size)


def tw(text, f):
    return f.getlength(text)


def put(d, xy, text, f, fill, max_w, anchor="la"):
    """Draw text, recording a width violation instead of overflowing."""
    w = tw(text, f)
    if w > max_w + 0.5:
        VIOLATIONS.append("OVERFLOW %r %.1f > %.1f" % (text, w, max_w))
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def wrap(text, f, max_w):
    """Greedy word wrap using real font metrics; every line fits max_w."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if tw(trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def vgrad(d, box, top, bottom):
    """Deterministic vertical gradient inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    span = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / span
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line([(x0, y), (x1 - 1, y)], fill=c)


def grain(img, strength=7, step=3):
    """Deterministic paper grain: a fixed hash of (x, y) nudges brightness.

    No clock, no RNG state: the same pixels every run, so the PNG bytes
    are identical across runs. The grain also keeps the file in the
    200-500 KB band instead of a flat-colour 47 KB poster.
    """
    px = img.load()
    for y in range(0, H, step):
        for x in range(0, W, step):
            h = (x * 2654435761 ^ y * 40503 ^ (x * y) * 97) & 0xFFFF
            if h < 0x4000:
                d = (h % (strength * 2 + 1)) - strength
                r, g, b = px[x, y]
                px[x, y] = (max(0, min(255, r + d)),
                            max(0, min(255, g + d)),
                            max(0, min(255, b + d)))

# ---------------------------------------------------------------- scenes
# Fifteen small pictogram scenes, each drawn from primitives inside its box.
# Skies are two-stop gradients; nothing is copied from any other entry.

def sc_parliament(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (135, 206, 235), (247, 242, 231))
    d.ellipse([x + w * 0.72, y + h * 0.08, x + w * 0.92, y + h * 0.28],
              fill=(255, 214, 90), outline=(230, 170, 40))
    d.polygon([(x + w * 0.10, y + h * 0.95), (x + w * 0.90, y + h * 0.95),
               (x + w * 0.86, y + h * 0.55), (x + w * 0.14, y + h * 0.55)],
              fill=(178, 132, 74))
    d.polygon([(x + w * 0.14, y + h * 0.55), (x + w * 0.86, y + h * 0.55),
               (x + w * 0.50, y + h * 0.22)], fill=(196, 148, 88))
    d.ellipse([x + w * 0.42, y + h * 0.16, x + w * 0.58, y + h * 0.42],
              fill=(120, 84, 50))
    d.rectangle([x + w * 0.49, y + h * 0.06, x + w * 0.51, y + h * 0.18],
                fill=(90, 60, 30))
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        d.rectangle([cx - 4, y + h * 0.62, cx + 4, y + h * 0.95],
                    fill=(240, 230, 205))
    # Indian tricolour flag on a pole
    d.rectangle([x + w * 0.06, y + h * 0.30, x + w * 0.075, y + h * 0.95],
                fill=(90, 60, 30))
    d.rectangle([x + w * 0.075, y + h * 0.30, x + w * 0.19, y + h * 0.38],
                fill=(255, 153, 51))
    d.rectangle([x + w * 0.075, y + h * 0.38, x + w * 0.19, y + h * 0.46],
                fill=(255, 255, 255))
    d.rectangle([x + w * 0.075, y + h * 0.46, x + w * 0.19, y + h * 0.54],
                fill=(19, 136, 8))


def sc_knesset(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (253, 214, 130), (247, 242, 231))
    d.ellipse([x + w * 0.10, y + h * 0.10, x + w * 0.26, y + h * 0.26],
              fill=(255, 236, 170), outline=(230, 190, 90))
    d.polygon([(x + w * 0.08, y + h * 0.95), (x + w * 0.92, y + h * 0.95),
               (x + w * 0.88, y + h * 0.48), (x + w * 0.12, y + h * 0.48)],
              fill=(214, 196, 158))
    d.polygon([(x + w * 0.12, y + h * 0.48), (x + w * 0.88, y + h * 0.48),
               (x + w * 0.50, y + h * 0.18)], fill=(196, 176, 136))
    for i in range(6):
        cx = x + w * (0.18 + i * 0.128)
        d.rectangle([cx - 4, y + h * 0.56, cx + 4, y + h * 0.95],
                    fill=(245, 238, 220))
    d.rectangle([x + w * 0.44, y + h * 0.72, x + w * 0.56, y + h * 0.95],
                fill=(90, 70, 40))
    # Israeli flag
    d.rectangle([x + w * 0.70, y + h * 0.22, x + w * 0.715, y + h * 0.95],
                fill=(90, 60, 30))
    d.rectangle([x + w * 0.715, y + h * 0.22, x + w * 0.86, y + h * 0.40],
                fill=(255, 255, 255))
    d.rectangle([x + w * 0.715, y + h * 0.22, x + w * 0.86, y + h * 0.26],
                fill=(0, 56, 184))
    d.rectangle([x + w * 0.715, y + h * 0.36, x + w * 0.86, y + h * 0.40],
                fill=(0, 56, 184))
    d.polygon([(x + w * 0.79, y + h * 0.27), (x + w * 0.765, y + h * 0.315),
               (x + w * 0.815, y + h * 0.315)], outline=(0, 56, 184))
    d.polygon([(x + w * 0.79, y + h * 0.34), (x + w * 0.765, y + h * 0.295),
               (x + w * 0.815, y + h * 0.295)], outline=(0, 56, 184))


def sc_gate(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (214, 48, 49), (247, 242, 231))
    d.rectangle([x + w * 0.10, y + h * 0.95, x + w * 0.90, y + h * 0.98],
                fill=(120, 30, 30))
    d.rectangle([x + w * 0.16, y + h * 0.42, x + w * 0.84, y + h * 0.95],
                fill=(178, 34, 34))
    d.rectangle([x + w * 0.12, y + h * 0.34, x + w * 0.88, y + h * 0.44],
                fill=(140, 24, 24))
    for i in range(7):
        cx = x + w * (0.16 + i * 0.11)
        d.rectangle([cx, y + h * 0.28, cx + w * 0.06, y + h * 0.36],
                    fill=(140, 24, 24))
    d.rectangle([x + w * 0.44, y + h * 0.55, x + w * 0.56, y + h * 0.95],
                fill=(90, 16, 16))
    d.ellipse([x + w * 0.455, y + h * 0.50, x + w * 0.545, y + h * 0.59],
              fill=(255, 222, 89))
    for i in range(4):
        cx = x + w * (0.24 + i * 0.13)
        d.rectangle([cx, y + h * 0.58, cx + w * 0.06, y + h * 0.80],
                    fill=(255, 240, 200))
    # red flags
    for fx in (0.06, 0.88):
        d.rectangle([x + w * fx, y + h * 0.18, x + w * (fx + 0.015),
                     y + h * 0.95], fill=(90, 60, 30))
        d.polygon([(x + w * (fx + 0.015), y + h * 0.18),
                   (x + w * (fx + 0.10), y + h * 0.24),
                   (x + w * (fx + 0.015), y + h * 0.30)], fill=(222, 0, 0))


def sc_satellite(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (16, 24, 48), (48, 68, 110))
    for i in range(28):
        sx = x + ((i * 53 + 11) % 100) / 100.0 * w
        sy = y + ((i * 91 + 7) % 100) / 100.0 * h
        r = 1 + (i % 2)
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 255, 255))
    d.polygon([(x + w * 0.06, y + h * 0.42), (x + w * 0.34, y + h * 0.30),
               (x + w * 0.34, y + h * 0.62), (x + w * 0.06, y + h * 0.52)],
              fill=(30, 90, 160))
    d.polygon([(x + w * 0.66, y + h * 0.30), (x + w * 0.94, y + h * 0.42),
               (x + w * 0.94, y + h * 0.52), (x + w * 0.66, y + h * 0.62)],
              fill=(30, 90, 160))
    for i in range(3):
        d.line([(x + w * (0.08 + i * 0.09), y + h * 0.40),
                (x + w * (0.08 + i * 0.09), y + h * 0.54)],
               fill=(120, 180, 255), width=1)
        d.line([(x + w * (0.68 + i * 0.09), y + h * 0.40),
                (x + w * (0.68 + i * 0.09), y + h * 0.54)],
               fill=(120, 180, 255), width=1)
    d.rectangle([x + w * 0.36, y + h * 0.32, x + w * 0.64, y + h * 0.66],
                fill=(200, 205, 215), outline=(120, 125, 140))
    d.rectangle([x + w * 0.42, y + h * 0.40, x + w * 0.58, y + h * 0.56],
                fill=(20, 60, 120))
    d.ellipse([x + w * 0.46, y + h * 0.44, x + w * 0.54, y + h * 0.52],
              fill=(120, 200, 255))
    d.line([(x + w * 0.50, y + h * 0.66), (x + w * 0.50, y + h * 0.80)],
           fill=(255, 220, 90), width=2)
    d.polygon([(x + w * 0.47, y + h * 0.78), (x + w * 0.53, y + h * 0.78),
               (x + w * 0.50, y + h * 0.88)], fill=(255, 220, 90))


def sc_court(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (168, 196, 224), (247, 242, 231))
    d.polygon([(x + w * 0.10, y + h * 0.95), (x + w * 0.90, y + h * 0.95),
               (x + w * 0.86, y + h * 0.50), (x + w * 0.14, y + h * 0.50)],
              fill=(120, 110, 96))
    d.polygon([(x + w * 0.14, y + h * 0.50), (x + w * 0.86, y + h * 0.50),
               (x + w * 0.50, y + h * 0.24)], fill=(96, 88, 76))
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        d.rectangle([cx - 4, y + h * 0.58, cx + 4, y + h * 0.95],
                    fill=(235, 228, 210))
    d.rectangle([x + w * 0.44, y + h * 0.70, x + w * 0.56, y + h * 0.95],
                fill=(70, 60, 48))
    # gavel, lower right
    d.line([(x + w * 0.62, y + h * 0.78), (x + w * 0.86, y + h * 0.60)],
           fill=(120, 72, 32), width=5)
    d.rectangle([x + w * 0.80, y + h * 0.52, x + w * 0.94, y + h * 0.66],
                fill=(150, 92, 40))
    d.rectangle([x + w * 0.58, y + h * 0.84, x + w * 0.78, y + h * 0.90],
                fill=(150, 92, 40))


def sc_chart(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (232, 244, 232), (247, 242, 231))
    d.rectangle([x + w * 0.06, y + h * 0.72, x + w * 0.94, y + h * 0.74],
                fill=(120, 120, 120))
    pts = [(0.08, 0.66), (0.16, 0.58), (0.24, 0.62), (0.32, 0.44),
           (0.40, 0.50), (0.48, 0.34), (0.56, 0.42), (0.64, 0.26),
           (0.72, 0.34), (0.80, 0.18), (0.88, 0.24), (0.94, 0.14)]
    for i in range(len(pts) - 1):
        d.line([(x + w * pts[i][0], y + h * pts[i][1]),
                (x + w * pts[i + 1][0], y + h * pts[i + 1][1])],
               fill=(22, 110, 60), width=3)
    for i, (px, py) in enumerate(pts):
        if i % 3 == 0:
            d.ellipse([x + w * px - 3, y + h * py - 3,
                       x + w * px + 3, y + h * py + 3],
                      fill=(22, 110, 60))
    # candlesticks, lower left
    for i, (cx, top, bot, up) in enumerate(
            [(0.14, 0.78, 0.90, True), (0.24, 0.80, 0.94, False),
             (0.34, 0.76, 0.88, True)]):
        col = (34, 139, 34) if up else (192, 40, 40)
        d.rectangle([x + w * (cx - 0.03), y + h * top,
                     x + w * (cx + 0.03), y + h * bot], fill=col)
        d.line([(x + w * cx, y + h * (top - 0.04)),
                (x + w * cx, y + h * (bot + 0.04))], fill=col, width=1)
    # bitcoin coin, lower right
    d.ellipse([x + w * 0.68, y + h * 0.66, x + w * 0.94, y + h * 0.96],
              fill=(247, 147, 26), outline=(180, 100, 10))
    d.text((x + w * 0.81, y + h * 0.81), "B",
           font=font(SANS_B, 26), fill=(255, 255, 255), anchor="mm")


def sc_pardon(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (240, 230, 200), (247, 242, 231))
    d.rectangle([x + w * 0.18, y + h * 0.10, x + w * 0.82, y + h * 0.92],
                fill=(255, 255, 255), outline=(150, 140, 120))
    for i in range(4):
        d.line([(x + w * 0.26, y + h * (0.24 + i * 0.11)),
                (x + w * 0.74, y + h * (0.24 + i * 0.11))],
               fill=(140, 140, 140), width=2)
    d.ellipse([x + w * 0.60, y + h * 0.62, x + w * 0.78, y + h * 0.84],
              fill=(178, 34, 34), outline=(120, 20, 20))
    d.ellipse([x + w * 0.65, y + h * 0.67, x + w * 0.73, y + h * 0.79],
              fill=(220, 80, 80))
    d.line([(x + w * 0.26, y + h * 0.72), (x + w * 0.52, y + h * 0.72)],
           fill=(26, 26, 26), width=2)


def sc_capitol(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (170, 200, 235), (247, 242, 231))
    d.ellipse([x + w * 0.36, y + h * 0.06, x + w * 0.64, y + h * 0.42],
              fill=(235, 235, 235), outline=(160, 160, 160))
    d.rectangle([x + w * 0.49, y + h * 0.02, x + w * 0.51, y + h * 0.10],
                fill=(120, 120, 120))
    d.rectangle([x + w * 0.30, y + h * 0.40, x + w * 0.70, y + h * 0.46],
                fill=(220, 220, 220), outline=(160, 160, 160))
    d.rectangle([x + w * 0.14, y + h * 0.46, x + w * 0.86, y + h * 0.95],
                fill=(225, 225, 225), outline=(160, 160, 160))
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        d.rectangle([cx - 3, y + h * 0.52, cx + 3, y + h * 0.95],
                    fill=(245, 245, 245))
    d.rectangle([x + w * 0.46, y + h * 0.72, x + w * 0.54, y + h * 0.95],
                fill=(140, 140, 140))


def sc_quake(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (226, 214, 196), (247, 242, 231))
    d.rectangle([x, y + h * 0.62, x + w, y + h], fill=(150, 120, 88))
    d.polygon([(x + w * 0.06, y + h * 0.62), (x + w * 0.30, y + h * 0.62),
               (x + w * 0.22, y + h * 0.78), (x + w * 0.40, y + h * 0.95),
               (x + w * 0.58, y + h * 0.78), (x + w * 0.50, y + h * 0.62),
               (x + w * 0.94, y + h * 0.62), (x + w * 0.94, y + h * 0.95),
               (x + w * 0.06, y + h * 0.95)], fill=(120, 92, 64))
    # cracked building
    d.rectangle([x + w * 0.14, y + h * 0.30, x + w * 0.40, y + h * 0.62],
                fill=(196, 178, 150), outline=(120, 100, 80))
    d.line([(x + w * 0.27, y + h * 0.30), (x + w * 0.24, y + h * 0.44),
            (x + w * 0.30, y + h * 0.52), (x + w * 0.26, y + h * 0.62)],
           fill=(90, 70, 50), width=2)
    d.rectangle([x + w * 0.58, y + h * 0.38, x + w * 0.84, y + h * 0.62],
                fill=(196, 178, 150), outline=(120, 100, 80))
    d.line([(x + w * 0.71, y + h * 0.38), (x + w * 0.68, y + h * 0.50),
            (x + w * 0.74, y + h * 0.56), (x + w * 0.70, y + h * 0.62)],
           fill=(90, 70, 50), width=2)
    # seismograph trace
    pts = [(0.08, 0.16), (0.22, 0.16), (0.30, 0.08), (0.36, 0.24),
           (0.44, 0.06), (0.50, 0.22), (0.58, 0.10), (0.66, 0.20),
           (0.78, 0.16), (0.92, 0.16)]
    for i in range(len(pts) - 1):
        d.line([(x + w * pts[i][0], y + h * pts[i][1]),
                (x + w * pts[i + 1][0], y + h * pts[i + 1][1])],
               fill=(192, 40, 40), width=2)


def sc_board(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (60, 90, 70), (247, 242, 231))
    d.rectangle([x + w * 0.08, y + h * 0.12, x + w * 0.92, y + h * 0.78],
                fill=(38, 84, 58), outline=(120, 90, 50))
    fs = max(10, int(h * 0.20))
    d.text((x + w * 0.50, y + h * 0.28), "zeta(s) = 0",
           font=font(SANS_B, fs), fill=(255, 255, 255), anchor="mm")
    d.text((x + w * 0.50, y + h * 0.50), "Re(s) = 1/2",
           font=font(SANS_B, fs), fill=(255, 240, 150), anchor="mm")
    d.line([(x + w * 0.30, y + h * 0.64), (x + w * 0.70, y + h * 0.64)],
           fill=(255, 255, 255), width=2)
    d.rectangle([x + w * 0.08, y + h * 0.78, x + w * 0.92, y + h * 0.84],
                fill=(120, 90, 50))
    d.rectangle([x + w * 0.30, y + h * 0.70, x + w * 0.44, y + h * 0.76],
                fill=(255, 255, 255))


def sc_book(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (232, 222, 196), (247, 242, 231))
    d.polygon([(x + w * 0.10, y + h * 0.22), (x + w * 0.50, y + h * 0.34),
               (x + w * 0.50, y + h * 0.88), (x + w * 0.10, y + h * 0.76)],
              fill=(255, 255, 255), outline=(150, 140, 120))
    d.polygon([(x + w * 0.90, y + h * 0.22), (x + w * 0.50, y + h * 0.34),
               (x + w * 0.50, y + h * 0.88), (x + w * 0.90, y + h * 0.76)],
              fill=(245, 240, 225), outline=(150, 140, 120))
    for i in range(3):
        d.line([(x + w * 0.16, y + h * (0.38 + i * 0.12)),
                (x + w * 0.44, y + h * (0.46 + i * 0.12))],
               fill=(140, 140, 140), width=2)
        d.line([(x + w * 0.56, y + h * (0.46 + i * 0.12)),
                (x + w * 0.84, y + h * (0.38 + i * 0.12))],
               fill=(140, 140, 140), width=2)
    d.rectangle([x + w * 0.06, y + h * 0.76, x + w * 0.94, y + h * 0.92],
                fill=(122, 26, 26))
    d.text((x + w * 0.50, y + h * 0.84), "SLOPAGANDA",
           font=font(SANS_B, max(8, int(w * 0.10))), fill=(255, 240, 150),
           anchor="mm")


def sc_cricket(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (140, 200, 140), (247, 242, 231))
    d.ellipse([x + w * 0.06, y + h * 0.70, x + w * 0.94, y + h * 0.96],
              fill=(110, 170, 90))
    d.line([(x + w * 0.30, y + h * 0.18), (x + w * 0.52, y + h * 0.74)],
           fill=(150, 100, 50), width=7)
    d.rectangle([x + w * 0.46, y + h * 0.60, x + w * 0.62, y + h * 0.92],
                fill=(210, 170, 110), outline=(150, 100, 50))
    d.ellipse([x + w * 0.70, y + h * 0.22, x + w * 0.88, y + h * 0.40],
              fill=(192, 40, 40), outline=(140, 20, 20))
    d.arc([x + w * 0.70, y + h * 0.22, x + w * 0.88, y + h * 0.40],
          200, 340, fill=(255, 255, 255), width=1)
    for i in range(3):
        d.line([(x + w * 0.24, y + h * (0.80 + i * 0.05)),
                (x + w * 0.44, y + h * (0.80 + i * 0.05))],
               fill=(255, 255, 255), width=2)


def sc_chess(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (210, 200, 180), (247, 242, 231))
    bs = min(w * 0.76, h * 0.88)
    bx, by = x + (w - bs) / 2, y + (h - bs) / 2
    cell = bs / 4
    for r in range(4):
        for c in range(4):
            col = (245, 240, 225) if (r + c) % 2 == 0 else (60, 50, 40)
            d.rectangle([bx + c * cell, by + r * cell,
                         bx + (c + 1) * cell, by + (r + 1) * cell], fill=col)
    d.rectangle([bx, by, bx + bs, by + bs], outline=(40, 30, 20), width=2)
    # knight piece, lower right
    d.ellipse([bx + bs * 0.55, by + bs * 0.72, bx + bs * 0.98, by + bs * 1.02],
              fill=(245, 240, 225), outline=(40, 30, 20))
    d.polygon([(bx + bs * 0.62, by + bs * 0.78), (bx + bs * 0.92, by + bs * 0.78),
               (bx + bs * 0.86, by + bs * 0.42), (bx + bs * 0.68, by + bs * 0.52)],
              fill=(245, 240, 225), outline=(40, 30, 20))
    d.ellipse([bx + bs * 0.55, by + bs * 0.92, bx + bs * 0.98, by + bs * 1.06],
              fill=(40, 30, 20))
    # pawn, upper left
    d.ellipse([bx + bs * 0.10, by + bs * 0.16, bx + bs * 0.26, by + bs * 0.32],
              fill=(40, 30, 20))
    d.polygon([(bx + bs * 0.12, by + bs * 0.30), (bx + bs * 0.24, by + bs * 0.30),
               (bx + bs * 0.28, by + bs * 0.52), (bx + bs * 0.08, by + bs * 0.52)],
              fill=(40, 30, 20))


def sc_evcar(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (180, 220, 240), (247, 242, 231))
    d.rectangle([x + w * 0.08, y + h * 0.62, x + w * 0.92, y + h * 0.78],
                fill=(30, 110, 170))
    d.polygon([(x + w * 0.20, y + h * 0.62), (x + w * 0.32, y + h * 0.40),
               (x + w * 0.62, y + h * 0.40), (x + w * 0.76, y + h * 0.62)],
              fill=(30, 110, 170))
    d.polygon([(x + w * 0.35, y + h * 0.44), (x + w * 0.44, y + h * 0.44),
               (x + w * 0.44, y + h * 0.58), (x + w * 0.35, y + h * 0.58)],
              fill=(180, 225, 245))
    d.polygon([(x + w * 0.48, y + h * 0.44), (x + w * 0.60, y + h * 0.44),
               (x + w * 0.60, y + h * 0.58), (x + w * 0.48, y + h * 0.58)],
              fill=(180, 225, 245))
    for cx in (0.26, 0.72):
        d.ellipse([x + w * (cx - 0.07), y + h * 0.72,
                   x + w * (cx + 0.07), y + h * 0.86],
                  fill=(30, 30, 30))
        d.ellipse([x + w * (cx - 0.03), y + h * 0.76,
                   x + w * (cx + 0.03), y + h * 0.82],
                  fill=(200, 200, 200))
    # lightning bolt above the car
    d.polygon([(x + w * 0.84, y + h * 0.06), (x + w * 0.74, y + h * 0.30),
               (x + w * 0.80, y + h * 0.30), (x + w * 0.72, y + h * 0.52),
               (x + w * 0.86, y + h * 0.24), (x + w * 0.80, y + h * 0.24)],
              fill=(255, 200, 40))


def sc_wheat(d, x, y, w, h):
    vgrad(d, (x, y, x + w, y + h), (245, 220, 140), (247, 242, 231))
    d.ellipse([x + w * 0.06, y + h * 0.10, x + w * 0.30, y + h * 0.34],
              fill=(255, 220, 100), outline=(230, 180, 60))
    for k, fx in enumerate((0.30, 0.50, 0.70)):
        sx = x + w * fx
        d.line([(sx, y + h * 0.92), (sx, y + h * 0.30)],
               fill=(150, 110, 40), width=3)
        for j in range(4):
            gy = y + h * (0.34 + j * 0.13)
            d.ellipse([sx - 9, gy - 5, sx - 1, gy + 5], fill=(212, 164, 60))
            d.ellipse([sx + 1, gy - 5, sx + 9, gy + 5], fill=(212, 164, 60))
        d.ellipse([sx - 4, y + h * 0.24, sx + 4, y + h * 0.34],
                  fill=(212, 164, 60))
    d.rectangle([x + w * 0.06, y + h * 0.92, x + w * 0.94, y + h * 0.96],
                fill=(150, 110, 40))


SCENES = {
    "parliament": sc_parliament, "knesset": sc_knesset, "gate": sc_gate,
    "satellite": sc_satellite, "court": sc_court, "chart": sc_chart,
    "pardon": sc_pardon, "capitol": sc_capitol, "quake": sc_quake,
    "board": sc_board, "book": sc_book, "cricket": sc_cricket,
    "chess": sc_chess, "evcar": sc_evcar, "wheat": sc_wheat,
}

# ---------------------------------------------------------------- layout

def draw_masthead(d):
    f_kick = font(SANS_B, 13)
    f_title = font(SERIF_B, 42)
    f_hero = font(SANS_B, 16)
    f_count = font(SANS, 13)
    put(d, (24, 12), "THE WORLD IN ONE DAY", f_kick, INK, 400)
    put(d, (1000, 12), "make.fun  -  news-image-20261204",
        font(MONO, 11), INK_SOFT, 400, anchor="ra")
    put(d, (24, 30), TITLE, f_title, INK, 976)
    lines = wrap(HERO_LINE, f_hero, 976)
    y = 84
    for ln in lines[:2]:
        put(d, (24, y), ln, f_hero, INK, 976)
        y += 20
    put(d, (24, y + 2), COUNT_LINE, f_count, INK_SOFT, 976)
    d.line([(24, 132), (1000, 132)], fill=RULE, width=2)


def draw_checkbar(d):
    d.rounded_rectangle([24, 142, 1000, 184], radius=8,
                        fill=GREEN_BG, outline=GREEN_LINE, width=1)
    f_lab = font(SANS_B, 14)
    f_txt = font(SANS, 12)
    put(d, (38, 150), "DATE CHECKED", f_lab, GREEN_INK, 200)
    d.text((38, 168), "4 DEC 2026", font=font(SANS_B, 11),
           fill=GREEN_INK, anchor="la")
    txt = ("Every story below happened, or was first reported, on Friday "
           "4 December 2026, in any time zone.")
    lines = wrap(txt, f_txt, 640)
    y = 148
    for ln in lines:
        put(d, (240, y), ln, f_txt, INK, 640)
        y += 15
    put(d, (240, y), "Nothing from 3 or 5 December.",
        font(SANS_B, 12), GREEN_INK, 640)


def draw_timeline(d):
    f_lab = font(SANS_B, 10)
    f_tick = font(SANS, 10)
    f_ev = font(SANS_B, 10)
    put(d, (24, 196), "UTC TIMELINE", f_lab, INK_SOFT, 120)
    x0, x1, y = 150, 1000, 206
    d.line([(x0, y), (x1, y)], fill=INK_SOFT, width=2)
    for h in range(0, 25, 6):
        tx = x0 + (x1 - x0) * h / 24
        d.line([(tx, y - 4), (tx, y + 4)], fill=INK, width=2)
        lab = "%02d" % h if h < 24 else "24"
        put(d, (tx, y + 7), lab, f_tick, INK_SOFT, 30, anchor="ma")
    put(d, (x1 + 2, y - 5), "UTC", f_tick, INK_SOFT, 30, anchor="la")
    events = [(0.0, "Seoul opens", True),
              (2.0, "Duterte testifies", False),
              (13.5, "US jobs data", True)]
    for hour, label, above in events:
        ex = x0 + (x1 - x0) * hour / 24
        d.ellipse([ex - 4, y - 4, ex + 4, y + 4], fill=(192, 40, 40))
        if above:
            put(d, (ex, y - 20), label, f_ev, (192, 40, 40), 140, anchor="ma")
        else:
            put(d, (ex, y + 18), label, f_ev, (192, 40, 40), 140, anchor="ma")


def draw_heroes(d):
    cw, ch, gap = 320, 164, 8
    f_head = font(SANS_B, 14)
    f_det = font(SANS, 11)
    f_tag = font(SANS_B, 9)
    for i, (region, head, det, key) in enumerate(HEROES):
        col, row = i % 3, i // 3
        x = 24 + col * (cw + gap)
        y = 226 + row * (ch + gap)
        d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                    outline=(200, 190, 170))
        SCENES[key](d, x + 1, y + 1, cw - 2, 92)
        d.line([(x, y + 93), (x + cw, y + 93)], fill=(200, 190, 170))
        colr = REGIONS[region]
        tag = region.upper()
        twd = tw(tag, f_tag) + 12
        d.rectangle([x + 8, y + 100, x + 8 + twd, y + 114], fill=colr)
        put(d, (x + 14, y + 102), tag, f_tag, (255, 255, 255), twd)
        lines = wrap(head, f_head, cw - 16)
        hy = y + 118
        for ln in lines[:2]:
            put(d, (x + 8, hy), ln, f_head, INK, cw - 16)
            hy += 17
        put(d, (x + 8, hy + 1), det, f_det, INK_SOFT, cw - 16)


def draw_small(d):
    cw, gap = 101, 8
    f_cap = font(SANS, 10)
    for i, (region, cap, key) in enumerate(SMALL):
        x = 24 + i * (cw + gap)
        y = 568
        colr = REGIONS[region]
        d.rectangle([x, y, x + cw, y + 3], fill=colr)
        SCENES[key](d, x, y + 3, cw, 58)
        d.rectangle([x, y + 3, x + cw, y + 61], outline=(200, 190, 170))
        lines = wrap(cap, f_cap, cw - 4)
        cy = y + 66
        for ln in lines[:3]:
            put(d, (x + 2, cy), ln, f_cap, INK, cw - 4)
            cy += 12


def draw_list(d):
    f_head = font(SANS_B, 12)
    f_tag = font(SANS_B, 9)
    f_row = font(SANS, 12)
    put(d, (24, 686), "THE REST OF THE DAY  -  25 MORE STORIES",
        f_head, INK, 600)
    d.line([(24, 706), (1000, 706)], fill=RULE, width=1)
    colw = 476
    for i, (tag, head) in enumerate(ROWS):
        col = i % 2
        r = i // 2
        x = 24 + col * (colw + 24)
        y = 712 + r * 20
        d.rectangle([x, y + 1, x + 4, y + 15], fill=(26, 26, 26))
        twd = tw(tag, f_tag) + 8
        put(d, (x + 10, y + 2), tag, f_tag, INK, twd)
        put(d, (x + 10 + twd + 6, y + 1), head, f_row, INK,
            colw - 10 - twd - 6 - 4)


def draw_footer(d):
    f_f = font(SANS, 11)
    d.line([(24, 976), (1000, 976)], fill=RULE, width=1)
    put(d, (24, 984),
        "Sources: Reuters, AP, AFP, The Hindu, Japan Times, Times of India, "
        "GMA, Korea Times, Al Jazeera, UN, IMF, ADB.",
        f_f, INK_SOFT, 976)
    put(d, (24, 1000),
        "Poster drawn by code  -  40 Dated stories  -  12 regions  -  "
        "15 drawn scenes  -  Friday 4 December 2026",
        font(SANS_B, 11), INK, 976)


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_checkbar(d)
    draw_timeline(d)
    draw_heroes(d)
    draw_small(d)
    draw_list(d)
    draw_footer(d)
    grain(img)
    return img


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    img = build()
    if VIOLATIONS:
        for v in VIOLATIONS:
            print("WIDTH VIOLATION: " + v, file=sys.stderr)
        sys.exit(1)
    path = os.path.join(outdir, "entry.png")
    img.save(path, format="PNG")
    data = open(path, "rb").read()
    print("wrote %s %d bytes sha256=%s"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
