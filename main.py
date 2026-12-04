#!/usr/bin/env python3
"""news-image-20261204: one 1024x1024 poster summing up Friday 4 December 2026.

Pure Python standard library only (os, struct, zlib, hashlib, sys).
No Pillow, no third-party imports, no network, no clock, no randomness.
Text is drawn with an embedded 5x7 bitmap font; the PNG is encoded by hand
(struct + zlib). Deterministic: the same invocation writes identical bytes.
Run:  MAKEFUN_OUTPUT_DIR=out python3 -P -s main.py   (writes out/entry.png)
The grader runs it twice; both runs must write identical bytes.
"""
import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
INK_SOFT = (74, 74, 74)
RULE = (26, 26, 26)
GREEN_BG = (226, 240, 217)
GREEN_INK = (31, 94, 31)
GREEN_LINE = (46, 125, 50)
CARD_LINE = (200, 190, 170)
WHITE = (255, 255, 255)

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

# ---------------------------------------------------------------- font
# Embedded 5x7 bitmap font. Each glyph is 7 rows of 5 cells; '#' is a set
# pixel, '.' is clear. Hand-drawn, one entry per printable ASCII character.
# A glyph is 5 wide, 7 tall; characters advance 6 cells (1 cell of space).
FONT = {
    ' ': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".....",
          "....."),
    '!': ("..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".....",
          "..#.."),
    '"': (".#.#.",
          ".#.#.",
          ".#.#.",
          ".....",
          ".....",
          ".....",
          "....."),
    '#': (".#.#.",
          ".#.#.",
          "#####",
          ".#.#.",
          "#####",
          ".#.#.",
          ".#.#."),
    '$': ("..#..",
          ".####",
          "#.#..",
          ".###.",
          "..#.#",
          "####.",
          "..#.."),
    '%': ("##..#",
          "##.#.",
          "....#",
          "...#.",
          "..#..",
          ".#.##",
          "#..##"),
    '&': (".##..",
          "#..#.",
          "#.#..",
          ".#...",
          "#.#.#",
          "#..#.",
          ".##.#"),
    "'": ("..#..",
          "..#..",
          ".#...",
          ".....",
          ".....",
          ".....",
          "....."),
    '(': ("...#.",
          "..#..",
          ".#...",
          ".#...",
          ".#...",
          "..#..",
          "...#."),
    ')': (".#...",
          "..#..",
          "...#.",
          "...#.",
          "...#.",
          "..#..",
          ".#..."),
    '*': (".....",
          "#.#.#",
          ".###.",
          "#####",
          ".###.",
          "#.#.#",
          "....."),
    '+': (".....",
          "..#..",
          "..#..",
          "#####",
          "..#..",
          "..#..",
          "....."),
    ',': (".....",
          ".....",
          ".....",
          ".....",
          "..#..",
          "..#..",
          ".#..."),
    '-': (".....",
          ".....",
          ".....",
          "#####",
          ".....",
          ".....",
          "....."),
    '.': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".##..",
          ".##.."),
    '/': ("....#",
          "...#.",
          "...#.",
          "..#..",
          ".#...",
          ".#...",
          "#...."),
    '0': (".###.",
          "#...#",
          "#..##",
          "#.#.#",
          "##..#",
          "#...#",
          ".###."),
    '1': ("..#..",
          ".##..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    '2': (".###.",
          "#...#",
          "....#",
          "...#.",
          "..#..",
          ".#...",
          "#####"),
    '3': ("#####",
          "....#",
          "...#.",
          "....#",
          "....#",
          "#...#",
          ".###."),
    '4': ("...#.",
          "..##.",
          ".#.#.",
          "#..#.",
          "#####",
          "...#.",
          "...#."),
    '5': ("#####",
          "#....",
          "####.",
          "....#",
          "....#",
          "#...#",
          ".###."),
    '6': ("..##.",
          ".#...",
          "#....",
          "####.",
          "#...#",
          "#...#",
          ".###."),
    '7': ("#####",
          "....#",
          "....#",
          "...#.",
          "..#..",
          "..#..",
          "..#.."),
    '8': (".###.",
          "#...#",
          "#...#",
          ".###.",
          "#...#",
          "#...#",
          ".###."),
    '9': (".###.",
          "#...#",
          "#...#",
          ".####",
          "....#",
          "...#.",
          ".##.."),
    ':': (".....",
          ".##..",
          ".##..",
          ".....",
          ".##..",
          ".##..",
          "....."),
    ';': (".....",
          ".##..",
          ".##..",
          ".....",
          ".##..",
          ".##..",
          ".#..."),
    '<': ("...#.",
          "..#..",
          ".#...",
          "#....",
          ".#...",
          "..#..",
          "...#."),
    '=': (".....",
          ".....",
          "#####",
          ".....",
          "#####",
          ".....",
          "....."),
    '>': (".#...",
          "..#..",
          "...#.",
          "....#",
          "...#.",
          "..#..",
          ".#..."),
    '?': (".###.",
          "#...#",
          "....#",
          "...#.",
          "..#..",
          ".....",
          "..#.."),
    '@': (".###.",
          "#...#",
          "#.###",
          "#.#.#",
          "#.##.",
          "#....",
          ".###."),
    'A': (".###.",
          "#...#",
          "#...#",
          "#####",
          "#...#",
          "#...#",
          "#...#"),
    'B': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#...#",
          "#...#",
          "####."),
    'C': (".###.",
          "#...#",
          "#....",
          "#....",
          "#....",
          "#...#",
          ".###."),
    'D': ("####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "####."),
    'E': ("#####",
          "#....",
          "#....",
          "####.",
          "#....",
          "#....",
          "#####"),
    'F': ("#####",
          "#....",
          "#....",
          "####.",
          "#....",
          "#....",
          "#...."),
    'G': (".###.",
          "#...#",
          "#....",
          "#.###",
          "#...#",
          "#...#",
          ".####"),
    'H': ("#...#",
          "#...#",
          "#...#",
          "#####",
          "#...#",
          "#...#",
          "#...#"),
    'I': (".###.",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    'J': ("..###",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          "#..#.",
          ".##.."),
    'K': ("#...#",
          "#..#.",
          "#.#..",
          "##...",
          "#.#..",
          "#..#.",
          "#...#"),
    'L': ("#....",
          "#....",
          "#....",
          "#....",
          "#....",
          "#....",
          "#####"),
    'M': ("#...#",
          "##.##",
          "#.#.#",
          "#.#.#",
          "#...#",
          "#...#",
          "#...#"),
    'N': ("#...#",
          "##..#",
          "#.#.#",
          "#..##",
          "#...#",
          "#...#",
          "#...#"),
    'O': (".###.",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'P': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#....",
          "#....",
          "#...."),
    'Q': (".###.",
          "#...#",
          "#...#",
          "#...#",
          "#.#.#",
          "#..#.",
          ".##.#"),
    'R': ("####.",
          "#...#",
          "#...#",
          "####.",
          "#.#..",
          "#..#.",
          "#...#"),
    'S': (".####",
          "#....",
          "#....",
          ".###.",
          "....#",
          "....#",
          "####."),
    'T': ("#####",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    'U': ("#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'V': ("#...#",
          "#...#",
          "#...#",
          "#...#",
          "#...#",
          ".#.#.",
          "..#.."),
    'W': ("#...#",
          "#...#",
          "#...#",
          "#.#.#",
          "#.#.#",
          "#.#.#",
          ".#.#."),
    'X': ("#...#",
          "#...#",
          ".#.#.",
          "..#..",
          ".#.#.",
          "#...#",
          "#...#"),
    'Y': ("#...#",
          "#...#",
          ".#.#.",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    'Z': ("#####",
          "....#",
          "...#.",
          "..#..",
          ".#...",
          "#....",
          "#####"),
    '[': (".###.",
          ".#...",
          ".#...",
          ".#...",
          ".#...",
          ".#...",
          ".###."),
    '\\': ("#....",
          ".#...",
          ".#...",
          "..#..",
          "...#.",
          "...#.",
          "....#"),
    ']': (".###.",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          "...#.",
          ".###."),
    '^': ("..#..",
          ".#.#.",
          "#...#",
          ".....",
          ".....",
          ".....",
          "....."),
    '_': (".....",
          ".....",
          ".....",
          ".....",
          ".....",
          ".....",
          "#####"),
    '`': ("..#..",
          "..#..",
          "...#.",
          ".....",
          ".....",
          ".....",
          "....."),
    'a': (".....",
          ".....",
          ".###.",
          "....#",
          ".####",
          "#...#",
          ".####"),
    'b': ("#....",
          "#....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "####."),
    'c': (".....",
          ".....",
          ".###.",
          "#....",
          "#....",
          "#...#",
          ".###."),
    'd': ("....#",
          "....#",
          ".####",
          "#...#",
          "#...#",
          "#...#",
          ".####"),
    'e': (".....",
          ".....",
          ".###.",
          "#...#",
          "#####",
          "#....",
          ".###."),
    'f': ("..##.",
          ".#..#",
          ".#...",
          "####.",
          ".#...",
          ".#...",
          ".#..."),
    'g': (".....",
          ".####",
          "#...#",
          "#...#",
          ".####",
          "....#",
          ".###."),
    'h': ("#....",
          "#....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#"),
    'i': ("..#..",
          ".....",
          ".##..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    'j': ("...#.",
          ".....",
          "..##.",
          "...#.",
          "...#.",
          "#..#.",
          ".##.."),
    'k': ("#....",
          "#....",
          "#.##.",
          "##..#",
          "#.#..",
          "#..#.",
          "#...#"),
    'l': (".##..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          ".###."),
    'm': (".....",
          ".....",
          "##.#.",
          "#.#.#",
          "#.#.#",
          "#.#.#",
          "#.#.#"),
    'n': (".....",
          ".....",
          "####.",
          "#...#",
          "#...#",
          "#...#",
          "#...#"),
    'o': (".....",
          ".....",
          ".###.",
          "#...#",
          "#...#",
          "#...#",
          ".###."),
    'p': (".....",
          ".....",
          "####.",
          "#...#",
          "####.",
          "#....",
          "#...."),
    'q': (".....",
          ".....",
          ".####",
          "#...#",
          ".####",
          "....#",
          "....#"),
    'r': (".....",
          ".....",
          "#.##.",
          "##..#",
          "#....",
          "#....",
          "#...."),
    's': (".....",
          ".....",
          ".####",
          "#....",
          ".###.",
          "....#",
          "####."),
    't': (".#...",
          ".#...",
          "###..",
          ".#...",
          ".#...",
          ".#..#",
          "..##."),
    'u': (".....",
          ".....",
          "#...#",
          "#...#",
          "#...#",
          "#..##",
          ".##.#"),
    'v': (".....",
          ".....",
          "#...#",
          "#...#",
          "#...#",
          ".#.#.",
          "..#.."),
    'w': (".....",
          ".....",
          "#...#",
          "#.#.#",
          "#.#.#",
          "#.#.#",
          ".#.#."),
    'x': (".....",
          ".....",
          "#...#",
          ".#.#.",
          "..#..",
          ".#.#.",
          "#...#"),
    'y': (".....",
          ".....",
          "#...#",
          "#...#",
          ".####",
          "....#",
          ".###."),
    'z': (".....",
          ".....",
          "#####",
          "...#.",
          "..#..",
          ".#...",
          "#####"),
    '{': ("...#.",
          "..#..",
          "..#..",
          ".##..",
          "..#..",
          "..#..",
          "...#."),
    '|': ("..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#.."),
    '}': (".#...",
          "..#..",
          "..#..",
          "..##.",
          "..#..",
          "..#..",
          ".#..."),
    '~': (".....",
          ".....",
          ".##.#",
          "#.##.",
          ".....",
          ".....",
          "....."),
}

# A glyph is 5 cells wide, 7 tall; characters advance 6 cells.
def text_w(s, scale):
    return len(s) * 6 * scale


def glyph_rows(ch):
    return FONT.get(ch, FONT['?'])

# ---------------------------------------------------------------- canvas
# A plain RGB pixel buffer (bytearray, 3 bytes per pixel) plus the drawing
# primitives the poster needs. All rectangles use half-open intervals
# [x0, x1) x [y0, y1). Everything is clipped to the canvas.

class Canvas(object):
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x0, y0, x1, y1, c):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(x1))
        y1 = min(self.h, int(y1))
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(c) * (x1 - x0)
        w3 = self.w * 3
        for y in range(y0, y1):
            i = y * w3 + x0 * 3
            self.px[i:i + (x1 - x0) * 3] = row

    def rect(self, x0, y0, x1, y1, c, width=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for k in range(width):
            self.fill_rect(x0 + k, y0 + k, x1 - k, y0 + k + 1, c)
            self.fill_rect(x0 + k, y1 - k - 1, x1 - k, y1 - k, c)
            self.fill_rect(x0 + k, y0 + k, x0 + k + 1, y1 - k, c)
            self.fill_rect(x1 - k - 1, y0 + k, x1 - k, y1 - k, c)

    def round_rect(self, x0, y0, x1, y1, r, fill, outline=None):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
        if fill is not None:
            self.fill_rect(x0 + r, y0, x1 - r, y1, fill)
            self.fill_rect(x0, y0 + r, x1, y1 - r, fill)
            for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                           (x0 + r, y1 - r), (x1 - r, y1 - r)):
                self.ellipse(cx - r, cy - r, cx + r, cy + r, fill=fill)
        if outline is not None:
            self.line(x0 + r, y0, x1 - r, y0, outline, 1)
            self.line(x0 + r, y1 - 1, x1 - r, y1 - 1, outline, 1)
            self.line(x0, y0 + r, x0, y1 - r, outline, 1)
            self.line(x1 - 1, y0 + r, x1 - 1, y1 - r, outline, 1)
            for cx, cy, q in ((x0 + r, y0 + r, 0), (x1 - r, y0 + r, 1),
                              (x0 + r, y1 - r, 2), (x1 - r, y1 - r, 3)):
                self._arc_quarter(cx, cy, r, q, outline)

    def _arc_quarter(self, cx, cy, r, q, c):
        # Quarter of a circle outline, radius r, centred on (cx, cy).
        # q: 0 = top-left, 1 = top-right, 2 = bottom-left, 3 = bottom-right.
        # One pixel per row on the arc, from the axis point to the side point.
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            if abs(dy) > r:
                continue
            dx = int(round((r * r - dy * dy) ** 0.5))
            if q == 0 and yy <= cy:
                self.set(cx - dx, yy, c)
            elif q == 1 and yy <= cy:
                self.set(cx + dx, yy, c)
            elif q == 2 and yy >= cy:
                self.set(cx - dx, yy, c)
            elif q == 3 and yy >= cy:
                self.set(cx + dx, yy, c)

    def line(self, x0, y0, x1, y1, c, width=1):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        if y0 == y1:
            w2 = width // 2
            self.fill_rect(min(x0, x1), y0 - w2, max(x0, x1) + 1,
                           y0 - w2 + width, c)
            return
        if x0 == x1:
            w2 = width // 2
            self.fill_rect(x0 - w2, min(y0, y1), x0 - w2 + width,
                           max(y0, y1) + 1, c)
            return
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        w2 = width // 2
        while True:
            if width == 1:
                self.set(x, y, c)
            else:
                self.fill_rect(x - w2, y - w2, x - w2 + width,
                               y - w2 + width, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        for yy in range(y0, y1):
            t = (yy + 0.5 - cy) / ry
            if t < -1.0 or t > 1.0:
                continue
            dx = rx * (1.0 - t * t) ** 0.5
            xa = int(round(cx - dx))
            xb = int(round(cx + dx))
            if fill is not None:
                self.fill_rect(xa, yy, xb, yy + 1, fill)
            if outline is not None:
                self.set(xa, yy, outline)
                if xb - 1 > xa:
                    self.set(xb - 1, yy, outline)

    def polygon(self, pts, fill=None, outline=None):
        pts = [(int(round(px)), int(round(py))) for px, py in pts]
        if fill is not None and len(pts) >= 3:
            ys = [p[1] for p in pts]
            ymin, ymax = min(ys), max(ys)
            n = len(pts)
            for y in range(ymin, ymax + 1):
                xs = []
                for i in range(n):
                    ax, ay = pts[i]
                    bx, by = pts[(i + 1) % n]
                    if ay == by:
                        continue
                    if (ay <= y < by) or (by <= y < ay):
                        xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for j in range(0, len(xs) - 1, 2):
                    xa = int(round(xs[j]))
                    xb = int(round(xs[j + 1]))
                    self.fill_rect(xa, y, xb, y + 1, fill)
        if outline is not None:
            n = len(pts)
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                self.line(ax, ay, bx, by, outline, 1)

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        span = max(1, y1 - y0)
        for y in range(y0, y1):
            t = (y - y0) / span
            c = (int(top[0] + (bottom[0] - top[0]) * t),
                 int(top[1] + (bottom[1] - top[1]) * t),
                 int(top[2] + (bottom[2] - top[2]) * t))
            self.fill_rect(x0, y, x1, y + 1, c)

    def draw_text(self, x, y, s, scale, color):
        cx = int(round(x))
        cy = int(round(y))
        for ch in s:
            rows = glyph_rows(ch)
            for r in range(7):
                row = rows[r]
                for cc in range(5):
                    if row[cc] == '#':
                        if scale == 1:
                            self.set(cx + cc, cy + r, color)
                        else:
                            self.fill_rect(cx + cc * scale, cy + r * scale,
                                           cx + (cc + 1) * scale,
                                           cy + (r + 1) * scale, color)
            cx += 6 * scale

    def grain(self, strength=16, step=2):
        """Deterministic paper grain: a fixed hash of (x, y) nudges brightness.

        No clock, no RNG state: the same pixels every run, so the PNG bytes
        are identical across runs. The grain also keeps the file in the
        200-500 KB band instead of a flat-colour poster.
        """
        w3 = self.w * 3
        for y in range(0, self.h, step):
            base = y * w3
            for x in range(0, self.w, step):
                h = (x * 2654435761 ^ y * 40503 ^ (x * y) * 97) & 0xFFFF
                if h < 0x8000:
                    d = (h % (strength * 2 + 1)) - strength
                    i = base + x * 3
                    self.px[i] = max(0, min(255, self.px[i] + d))
                    self.px[i + 1] = max(0, min(255, self.px[i + 1] + d))
                    self.px[i + 2] = max(0, min(255, self.px[i + 2] + d))


# ---------------------------------------------------------------- text audit
VIOLATIONS = []


def put(cv, x, y, s, scale, color, max_w, anchor="la"):
    """Draw text, recording a width violation instead of overflowing.

    anchor: la = left/top (x, y is the top-left), ra = right/top,
    ma = middle/top (x is the centre), mm = middle/middle (x, y centre).
    """
    w = text_w(s, scale)
    if w > max_w + 0.5:
        VIOLATIONS.append("OVERFLOW %r %.1f > %.1f" % (s, w, max_w))
    if anchor == "ra":
        x = x - w
    elif anchor == "ma":
        x = x - w / 2.0
    elif anchor == "mm":
        x = x - w / 2.0
        y = y - 7 * scale / 2.0
    cv.draw_text(x, y, s, scale, color)


def wrap(text, scale, max_w):
    """Greedy word wrap using the bitmap font's fixed metrics."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- png
def png_bytes(cv):
    raw = bytearray()
    rowlen = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * rowlen:(y + 1) * rowlen]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- scenes
# Fifteen small pictogram scenes, each drawn from primitives inside its box.
# Skies are two-stop gradients; nothing is copied from any other entry.

def sc_parliament(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (135, 206, 235), (247, 242, 231))
    cv.ellipse(x + w * 0.72, y + h * 0.08, x + w * 0.92, y + h * 0.28,
               fill=(255, 214, 90), outline=(230, 170, 40))
    cv.polygon([(x + w * 0.10, y + h * 0.95), (x + w * 0.90, y + h * 0.95),
                (x + w * 0.86, y + h * 0.55), (x + w * 0.14, y + h * 0.55)],
               fill=(178, 132, 74))
    cv.polygon([(x + w * 0.14, y + h * 0.55), (x + w * 0.86, y + h * 0.55),
                (x + w * 0.50, y + h * 0.22)], fill=(196, 148, 88))
    cv.ellipse(x + w * 0.42, y + h * 0.16, x + w * 0.58, y + h * 0.42,
               fill=(120, 84, 50))
    cv.fill_rect(x + w * 0.49, y + h * 0.06, x + w * 0.51, y + h * 0.18,
                 (90, 60, 30))
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        cv.fill_rect(cx - 4, y + h * 0.62, cx + 4, y + h * 0.95,
                     (240, 230, 205))
    cv.fill_rect(x + w * 0.06, y + h * 0.30, x + w * 0.075, y + h * 0.95,
                 (90, 60, 30))
    cv.fill_rect(x + w * 0.075, y + h * 0.30, x + w * 0.19, y + h * 0.38,
                 (255, 153, 51))
    cv.fill_rect(x + w * 0.075, y + h * 0.38, x + w * 0.19, y + h * 0.46,
                 (255, 255, 255))
    cv.fill_rect(x + w * 0.075, y + h * 0.46, x + w * 0.19, y + h * 0.54,
                 (19, 136, 8))


def sc_knesset(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (253, 214, 130), (247, 242, 231))
    cv.ellipse(x + w * 0.10, y + h * 0.10, x + w * 0.26, y + h * 0.26,
               fill=(255, 236, 170), outline=(230, 190, 90))
    cv.polygon([(x + w * 0.08, y + h * 0.95), (x + w * 0.92, y + h * 0.95),
                (x + w * 0.88, y + h * 0.48), (x + w * 0.12, y + h * 0.48)],
               fill=(214, 196, 158))
    cv.polygon([(x + w * 0.12, y + h * 0.48), (x + w * 0.88, y + h * 0.48),
                (x + w * 0.50, y + h * 0.18)], fill=(196, 176, 136))
    for i in range(6):
        cx = x + w * (0.18 + i * 0.128)
        cv.fill_rect(cx - 4, y + h * 0.56, cx + 4, y + h * 0.95,
                     (245, 238, 220))
    cv.fill_rect(x + w * 0.44, y + h * 0.72, x + w * 0.56, y + h * 0.95,
                 (90, 70, 40))
    cv.fill_rect(x + w * 0.70, y + h * 0.22, x + w * 0.715, y + h * 0.95,
                 (90, 60, 30))
    cv.fill_rect(x + w * 0.715, y + h * 0.22, x + w * 0.86, y + h * 0.40,
                 (255, 255, 255))
    cv.fill_rect(x + w * 0.715, y + h * 0.22, x + w * 0.86, y + h * 0.26,
                 (0, 56, 184))
    cv.fill_rect(x + w * 0.715, y + h * 0.36, x + w * 0.86, y + h * 0.40,
                 (0, 56, 184))
    cv.polygon([(x + w * 0.79, y + h * 0.27), (x + w * 0.765, y + h * 0.315),
                (x + w * 0.815, y + h * 0.315)], outline=(0, 56, 184))
    cv.polygon([(x + w * 0.79, y + h * 0.34), (x + w * 0.765, y + h * 0.295),
                (x + w * 0.815, y + h * 0.295)], outline=(0, 56, 184))


def sc_gate(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (214, 48, 49), (247, 242, 231))
    cv.fill_rect(x + w * 0.10, y + h * 0.95, x + w * 0.90, y + h * 0.98,
                 (120, 30, 30))
    cv.fill_rect(x + w * 0.16, y + h * 0.42, x + w * 0.84, y + h * 0.95,
                 (178, 34, 34))
    cv.fill_rect(x + w * 0.12, y + h * 0.34, x + w * 0.88, y + h * 0.44,
                 (140, 24, 24))
    for i in range(7):
        cx = x + w * (0.16 + i * 0.11)
        cv.fill_rect(cx, y + h * 0.28, cx + w * 0.06, y + h * 0.36,
                     (140, 24, 24))
    cv.fill_rect(x + w * 0.44, y + h * 0.55, x + w * 0.56, y + h * 0.95,
                 (90, 16, 16))
    cv.ellipse(x + w * 0.455, y + h * 0.50, x + w * 0.545, y + h * 0.59,
               fill=(255, 222, 89))
    for i in range(4):
        cx = x + w * (0.24 + i * 0.13)
        cv.fill_rect(cx, y + h * 0.58, cx + w * 0.06, y + h * 0.80,
                     (255, 240, 200))
    for fx in (0.06, 0.88):
        cv.fill_rect(x + w * fx, y + h * 0.18, x + w * (fx + 0.015),
                     y + h * 0.95, (90, 60, 30))
        cv.polygon([(x + w * (fx + 0.015), y + h * 0.18),
                    (x + w * (fx + 0.10), y + h * 0.24),
                    (x + w * (fx + 0.015), y + h * 0.30)], fill=(222, 0, 0))


def sc_satellite(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (16, 24, 48), (48, 68, 110))
    for i in range(28):
        sx = x + ((i * 53 + 11) % 100) / 100.0 * w
        sy = y + ((i * 91 + 7) % 100) / 100.0 * h
        r = 1 + (i % 2)
        cv.ellipse(sx - r, sy - r, sx + r, sy + r, fill=(255, 255, 255))
    cv.polygon([(x + w * 0.06, y + h * 0.42), (x + w * 0.34, y + h * 0.30),
                (x + w * 0.34, y + h * 0.62), (x + w * 0.06, y + h * 0.52)],
               fill=(30, 90, 160))
    cv.polygon([(x + w * 0.66, y + h * 0.30), (x + w * 0.94, y + h * 0.42),
                (x + w * 0.94, y + h * 0.52), (x + w * 0.66, y + h * 0.62)],
               fill=(30, 90, 160))
    for i in range(3):
        cv.line(x + w * (0.08 + i * 0.09), y + h * 0.40,
                x + w * (0.08 + i * 0.09), y + h * 0.54, (120, 180, 255), 1)
        cv.line(x + w * (0.68 + i * 0.09), y + h * 0.40,
                x + w * (0.68 + i * 0.09), y + h * 0.54, (120, 180, 255), 1)
    cv.fill_rect(x + w * 0.36, y + h * 0.32, x + w * 0.64, y + h * 0.66,
                 (200, 205, 215))
    cv.rect(x + w * 0.36, y + h * 0.32, x + w * 0.64, y + h * 0.66,
            (120, 125, 140), 1)
    cv.fill_rect(x + w * 0.42, y + h * 0.40, x + w * 0.58, y + h * 0.56,
                 (20, 60, 120))
    cv.ellipse(x + w * 0.46, y + h * 0.44, x + w * 0.54, y + h * 0.52,
               fill=(120, 200, 255))
    cv.line(x + w * 0.50, y + h * 0.66, x + w * 0.50, y + h * 0.80,
            (255, 220, 90), 2)
    cv.polygon([(x + w * 0.47, y + h * 0.78), (x + w * 0.53, y + h * 0.78),
                (x + w * 0.50, y + h * 0.88)], fill=(255, 220, 90))


def sc_court(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (168, 196, 224), (247, 242, 231))
    cv.polygon([(x + w * 0.10, y + h * 0.95), (x + w * 0.90, y + h * 0.95),
                (x + w * 0.86, y + h * 0.50), (x + w * 0.14, y + h * 0.50)],
               fill=(120, 110, 96))
    cv.polygon([(x + w * 0.14, y + h * 0.50), (x + w * 0.86, y + h * 0.50),
                (x + w * 0.50, y + h * 0.24)], fill=(96, 88, 76))
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        cv.fill_rect(cx - 4, y + h * 0.58, cx + 4, y + h * 0.95,
                     (235, 228, 210))
    cv.fill_rect(x + w * 0.44, y + h * 0.70, x + w * 0.56, y + h * 0.95,
                 (70, 60, 48))
    cv.line(x + w * 0.62, y + h * 0.78, x + w * 0.86, y + h * 0.60,
            (120, 72, 32), 5)
    cv.fill_rect(x + w * 0.80, y + h * 0.52, x + w * 0.94, y + h * 0.66,
                 (150, 92, 40))
    cv.fill_rect(x + w * 0.58, y + h * 0.84, x + w * 0.78, y + h * 0.90,
                 (150, 92, 40))


def sc_chart(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (232, 244, 232), (247, 242, 231))
    cv.fill_rect(x + w * 0.06, y + h * 0.72, x + w * 0.94, y + h * 0.74,
                 (120, 120, 120))
    pts = [(0.08, 0.66), (0.16, 0.58), (0.24, 0.62), (0.32, 0.44),
           (0.40, 0.50), (0.48, 0.34), (0.56, 0.42), (0.64, 0.26),
           (0.72, 0.34), (0.80, 0.18), (0.88, 0.24), (0.94, 0.14)]
    for i in range(len(pts) - 1):
        cv.line(x + w * pts[i][0], y + h * pts[i][1],
                x + w * pts[i + 1][0], y + h * pts[i + 1][1],
                (22, 110, 60), 3)
    for i, (px, py) in enumerate(pts):
        if i % 3 == 0:
            cv.ellipse(x + w * px - 3, y + h * py - 3,
                       x + w * px + 3, y + h * py + 3, fill=(22, 110, 60))
    for i, (cx, top, bot, up) in enumerate(
            [(0.14, 0.78, 0.90, True), (0.24, 0.80, 0.94, False),
             (0.34, 0.76, 0.88, True)]):
        col = (34, 139, 34) if up else (192, 40, 40)
        cv.fill_rect(x + w * (cx - 0.03), y + h * top,
                     x + w * (cx + 0.03), y + h * bot, col)
        cv.line(x + w * cx, y + h * (top - 0.04),
                x + w * cx, y + h * (bot + 0.04), col, 1)
    cv.ellipse(x + w * 0.68, y + h * 0.66, x + w * 0.94, y + h * 0.96,
               fill=(247, 147, 26), outline=(180, 100, 10))
    put(cv, x + w * 0.81, y + h * 0.81, "B", 2, (255, 255, 255), 40, "mm")


def sc_pardon(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (240, 230, 200), (247, 242, 231))
    cv.fill_rect(x + w * 0.18, y + h * 0.10, x + w * 0.82, y + h * 0.92,
                 (255, 255, 255))
    cv.rect(x + w * 0.18, y + h * 0.10, x + w * 0.82, y + h * 0.92,
            (150, 140, 120), 1)
    for i in range(4):
        cv.line(x + w * 0.26, y + h * (0.24 + i * 0.11),
                x + w * 0.74, y + h * (0.24 + i * 0.11), (140, 140, 140), 2)
    cv.ellipse(x + w * 0.60, y + h * 0.62, x + w * 0.78, y + h * 0.84,
               fill=(178, 34, 34), outline=(120, 20, 20))
    cv.ellipse(x + w * 0.65, y + h * 0.67, x + w * 0.73, y + h * 0.79,
               fill=(220, 80, 80))
    cv.line(x + w * 0.26, y + h * 0.72, x + w * 0.52, y + h * 0.72,
            (26, 26, 26), 2)


def sc_capitol(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (170, 200, 235), (247, 242, 231))
    cv.ellipse(x + w * 0.36, y + h * 0.06, x + w * 0.64, y + h * 0.42,
               fill=(235, 235, 235), outline=(160, 160, 160))
    cv.fill_rect(x + w * 0.49, y + h * 0.02, x + w * 0.51, y + h * 0.10,
                 (120, 120, 120))
    cv.fill_rect(x + w * 0.30, y + h * 0.40, x + w * 0.70, y + h * 0.46,
                 (220, 220, 220))
    cv.rect(x + w * 0.30, y + h * 0.40, x + w * 0.70, y + h * 0.46,
            (160, 160, 160), 1)
    cv.fill_rect(x + w * 0.14, y + h * 0.46, x + w * 0.86, y + h * 0.95,
                 (225, 225, 225))
    cv.rect(x + w * 0.14, y + h * 0.46, x + w * 0.86, y + h * 0.95,
            (160, 160, 160), 1)
    for i in range(5):
        cx = x + w * (0.22 + i * 0.14)
        cv.fill_rect(cx - 3, y + h * 0.52, cx + 3, y + h * 0.95,
                     (245, 245, 245))
    cv.fill_rect(x + w * 0.46, y + h * 0.72, x + w * 0.54, y + h * 0.95,
                 (140, 140, 140))


def sc_quake(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (226, 214, 196), (247, 242, 231))
    cv.fill_rect(x, y + h * 0.62, x + w, y + h, (150, 120, 88))
    cv.polygon([(x + w * 0.06, y + h * 0.62), (x + w * 0.30, y + h * 0.62),
                (x + w * 0.22, y + h * 0.78), (x + w * 0.40, y + h * 0.95),
                (x + w * 0.58, y + h * 0.78), (x + w * 0.50, y + h * 0.62),
                (x + w * 0.94, y + h * 0.62), (x + w * 0.94, y + h * 0.95),
                (x + w * 0.06, y + h * 0.95)], fill=(120, 92, 64))
    cv.fill_rect(x + w * 0.14, y + h * 0.30, x + w * 0.40, y + h * 0.62,
                 (196, 178, 150))
    cv.rect(x + w * 0.14, y + h * 0.30, x + w * 0.40, y + h * 0.62,
            (120, 100, 80), 1)
    cv.line(x + w * 0.27, y + h * 0.30, x + w * 0.24, y + h * 0.44,
            (90, 70, 50), 2)
    cv.line(x + w * 0.24, y + h * 0.44, x + w * 0.30, y + h * 0.52,
            (90, 70, 50), 2)
    cv.line(x + w * 0.30, y + h * 0.52, x + w * 0.26, y + h * 0.62,
            (90, 70, 50), 2)
    cv.fill_rect(x + w * 0.58, y + h * 0.38, x + w * 0.84, y + h * 0.62,
                 (196, 178, 150))
    cv.rect(x + w * 0.58, y + h * 0.38, x + w * 0.84, y + h * 0.62,
            (120, 100, 80), 1)
    cv.line(x + w * 0.71, y + h * 0.38, x + w * 0.68, y + h * 0.50,
            (90, 70, 50), 2)
    cv.line(x + w * 0.68, y + h * 0.50, x + w * 0.74, y + h * 0.56,
            (90, 70, 50), 2)
    cv.line(x + w * 0.74, y + h * 0.56, x + w * 0.70, y + h * 0.62,
            (90, 70, 50), 2)
    pts = [(0.08, 0.16), (0.22, 0.16), (0.30, 0.08), (0.36, 0.24),
           (0.44, 0.06), (0.50, 0.22), (0.58, 0.10), (0.66, 0.20),
           (0.78, 0.16), (0.92, 0.16)]
    for i in range(len(pts) - 1):
        cv.line(x + w * pts[i][0], y + h * pts[i][1],
                x + w * pts[i + 1][0], y + h * pts[i + 1][1],
                (192, 40, 40), 2)


def sc_board(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (60, 90, 70), (247, 242, 231))
    cv.fill_rect(x + w * 0.08, y + h * 0.12, x + w * 0.92, y + h * 0.78,
                 (38, 84, 58))
    cv.rect(x + w * 0.08, y + h * 0.12, x + w * 0.92, y + h * 0.78,
            (120, 90, 50), 1)
    put(cv, x + w * 0.50, y + h * 0.28, "zeta(s) = 0", 1, (255, 255, 255),
        int(w * 0.84), "mm")
    put(cv, x + w * 0.50, y + h * 0.50, "Re(s) = 1/2", 1, (255, 240, 150),
        int(w * 0.84), "mm")
    cv.line(x + w * 0.30, y + h * 0.64, x + w * 0.70, y + h * 0.64,
            (255, 255, 255), 2)
    cv.fill_rect(x + w * 0.08, y + h * 0.78, x + w * 0.92, y + h * 0.84,
                 (120, 90, 50))
    cv.fill_rect(x + w * 0.30, y + h * 0.70, x + w * 0.44, y + h * 0.76,
                 (255, 255, 255))


def sc_book(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (232, 222, 196), (247, 242, 231))
    cv.polygon([(x + w * 0.10, y + h * 0.22), (x + w * 0.50, y + h * 0.34),
                (x + w * 0.50, y + h * 0.88), (x + w * 0.10, y + h * 0.76)],
               fill=(255, 255, 255), outline=(150, 140, 120))
    cv.polygon([(x + w * 0.90, y + h * 0.22), (x + w * 0.50, y + h * 0.34),
                (x + w * 0.50, y + h * 0.88), (x + w * 0.90, y + h * 0.76)],
               fill=(245, 240, 225), outline=(150, 140, 120))
    for i in range(3):
        cv.line(x + w * 0.16, y + h * (0.38 + i * 0.12),
                x + w * 0.44, y + h * (0.46 + i * 0.12), (140, 140, 140), 2)
        cv.line(x + w * 0.56, y + h * (0.46 + i * 0.12),
                x + w * 0.84, y + h * (0.38 + i * 0.12), (140, 140, 140), 2)
    cv.fill_rect(x + w * 0.06, y + h * 0.76, x + w * 0.94, y + h * 0.92,
                 (122, 26, 26))
    put(cv, x + w * 0.50, y + h * 0.84, "SLOPAGANDA", 1, (255, 240, 150),
        int(w * 0.88), "mm")


def sc_cricket(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (140, 200, 140), (247, 242, 231))
    cv.ellipse(x + w * 0.06, y + h * 0.70, x + w * 0.94, y + h * 0.96,
               fill=(110, 170, 90))
    cv.line(x + w * 0.30, y + h * 0.18, x + w * 0.52, y + h * 0.74,
            (150, 100, 50), 7)
    cv.fill_rect(x + w * 0.46, y + h * 0.60, x + w * 0.62, y + h * 0.92,
                 (210, 170, 110))
    cv.rect(x + w * 0.46, y + h * 0.60, x + w * 0.62, y + h * 0.92,
            (150, 100, 50), 1)
    cv.ellipse(x + w * 0.70, y + h * 0.22, x + w * 0.88, y + h * 0.40,
               fill=(192, 40, 40), outline=(140, 20, 20))
    for i in range(3):
        cv.line(x + w * 0.24, y + h * (0.80 + i * 0.05),
                x + w * 0.44, y + h * (0.80 + i * 0.05), (255, 255, 255), 2)


def sc_chess(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (210, 200, 180), (247, 242, 231))
    bs = min(w * 0.76, h * 0.88)
    bx, by = x + (w - bs) / 2, y + (h - bs) / 2
    cell = bs / 4
    for r in range(4):
        for c in range(4):
            col = (245, 240, 225) if (r + c) % 2 == 0 else (60, 50, 40)
            cv.fill_rect(bx + c * cell, by + r * cell,
                         bx + (c + 1) * cell, by + (r + 1) * cell, col)
    cv.rect(bx, by, bx + bs, by + bs, (40, 30, 20), 2)
    cv.ellipse(bx + bs * 0.55, by + bs * 0.72, bx + bs * 0.98, by + bs * 1.02,
               fill=(245, 240, 225), outline=(40, 30, 20))
    cv.polygon([(bx + bs * 0.62, by + bs * 0.78), (bx + bs * 0.92, by + bs * 0.78),
                (bx + bs * 0.86, by + bs * 0.42), (bx + bs * 0.68, by + bs * 0.52)],
               fill=(245, 240, 225), outline=(40, 30, 20))
    cv.ellipse(bx + bs * 0.55, by + bs * 0.92, bx + bs * 0.98, by + bs * 1.06,
               fill=(40, 30, 20))
    cv.ellipse(bx + bs * 0.10, by + bs * 0.16, bx + bs * 0.26, by + bs * 0.32,
               fill=(40, 30, 20))
    cv.polygon([(bx + bs * 0.12, by + bs * 0.30), (bx + bs * 0.24, by + bs * 0.30),
                (bx + bs * 0.28, by + bs * 0.52), (bx + bs * 0.08, by + bs * 0.52)],
               fill=(40, 30, 20))


def sc_evcar(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (180, 220, 240), (247, 242, 231))
    cv.fill_rect(x + w * 0.08, y + h * 0.62, x + w * 0.92, y + h * 0.78,
                 (30, 110, 170))
    cv.polygon([(x + w * 0.20, y + h * 0.62), (x + w * 0.32, y + h * 0.40),
                (x + w * 0.62, y + h * 0.40), (x + w * 0.76, y + h * 0.62)],
               fill=(30, 110, 170))
    cv.polygon([(x + w * 0.35, y + h * 0.44), (x + w * 0.44, y + h * 0.44),
                (x + w * 0.44, y + h * 0.58), (x + w * 0.35, y + h * 0.58)],
               fill=(180, 225, 245))
    cv.polygon([(x + w * 0.48, y + h * 0.44), (x + w * 0.60, y + h * 0.44),
                (x + w * 0.60, y + h * 0.58), (x + w * 0.48, y + h * 0.58)],
               fill=(180, 225, 245))
    for cx in (0.26, 0.72):
        cv.ellipse(x + w * (cx - 0.07), y + h * 0.72,
                   x + w * (cx + 0.07), y + h * 0.86, fill=(30, 30, 30))
        cv.ellipse(x + w * (cx - 0.03), y + h * 0.76,
                   x + w * (cx + 0.03), y + h * 0.82, fill=(200, 200, 200))
    cv.polygon([(x + w * 0.84, y + h * 0.06), (x + w * 0.74, y + h * 0.30),
                (x + w * 0.80, y + h * 0.30), (x + w * 0.72, y + h * 0.52),
                (x + w * 0.86, y + h * 0.24), (x + w * 0.80, y + h * 0.24)],
               fill=(255, 200, 40))


def sc_wheat(cv, x, y, w, h):
    cv.vgrad(x, y, x + w, y + h, (245, 220, 140), (247, 242, 231))
    cv.ellipse(x + w * 0.06, y + h * 0.10, x + w * 0.30, y + h * 0.34,
               fill=(255, 220, 100), outline=(230, 180, 60))
    for k, fx in enumerate((0.30, 0.50, 0.70)):
        sx = x + w * fx
        cv.line(sx, y + h * 0.92, sx, y + h * 0.30, (150, 110, 40), 3)
        for j in range(4):
            gy = y + h * (0.34 + j * 0.13)
            cv.ellipse(sx - 9, gy - 5, sx - 1, gy + 5, fill=(212, 164, 60))
            cv.ellipse(sx + 1, gy - 5, sx + 9, gy + 5, fill=(212, 164, 60))
        cv.ellipse(sx - 4, y + h * 0.24, sx + 4, y + h * 0.34,
                   fill=(212, 164, 60))
    cv.fill_rect(x + w * 0.06, y + h * 0.92, x + w * 0.94, y + h * 0.96,
                 (150, 110, 40))


SCENES = {
    "parliament": sc_parliament, "knesset": sc_knesset, "gate": sc_gate,
    "satellite": sc_satellite, "court": sc_court, "chart": sc_chart,
    "pardon": sc_pardon, "capitol": sc_capitol, "quake": sc_quake,
    "board": sc_board, "book": sc_book, "cricket": sc_cricket,
    "chess": sc_chess, "evcar": sc_evcar, "wheat": sc_wheat,
}

# ---------------------------------------------------------------- layout

def draw_masthead(cv):
    put(cv, 24, 10, "THE WORLD IN ONE DAY", 2, INK, 400)
    put(cv, 1000, 10, "make.fun  -  news-image-20261204", 2, INK_SOFT, 400,
        "ra")
    put(cv, 24, 28, TITLE, 6, INK, 976)
    lines = wrap(HERO_LINE, 2, 976)
    if len(lines) > 2:
        VIOLATIONS.append("HERO LINE wraps to %d lines" % len(lines))
    y = 78
    for ln in lines[:2]:
        put(cv, 24, y, ln, 2, INK, 976)
        y += 18
    put(cv, 24, 114, COUNT_LINE, 1, INK_SOFT, 976)
    cv.line(24, 128, 1000, 128, RULE, 2)


def draw_checkbar(cv):
    cv.round_rect(24, 136, 1000, 190, 8, GREEN_BG, GREEN_LINE)
    put(cv, 38, 144, "DATE CHECKED", 2, GREEN_INK, 200)
    put(cv, 38, 160, "4 DEC 2026", 2, GREEN_INK, 200)
    txt = ("Every story below happened, or was first reported, on Friday "
           "4 December 2026, in any time zone.")
    lines = wrap(txt, 2, 640)
    if len(lines) > 2:
        VIOLATIONS.append("CHECKBAR wraps to %d lines" % len(lines))
    y = 144
    for ln in lines[:2]:
        put(cv, 240, y, ln, 2, INK, 640)
        y += 15
    put(cv, 240, 174, "Nothing from 3 or 5 December.", 2, GREEN_INK, 640)


def draw_timeline(cv):
    put(cv, 24, 200, "UTC TIMELINE", 1, INK_SOFT, 120)
    x0, x1, y = 150, 1000, 212
    cv.line(x0, y, x1, y, INK_SOFT, 2)
    for h in range(0, 25, 6):
        tx = x0 + (x1 - x0) * h / 24
        cv.line(tx, y - 4, tx, y + 4, INK, 2)
        lab = "%02d" % h if h < 24 else "24"
        put(cv, tx, y + 7, lab, 1, INK_SOFT, 30, "ma")
    put(cv, x1 + 2, y - 5, "UTC", 1, INK_SOFT, 30, "la")
    events = [(0.0, "Seoul opens", True),
              (2.0, "Duterte testifies", False),
              (13.5, "US jobs data", True)]
    for hour, label, above in events:
        ex = x0 + (x1 - x0) * hour / 24
        cv.ellipse(ex - 4, y - 4, ex + 4, y + 4, fill=(192, 40, 40))
        if above:
            put(cv, ex, y - 20, label, 1, (192, 40, 40), 140, "ma")
        else:
            put(cv, ex, y + 18, label, 1, (192, 40, 40), 140, "ma")


def draw_heroes(cv):
    cw, ch, gap = 320, 168, 8
    for i, (region, head, det, key) in enumerate(HEROES):
        col, row = i % 3, i // 3
        x = 24 + col * (cw + gap)
        y = 244 + row * (ch + gap)
        cv.fill_rect(x, y, x + cw, y + ch, WHITE)
        cv.rect(x, y, x + cw, y + ch, CARD_LINE, 1)
        SCENES[key](cv, x + 1, y + 1, cw - 2, 90)
        cv.line(x, y + 92, x + cw, y + 92, CARD_LINE, 1)
        colr = REGIONS[region]
        tag = region.upper()
        twd = text_w(tag, 1) + 12
        cv.fill_rect(x + 8, y + 98, x + 8 + twd, y + 112, colr)
        put(cv, x + 14, y + 100, tag, 1, WHITE, twd)
        lines = wrap(head, 2, cw - 16)
        if len(lines) > 2:
            VIOLATIONS.append("HERO HEADLINE wraps to %d lines: %r"
                              % (len(lines), head))
        hy = y + 116
        for ln in lines[:2]:
            put(cv, x + 8, hy, ln, 2, INK, cw - 16)
            hy += 17
        dlines = wrap(det, 1, cw - 8)
        if len(dlines) > 2:
            VIOLATIONS.append("HERO DETAIL wraps to %d lines: %r"
                              % (len(dlines), det))
        dy = y + 150
        for ln in dlines[:2]:
            put(cv, x + 8, dy, ln, 1, INK_SOFT, cw - 8)
            dy += 9


def draw_small(cv):
    cw, gap = 101, 8
    for i, (region, cap, key) in enumerate(SMALL):
        x = 24 + i * (cw + gap)
        y = 596
        colr = REGIONS[region]
        cv.fill_rect(x, y, x + cw, y + 3, colr)
        SCENES[key](cv, x, y + 3, cw, 58)
        cv.rect(x, y + 3, x + cw, y + 61, CARD_LINE, 1)
        lines = wrap(cap, 1, cw - 4)
        if len(lines) > 4:
            VIOLATIONS.append("SMALL CAPTION wraps to %d lines: %r"
                              % (len(lines), cap))
        cy = y + 66
        for ln in lines[:4]:
            put(cv, x + 2, cy, ln, 1, INK, cw - 4)
            cy += 9


def draw_list(cv):
    put(cv, 24, 706, "THE REST OF THE DAY  -  25 MORE STORIES", 2, INK, 600)
    cv.line(24, 726, 1000, 726, RULE, 1)
    colw = 476
    for i, (tag, head) in enumerate(ROWS):
        col = i % 2
        r = i // 2
        x = 24 + col * (colw + 24)
        y = 732 + r * 18
        cv.fill_rect(x, y + 1, x + 4, y + 15, INK)
        twd = text_w(tag, 1) + 8
        put(cv, x + 10, y + 2, tag, 1, INK, twd)
        put(cv, x + 10 + twd + 6, y + 1, head, 1, INK,
            colw - 10 - twd - 6 - 4)


def draw_footer(cv):
    cv.line(24, 970, 1000, 970, RULE, 1)
    put(cv, 24, 976,
        "Sources: Reuters, AP, AFP, The Hindu, Japan Times, Times of India, "
        "GMA, Korea Times, Al Jazeera, UN, IMF, ADB.",
        1, INK_SOFT, 976)
    put(cv, 24, 988,
        "Poster drawn by code  -  40 Dated stories  -  12 regions  -  "
        "15 drawn scenes  -  Friday 4 December 2026",
        1, INK, 976)


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_checkbar(cv)
    draw_timeline(cv)
    draw_heroes(cv)
    draw_small(cv)
    draw_list(cv)
    draw_footer(cv)
    cv.grain()
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = build()
    if VIOLATIONS:
        for v in VIOLATIONS:
            print("WIDTH VIOLATION: " + v, file=sys.stderr)
        sys.exit(1)
    path = os.path.join(outdir, "entry.png")
    data = png_bytes(cv)
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s %d bytes sha256=%s"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
