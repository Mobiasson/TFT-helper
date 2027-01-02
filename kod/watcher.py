"""Reads the TFT window from the screen and keeps the live game state.

Only looks at pixels already on screen and at mouse clicks inside the TFT
window. It never touches game memory and never sends input to the game.
"""
import zlib
import base64
import ctypes
import difflib
import json
import os
import re
import sys
import threading
import time
import traceback
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, permutations

import cv2
import numpy as np
from PIL import Image

import augments
import enemies
from enemies import red_bars
import portraits
import textmem
import capture
from coach import ODDS
from faces import Faces
from icons import Icons, components, download

# Regions as fractions of a 16:9 game window: left, top, right, bottom.
# TFT sizes its interface by the window's height, so in a wider window they
# keep their distance to the left edge, the right edge or the middle (across).
TRAITS = (0.033, 0.215, 0.20, 0.82)
SHOP = (0.225, 0.955, 0.825, 1.0)
SHOP_STARTS = (0.2885, 0.2508, 0.2345)           # first card in the known layouts
SHOP_PITCH = 0.1052
STAGES = ((0.391, 0.002, 0.4275, 0.034),         # stage 2 and up
          (0.4195, 0.002, 0.4555, 0.034))       # stage 1 has a shorter bar
MONEY = (0.11, 0.80, 0.62, 0.86)                 # level, XP and gold
STREAK = (0.535, 0.80, 0.58, 0.85)               # the win or loss streak
AUGMENTS = (0.17, 0.25, 0.83, 0.78)
CHOICE = (0.17, 0.885, 0.83, 0.965)          # the names in an open anvil
BOARD = (0.17, 0.0, 0.80, 0.80)
PLAYERS = (0.80, 0.12, 1.0, 0.82)
ARROW = (0.93, 0.17, 0.958, 0.21)      # health of the player whose damage numbers are open
SHOP_SLOTS = 5
BENCH_HID = 60    # seconds a fight may hide my bench before whoever sat there is taken as sold
SOLD_IN = 3      # seconds since my last good look at the bench within which gold tells who was sold
HELD = 20         # seconds I look for somebody who was on my board before he counts as sold without gold for him
FORGET = 240       # after this long off the board it was probably sold
GRACE = 8          # seconds a champion stays listed after it seems to leave the board
ICON = 60                  # and one icon of a row, when it is neither on the item bench nor on somebody else
SHORT = .0555     # a bar narrower than this is partly covered: full ones measure .057 to .059 window heights
FEWER, NONE = 20, 90  # seconds that items on my champions must be out of sight before they count as gone
LIST_HID = 20              # seconds a tooltip may cover my trait list before I believe what is left of it
COPY_HID = 12              # seconds copies may be out of sight without my gold going up before I count fewer
GOLDEN = 3                 # seconds somebody has to show 3 stars before I believe it against my own count
MOST_LOST = 30             # health a round can cost at most, with room to spare. Our own number
CLEAR = .72                # how alike a champion has to look whom my shop never had. From eight matches
CLAIM = 12                 # so long another name has to stay over the items of somebody I recognised
COVERED = 12               # so long a champion must be missing on my board before his place is free. Our own number
ODD = 11                   # so long an unexpected name has to stay. Our own number
SOON = 2                   # the same for somebody new who was just for sale. In four matches all 11 of those were right
ALONE = 6                  # and so long an emblem has to hang alone under a bar. Our own number
AWAY = 45                  # so long the wearer of items is believed to be there when the board says no
# How high the health bar of a 1-star floats over the bench, in window heights.
# Read off four recorded matches; the rest is learned while playing
LOOKS = {"Ziggs": .6772, "Gnar": .675, "Olaf": .675, "Renekton": .67, "Katarina": .67, "Varus": .67, "Lucian": .6555,
         "Kayn": .6556, "Swain": .6478, "K'Sante": .6533, "Illaoi": .66, "Yunara": .6611, "Braum": .6589,
         "Camille": .6533, "Twisted Fate": .655}
ROLL_LAG = .8          # seconds the gold may be read later than the new cards of a reroll
SURE = .25             # seconds the shop and the gold have to stay the same before they count
GONE = .35             # the same for a card that left the shop
SLOTS_AT = (0, .235, .032, .74)      # my item bench
ITEMS_SAME = 6         # seconds between two looks for items when nothing changes under the health bars
ITEMS_REST = 4         # seconds between two looks for items in a fight
FOE = 6                # seconds between two looks for the name of whom I fight, at most
AGAIN = 12             # seconds text is looked for only where it was, as long as nothing else there changes
REST = .5              # seconds between two looks at the player list, bench and augments
HOLDING = .0211        # an item lifts the bar this much
NOT_NAMES = {"planning", "combat", "overtime", "victory", "defeat", "carousel", "buyxp",
             "reroll", "damagedealt", "suddendeath", "ready", "selected"}
GAME_CLASS = "unrealwindow"                      # TFT has its own client since 18.6
GAME_TITLE = re.compile(r"league of legends \(tm\)|teamfight|\btft\b", re.I)
# Browsers, Explorer, consoles and the Riot launcher are never the game
NOT_GAME = ("chrome_widgetwin", "mozillawindowclass", "cabinetwclass", "consolewindowclass",
            "cascadia_hosting", "rclient", "progman", "workerw", "shell_traywnd")


def across(x, size, side):
    """A 16:9 x fraction as a fraction of a window of this size."""
    k = min(1.0, 16 / 9 * size[1] / size[0])
    return x * k if side == "left" else 1 - (1 - x) * k if side == "right" else .5 + (x - .5) * k


def fit(box, size):
    side = "left" if box[2] < .35 else "right" if box[0] > .75 else "middle"
    return across(box[0], size, side), box[1], across(box[2], size, side), box[3]


def viewing(a):
    """Whose board is this, from two marks the game draws itself.

    Returns (away, y). away: the button that brings me home is there, so this
    is somebody else's board. y: height of the gold arrow in the player list
    that points at them, or None. a: the window as an RGB array."""
    h, w = a.shape[:2]
    away = True
    for x0, x1 in ((-.10, -.05), (.05, .10)):
        part = a[int(.883 * h):int(.925 * h), int(w / 2 + x0 * h):int(w / 2 + x1 * h)].reshape(-1, 3)
        away = away and bool(np.abs(part.mean(0) - (36, 65, 92)).max() < 14 and part.std(0).max() < 9)
    part = a[int(.12 * h):int(.83 * h), w - max(3, int(.012 * h)):].astype(int)
    r, g, b = part[..., 0], part[..., 1], part[..., 2]
    tan = (r > 105) & (r < 235) & (r - g > 12) & (r - g < 60) & (g - b > 25) & (g - b < 90)
    rows = np.where(tan.mean(1) > .6)[0]
    y = None
    if len(rows) and .008 * h < rows[-1] - rows[0] + 1 < .06 * h and len(rows) > .7 * (rows[-1] - rows[0] + 1):
        y = .12 + (rows[0] + rows[-1]) / 2 / h
    return away, y


_HELMET = np.unpackbits(np.frombuffer(base64.b64decode(
    "AAAAAAAAAAAAAAAAAAAAAAAAB/wAAAAAAA//+AAAAAAf///wAAAAB////+AAAAH/////gAAA//////4AAB//////+AAB///////AAH///////g"
    "AH///////gAH///////gAP///////gAP///////oAP///////oAP8////4/gAfwH//+AfgA/wAf/wAfgA/wAP/AAPgA/wAP+AAfgA/wAD+AAfg"
    "A/wAH+AAf4A//AH+AD/wA//gH+AH/gB//wP+Af/wD//wP+A//0D//4P+A//+P//wP/A//+P//wf/Af/+P//wP+A//8P//gH8A//8P//gD4A//8"
    "P//ABgA//8D//AAAA//8D//AAAA//wD//AAAA//gAf/gAAA//AAf/gAAA/4AAH/AAAB/4AAB/AAAB/AAAAYAAAAMAAAAAAAAAAAAAAAAAAAAAA"), np.uint8)).reshape(44, 60).astype(bool)


_CHOICE = np.unpackbits(np.frombuffer(base64.b64decode(
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAOGAAAAAAAAOAAAAAD+4AAAAAAAD+AAAAAcZgAAAAAAAc8AA"
    "AADgGAAAAAAADh4AAAAOAfgeB4OHAMDi4PABwB/D8fz8+BwO/x+AHAHMY5juGMHA5zOYAcAYzjuO8fwcDmM/gA4BjOG449/A4OYz+ADgmM47jh3ADhx"
    "jOAAH+Y5/H83PwH+GMfgAPxzj4Pj4+APwYw+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAA="), np.uint8))[:2200].reshape(22, 100).astype(float)


def choosing(a):
    """Is an anvil open? Its panel lies over the shop, with "Choose One" always on the same spot
    above it. In 2999 pictures of nine matches the 21 with an anvil score .91 or more, all others
    under .5. a: the window as an RGB array."""
    h, w = a.shape[:2]
    part = a[int(.773 * h):int(.797 * h), max(0, int(w / 2 - .056 * h)):int(w / 2 + .056 * h)]
    if h < 300 or part.shape[1] < 20:
        return False
    part = cv2.resize(cv2.cvtColor(part, cv2.COLOR_RGB2GRAY), (100, 22), interpolation=cv2.INTER_AREA).astype(float)
    return bool(part.std() > 5 and np.corrcoef(part.ravel(), _CHOICE.ravel())[0, 1] > .65)


def free_sign(a):
    """The blue helmet that the game draws on the floor, with 7/8 next to it, as long as a
    place on my board is free. In 2297 pictures of seven matches the score was either under .1
    or, with a very few half covered, over .4. a: the window as an RGB array."""
    h, w = a.shape[:2]
    x, y = w / 2 - .135 * h, .25 * h
    part = a[int(y - .045 * h):int(y + .045 * h), max(0, int(x - .0625 * h)):int(x + .0625 * h)]
    if h < 300 or part.shape[1] < 20:
        return None
    part = cv2.resize(part, (60, 44), interpolation=cv2.INTER_AREA).astype(int)
    blue = part[..., 2] - part[..., 0] > 70
    return bool(blue[_HELMET].mean() - blue[~_HELMET].mean() > .3)


def ashen(a, y, ringed=False):
    """Is this row of the player list somebody who is out? His picture is grey then, and the red ring of
    his health is gone. y: fraction of the height. ringed: a grey picture with the ring still there instead,
    so somebody alive whose own picture is grey."""
    h, w = a.shape[:2]
    cut = lambda up, left, right: a[max(0, int((y - up) * h)):int((y + up) * h), int(w - left * h):int(w - right * h)].astype(int)
    p, ring = cut(.014, .053, .025), cut(.026, .066, .010)
    red = (ring[..., 0] > 75) & (ring[..., 0] > 1.7 * ring[..., 1]) & (ring[..., 0] > 1.7 * ring[..., 2])      # also on a dimmed screen
    return bool(p.size) and np.ptp(p, axis=2).mean() < 15 and p.mean() > 50 and p.mean(2).std() > 20 and (red.sum() > 2e-4 * h * h if ringed else red.sum() < 2e-5 * h * h)


class Hid(int):
    """The stars of a bar whose left end is covered, by my name plate say: the mark can't be seen."""


def behind_plate(p, x, end, y, h):
    """Is this piece of green the right end of a full health bar, the rest behind a name plate?
    The plate has a thin grey border that stands out above and below the bar."""
    k, y = h / 900, int(y + .5)
    rows = p[max(0, y - round(5 * k)):y + round(5 * k) + 1]
    for c in range(max(0, x - round(4 * k) - 1), x):
        line = rows[:, c]
        if ((line > 55) & (line < 165)).all(1).mean() > .8 and (np.ptp(line, axis=1) < 40).mean() > .8:
            inside = p[max(0, y - round(3 * k)):y + round(3 * k) + 1, max(0, c - round(6 * k)):max(0, c - round(2 * k))]
            after = p[y - 1:y + 2, end + round(4 * k):end + round(9 * k)]      # hurt: the bar goes on, in black
            return bool(inside.size and after.size and inside.max(2).mean() < 60 and after.max(2).mean() > 45)
    return False


def health_bars(a):
    """My champions by their health bars: ({place on the bench: height}, number
    on the board, {stars: number on the board}, [(x, y, stars, place on the
    bench or None)] with the middle of each bar, x from the middle of the window). A bar of a 2-star counts 10
    higher than that of a 1-star, a 3-star's 20 higher. Heights are in window heights and belong to the champion, so
    the same one always shows the same. The game hides the bench's bars in a
    fight. a: the window as an RGB array."""
    h, w = a.shape[:2]
    top, x0 = int(.2 * h), max(0, int(w / 2 - .66 * h))
    p = a[top:int(.7 * h), x0:int(w / 2 + .66 * h)].astype(np.int16)
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    mask = ((g > 130) & (g * 5 > r * 9) & (g * 5 > b * 9)).astype(np.uint8)
    # the black marks in a bar stand for 300 health each
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, max(3, int(.006 * h)) | 1), np.uint8))
    seats, ranks, where = {}, Counter(), []
    _, _, boxes, middle = cv2.connectedComponentsWithStats(mask, connectivity=4)
    for (x, y, bw, bh, area), (_, cy) in list(zip(boxes, middle))[1:]:
        if not (.0018 < bh / h < .0075 and area > .6 * bw * bh and .009 < bw / h < .062):
            continue
        left, mid = float(x + x0 - w / 2) / h, float(cy + top + .5) / h
        if bw / h <= .053:                       # full bars only: nobody is hurt before a fight
            if not behind_plate(p, x, x + bw, cy, h):
                continue
            left += float(bw / h - .0575)        # my own name plate covers the rest
        k = round((left + .531) / .1115)
        n = rank_mark(p, x, cy, h) if bw / h > .053 else 1
        n = Hid(n) if n == 1 and bw / h < SHORT else n
        if mid < .625:
            ranks[n] += 1
            where.append((left + .0285, mid, n, None))
        elif 0 <= k <= 8 and abs(left + .531 - .1115 * k) < .02:
            seats[k] = round(mid + 10 * (n - 1), 4)
            where.append((left + .0285, mid, n, k))
    return seats, sum(ranks.values()), dict(ranks), where


def marks_of(a, places):
    """The stars of the champions on my board that hold items. places: the left
    top corner of each row of item icons in pixels, right under the health bar.
    None where no full bar is seen there."""
    h, out = a.shape[0], []
    for x, y in places:
        x0, y0 = max(0, int(x - .03 * h)), max(0, int(y - .03 * h))
        p = a[y0:max(0, int(y + .012 * h)), x0:int(x + .09 * h)].astype(np.int16)
        r, g, b = p[..., 0], p[..., 1], p[..., 2]
        mask = ((g > 130) & (g * 5 > r * 9) & (g * 5 > b * 9)).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, max(3, int(.006 * h)) | 1), np.uint8))
        _, _, boxes, middle = cv2.connectedComponentsWithStats(mask, connectivity=4)
        bars = [(bx, cy, bw) for (bx, _, bw, bh, area), (_, cy) in list(zip(boxes, middle))[1:]
                if .053 < bw / h < .062 and .0018 < bh / h < .0075 and area > .6 * bw * bh]
        n = rank_mark(p, *bars[0][:2], h) if len(bars) == 1 else None
        out.append(None if n == 1 and bars[0][2] / h < SHORT else n)
    return out


# The two gold arrows of a 3-star as they look in a window 900 high (13 rows of 20 grey pixels)
GOLD_MARK = np.frombuffer(zlib.decompress(base64.b64decode(
    "eNoBBAH7/mZlZ2ZjZmNVOyIaGR4hFxo2KigkZ2NgYWNoVFAXHUpmSQ8YjdLNzNNkYmJnZ2JTFCWC158vK3nOrIyO"
    "hmNiZGVeUhwef9u1Pxpy26E/DxMTZWhlXUYkEozPqjImjtGpLh4HO6BhXWBRIg1/qJw+KXS3mzMVahInylthRBgf"
    "X496NChhmn46HoKVFDS0W107F0CWgB8eW45vIhhgnpYNJaFfWDgfNXtzLSRIg38zGU17gBIfjWBfSC8WIGJzOhgz"
    "bnEsFjFZGyFpYFpVTTQZLm5lNyInZ24wGR0QLGJiW1dfSjwXLnBxQBwmcHI6FgsZPlRcXVdRTjAZNV1lQxUobWFH"
    "JRoZr/VT3A==")), np.uint8).reshape(13, 20)


def rank_mark(p, x, y, h):
    """The stars, by the mark left of a health bar: one brown arrow, a blue
    diamond or two gold arrows."""
    cut = lambda a, b, up, down: p[max(0, int(y - up * h)):int(y + down * h), max(0, int(x - a * h)):max(0, int(x - b * h))].reshape(-1, 3)
    mark = cut(.0125, .0065, .0014, .0056)
    if not len(mark):
        return 1
    blue = mark[:, 2].mean() - mark[:, 0].mean()
    if blue > 15:
        return 2
    return 3 if blue < -30 and gold_mark(p, x, y, h) else 1


def gold_mark(p, x, y, h):
    """Are those the arrows of a 3-star? Gold alone also shines from effects
    behind a 1-star, and a few pixels of the arrows are easily missed: so the
    whole shape is looked for, a couple of pixels either way."""
    k, row = h / 900, int(y + .5)
    a = p[max(0, row - round(7 * k)):row + round(10 * k), max(0, int(x) - round(25 * k)):max(0, int(x) - round(k))]
    if a.shape[0] < 13 * k or a.shape[1] < 20 * k:
        return False
    a = cv2.resize(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY), (24, 17), interpolation=cv2.INTER_AREA)
    return float(cv2.matchTemplate(a, GOLD_MARK, cv2.TM_CCOEFF_NORMED).max()) > .6


def stars(copies):
    return 3 if copies >= 9 else 2 if copies >= 3 else 1


def bodies(copies):
    """Three copies make one champion with a star more."""
    return copies // 9 + copies % 9 // 3 + copies % 3


def ranks_of(copies):
    """The stars of each champion that so many copies make, best first."""
    return [3] * (copies // 9) + [2] * (copies % 9 // 3) + [1] * (copies % 3)


def changed(old, new):
    """Did this part of the screen change? One digit is enough."""
    if old is None or old.shape != new.shape:
        return True
    return int((np.abs(old.astype(np.int16) - new).max(2) > 45).sum()) > 12


def pick_window(windows, choice=None):
    """windows: [(handle, title, class, width, height, exe)]. Returns a handle."""
    if choice:
        for h, title, cls, *_ in windows:
            if [title, cls] == list(choice):
                return h
    ok = [w for w in windows if w[3] >= 300 and w[4] >= 200
          and "item helper" not in w[1].lower() and "item-helper" not in w[1].lower()
          and not w[2].lower().startswith(NOT_GAME)]
    for test in (lambda w: w[5].lower().startswith("tft"),
                 lambda w: w[2].lower() == GAME_CLASS, lambda w: GAME_TITLE.search(w[1])):
        hits = [w for w in ok if test(w)]
        if hits:
            return max(hits, key=lambda w: w[3] * w[4])[0]
    return None


def norm(s):
    """Lower case letters and digits only, with accents removed, so that
    "Padré" and a reading of "Padre" are the same."""
    return "".join(c for c in unicodedata.normalize("NFKD", s).lower() if c.isalnum())


def match(text, names, cutoff=0.82):
    """Match OCR text to one of the known names ({normalised: original})."""
    t = norm(text)
    if not t:
        return None
    if t in names:
        return names[t]
    t = t.strip("0123456789")
    if t in names:
        return names[t]
    if len(t) < 5:
        return None
    hit = difflib.get_close_matches(t, names, n=1, cutoff=cutoff)
    return names[hit[0]] if hit else None


def similarity(a, b):
    """Overlap of two trait panels ({trait: count})."""
    keys = set(a) | set(b)
    if not keys:
        return 0.0
    lo = sum(min(a.get(k, 0), b.get(k, 0)) for k in keys)
    return lo / sum(max(a.get(k, 0), b.get(k, 0)) for k in keys)


def solve_board(static, panel, owned=(), size=None, max_nodes=30000, teams=False):
    """Which champions produce exactly this trait panel?

    Returns (certain, possible): champions in every matching team, and in at
    least one. Teams using most of the owned champions are preferred.
    (None, None) if nothing fits, for example because of an emblem.

    A champion whose only trait is shared (Akali with K/DA, Aphelios with
    Heartsteel) fits any emblem or extra star of that trait, so it is never
    certain unless owned. The same goes for 5-costs at a low level (size)."""
    shared, stars = static.get("sharedTraits", ()), static.get("starTraits", ())
    panel = {t: n for t, n in panel.items() if t not in shared}
    traits = {k: [t for t in c["traits"] if t not in shared]
              for k, c in static["champions"].items()}
    pool = [k for k, ts in traits.items() if all(t in panel for t in ts)]
    # a star trait showing 4 can be anything from one champion to four
    need = {t: 1 if t in stars else n for t, n in panel.items()}
    owned, best, found, nodes, seen = set(owned), None, [], 0, set()

    def record(team):
        nonlocal best, found
        key = frozenset(team)
        if key in seen or not key:
            return
        seen.add(key)
        score = len(key & owned)
        if best is None or score > best:
            best, found = score, []
        if score == best:
            found.append(key)

    def walk(have, team, out):
        nonlocal nodes
        nodes += 1
        if nodes > max_nodes:
            return
        free = [k for k in pool if k not in team and k not in out
                and all(have[t] < panel[t] for t in traits[k])]
        open_ = [t for t in panel if have[t] < need[t]]
        if not open_:
            record(team)
            options = free                       # only star traits have room left
        else:
            choices = {t: [k for k in free if t in traits[k]] for t in open_}
            if any(len(choices[t]) < need[t] - have[t] for t in open_):
                return
            options = choices[min(open_, key=lambda t: len(choices[t]) - need[t] + have[t])]
        gone = set()
        for k in sorted(options, key=lambda k: k not in owned):
            nxt = dict(have)
            for t in traits[k]:
                nxt[t] += 1
            walk(nxt, team + [k], out | gone)
            gone.add(k)                          # never try the same team twice

    walk({t: 0 for t in panel}, [], frozenset())
    if not found or nodes > max_nodes:
        return None, None
    if teams:                                    # the raw answer, for solve_any
        return found, None
    champs, holders = static["champions"], Counter(t for ts in traits.values() for t in ts)
    sure = {k for k in set.intersection(*map(set, found)) if k in owned or not (
        (len(traits[k]) == 1 and holders[traits[k][0]] > 1)
        or (size and size <= 6 and champs[k].get("cost", 1) >= 5))}
    return sure, set.union(*map(set, found))


def likely(static, teams, owned, level, times=10):
    """Drop the teams that are ten (`times`) times less likely than the best one, going
    by the shop odds. Champions I know I have cost nothing."""
    def chance(team):
        p = 1.0
        for k in team - owned:
            c = static["champions"][k]
            p *= max(ODDS.get(level, ODDS[8])[min(c.get("cost", 1), 5) - 1], .05) * (.5 if c.get("unlock") else 1)
        return p
    top = max(map(chance, teams))
    return [t for t in teams if chance(t) * times >= top]


def solve_hidden(static, panel, more, known, size, max_nodes=25000):
    """The trait list shows nine traits, "2+" below it means two more. Those
    can belong to the champions in the list or to others, like a champion with
    both hidden traits. Returns (teams of exactly this size, all tried)."""
    shared, stars = set(static.get("sharedTraits", ())), static.get("starTraits", ())
    panel = {t: n for t, n in panel.items() if t not in shared}
    need = {t: 1 if t in stars else n for t, n in panel.items()}
    traits = {k: [t for t in c["traits"] if t not in shared] for k, c in static["champions"].items()}
    new = {k: frozenset(t for t in ts if t not in panel) for k, ts in traits.items()}
    pool = [k for k in traits if len(new[k]) <= more]
    pool.sort(key=lambda k: (k not in known, static["champions"][k].get("cost", 1)))
    found, seen, nodes = [], set(), 0

    def walk(have, team, out, hidden):
        nonlocal nodes
        nodes += 1
        if nodes > max_nodes:
            return
        open_ = [t for t in panel if have[t] < need[t]]
        if len(team) == size:
            if not open_ and len(hidden) == more and frozenset(team) not in seen:
                seen.add(frozenset(team))
                found.append(set(team))
            return
        free = [k for k in pool if k not in team and k not in out and len(hidden | new[k]) <= more
                and all(have[t] < panel[t] for t in traits[k] if t in panel)]
        if open_:
            left = size - len(team)
            choices = {t: [k for k in free if t in traits[k]] for t in open_}
            if any(len(choices[t]) < need[t] - have[t] or need[t] - have[t] > left for t in open_):
                return
            free = choices[min(open_, key=lambda t: len(choices[t]) - need[t] + have[t])]
        gone = set()
        for k in free:
            nxt = dict(have)
            for t in traits[k]:
                if t in panel:
                    nxt[t] += 1
            walk(nxt, team + [k], out | gone, hidden | new[k])
            gone.add(k)

    walk({t: 0 for t in panel}, [], frozenset(), frozenset())
    return found, nodes <= max_nodes


def solve_any(static, panel, owned=(), size=None, before=(), more=0):
    """solve_board, but also handles traits that didn't fit in the list (more)
    and one emblem: it adds one to a trait without a champion behind it, so
    try the panel with each trait lowered."""
    if more and size:
        known = set(owned) | set(before)
        teams, complete = solve_hidden(static, panel, more, known, size)
        if teams:
            keep = max(len(f & known) for f in teams)
            teams = likely(static, [f for f in teams if len(f & known) == keep], known, size)
            sure, maybe = set.intersection(*teams), set.union(*teams)
            # not every team was tried: only believe champions I know I have
            return (sure, maybe) if complete else (sure & known, maybe | {None})
        return None, None
    sure, maybe = solve_board(static, panel, owned, size)
    if sure is not None:
        return sure, maybe
    results = []
    for t, n in panel.items():
        less = {**panel, t: n - 1}
        if n == 1:
            del less[t]
        r = solve_board(static, less, set(owned) | set(before), size, max_nodes=4000)
        if r[0] is not None:
            results.append(r)
    if not results:
        return None, None
    keep = max(len(r[0] & set(before)) for r in results)
    results = [r for r in results if len(r[0] & set(before)) == keep]
    return set.intersection(*(r[0] for r in results)), set.union(*(r[1] for r in results))


def find_teams(static, panel, more, size, known, unknown, collab, max_nodes=9000):
    """All teams of exactly this size that give exactly this trait list, with
    at most `unknown` champions I was never seen to own. more: how many traits
    did not fit in the list. (teams, whether everything was tried)"""
    stars, extra = static.get("starTraits", ()), collab or ()
    shared = () if collab else static.get("sharedTraits", ())
    panel = {t: n for t, n in panel.items() if t not in shared}
    traits = {k: [t for t in dict.fromkeys([*c["traits"], *(["Collab"] if k in extra else [])]) if t not in shared]
              for k, c in static["champions"].items() if unknown or k in known}
    need = {t: -(-n // 3) if t in stars else n for t, n in panel.items()}      # three stars each at most
    new = {k: frozenset(t for t in ts if t not in panel) for k, ts in traits.items()}
    pool = [k for k in traits if len(new[k]) <= more]
    pool.sort(key=lambda k: (k not in known, static["champions"][k].get("cost", 1)))
    found, seen, nodes = [], set(), 0

    def walk(have, team, out, hidden, left):
        nonlocal nodes
        nodes += 1
        if nodes > max_nodes:
            return
        open_ = [t for t in panel if have[t] < need[t]]
        if len(team) == size:
            if not open_ and len(hidden) == more and frozenset(team) not in seen:
                seen.add(frozenset(team))
                found.append(set(team))
            return
        free = [k for k in pool if k not in team and k not in out and (left or k in known)
                and len(hidden | new[k]) <= more and all(have[t] < panel[t] for t in traits[k] if t in panel)]
        if len(free) < size - len(team):
            return
        if open_:
            choices = {t: [k for k in free if t in traits[k]] for t in open_}
            if any(len(choices[t]) < need[t] - have[t] or need[t] - have[t] > size - len(team) for t in open_):
                return
            free = choices[min(open_, key=lambda t: len(choices[t]) - need[t] + have[t])]
        gone = set()
        for k in free:
            nxt = dict(have)
            for t in traits[k]:
                if t in panel:
                    nxt[t] += 1
            walk(nxt, team + [k], out | gone, hidden | new[k], left - (k not in known))
            gone.add(k)

    walk({t: 0 for t in panel}, [], frozenset(), frozenset(), unknown)
    return found, nodes <= max_nodes


def with_emblems(static, panel, more, size, known, emblems, extra, collab, budget=None):
    """Boards of only champions I own whose traits, plus at most `extra` new
    emblems, give this list. {team: (the new emblems, how many of mine it leaves
    unused)}. budget: [steps left], shared between calls so a hard board can't
    keep the helper busy; at 0 the answer is not complete."""
    budget = budget if budget is not None else [40000]
    stars = static.get("starTraits", ())
    shared = () if collab else static.get("sharedTraits", ())
    names = [t for t in panel if t not in shared]
    at_of = {t: i for i, t in enumerate(names)}
    need, starred = [panel[t] for t in names], [t in stars for t in names]
    loose = 0 if collab or not more else 1       # Collab may be among the hidden ones
    pool = []
    for u in sorted(known):
        ts = [t for t in dict.fromkeys([*static["champions"][u]["traits"], *(["Collab"] if u in (collab or ()) else [])])
              if t not in shared]
        hidden = frozenset(t for t in ts if t not in at_of)
        if len(hidden) <= more:                  # who alone has more hidden traits can't be on it
            pool.append((u, [at_of[t] for t in ts if t in at_of], hidden))
    if not 0 < size <= len(pool):
        return {}
    # most telling champions first, so impossible boards end early
    pool.sort(key=lambda x: (-len(x[1]), x[0]))
    best_left = [len(x[1]) for x in pool]        # sorted, so the next ones explain the most
    out, total, wide = {}, sum(need), any(starred)
    worn = [0] * len(names)
    hidden_worn = Counter()
    for t in emblems:
        if t in at_of:
            worn[at_of[t]] += 1
        else:
            hidden_worn[t] += 1
    single = [static["traits"].get(t) == [1] or t == "Collab" for t in names]
    have, team = [0] * len(names), []

    def check(hidden):
        new, spare = [], 0
        for i, c in enumerate(need):
            rest = c - have[i]
            if rest and starred[i] and have[i] and c <= 3 * have[i]:
                rest = 0
            if rest > worn[i]:
                if single[i]:
                    return
                new += [names[i]] * (rest - worn[i])
                if len(new) > extra:
                    return
            else:
                spare += worn[i] - rest
        gap = more - len(hidden)                 # hidden traits nobody explains
        gap -= min(gap, loose + sum(1 for t in hidden_worn if t not in hidden))
        if not gap:
            out[frozenset(team)] = new, spare + sum(hidden_worn.values())

    def walk(at, hidden, covered):
        budget[0] -= 1
        left = size - len(team)
        if not left:
            check(hidden)
            return
        if budget[0] < 0 or len(pool) - at < left:
            return
        # even the best champions left could not explain the whole list
        if not wide and total - covered - sum(best_left[at:at + left]) > extra + len(emblems):
            return
        for i in range(at, len(pool) - left + 1):
            u, mine, new = pool[i]
            if new and len(hidden | new) > more or any(have[t] >= need[t] for t in mine):
                continue
            for t in mine:
                have[t] += 1
            team.append(u)
            walk(i + 1, hidden | new if new else hidden, covered + len(mine))
            team.pop()
            for t in mine:
                have[t] -= 1
            if budget[0] < 0:
                return
    walk(0, frozenset(), 0)
    return out


STRANGER = 1.6        # how unlikely a champion is that I never saw arrive, see solve_mine


def solve_mine(static, panel, more, level, known, before=(), emblems=(), collab=None):
    """Which champions of mine give this trait list? Explanations are tried
    from likely to unlikely: champions I own, then those with emblems, then
    one I never saw. Returns (teams that fit, whether they can be trusted,
    the new emblems)."""
    known = set(known)

    # Only champions I own: weigh every way to explain the list. A free spot, a
    # new emblem, an emblem that is not worn and every change since the last
    # clear board make it less likely.
    ways, budget = [], [120000]
    for spots in (0, 1, 2, -1):
        for t, (new, spare) in with_emblems(static, panel, more, level - spots, known, emblems, 3, collab, budget).items():
            moved = len(t ^ set(before)) / 2 if before else 0
            ways.append((1.1 * abs(spots) + (1 if spots < 0 else 0) + 1.5 * len(new) + .6 * spare + .8 * moved,
                         sorted(t), new, 0))
    sure, moved = budget[0] > 0, lambda t: .8 * len(set(t) ^ set(before)) / 2 if before else 0
    lowest = min((x[0] for x in ways), default=99)
    if lowest > STRANGER:                        # carousel, loot: somebody I never saw arrive
        worn = [(panel, more, 0)]
        for t in emblems:                        # with and without the emblems I know of
            worn = [y for p, m, n in worn for y in (
                [({k: v - (k == t) for k, v in p.items() if v - (k == t)}, m, n)] if t in p
                else [(p, m - 1, n)] if m else []) + [(p, m, n + 1)]]
        worn = sorted(worn, key=lambda x: x[2])[:6]
        for unknown in (1, 2, 3):
            if lowest <= STRANGER * unknown or unknown > 1 and any(x[3] for x in ways):
                break
            for p, m, spare in worn:
                for hidden in {m} | ({m - 1} if m and not collab and "Collab" not in panel else set()):
                    found, complete = find_teams(static, p, hidden, level, known, unknown, collab, 2500 // len(worn) + 200)
                    if unknown > 1:
                        sure &= complete
                    ways += [(STRANGER * unknown + .6 * spare + moved(t), sorted(t), [], unknown) for t in found]
        if lowest > STRANGER + 1 and len(known) <= 12:      # and next to a new emblem
            budget = [60000]
            for u, c in static["champions"].items():
                own = [t for t in c["traits"] if t not in static.get("sharedTraits", ())]
                if u not in known and len(own) > 1 and any(t in panel for t in own) and sum(t not in panel for t in own) <= more:
                    rest = {t: n - (t in own) for t, n in panel.items() if n - (t in own)}
                    left = more - sum(t not in panel for t in own)
                    for t, (e, spare) in with_emblems(static, rest, left, level - 1, known, emblems, 2, collab, budget).items():
                        ways.append((STRANGER + 1.5 * len(e) + .6 * spare + moved(t | {u}), sorted(t | {u}), e, 1))
    if not ways:
        return [], False, []
    ways.sort(key=lambda x: (x[0], x[1]))
    near, seen = [], set()
    for x in ways:
        if x[0] < ways[0][0] + .5 and tuple(x[1]) not in seen:
            seen.add(tuple(x[1]))
            near.append(x)
    if any(len(x[1]) == level for x in near):    # as likely: rather a full board than a free spot
        near = [x for x in near if len(x[1]) >= level]
    teams = [set(x[1]) for x in near]
    if len(teams) > 1 and near[0][3]:
        teams = likely(static, teams, known, level, 5)
    # two strangers at once: more likely something I misunderstand
    # neither is an explanation that needs too many coincidences
    # (a board one change away from the last clear one needs less proof)
    limit = 5 if before and len(set(before) - teams[0]) <= 1 else 3.5
    return teams, sure and near[0][3] < 2 and near[0][0] - moved(teams[0]) <= limit, near[0][2] if len(near) == 1 else []


class Game:
    """Everything known about the current game."""

    def __init__(self, static):
        self.static = static
        self.lock = threading.RLock()
        self.names, self.names_try = [], []
        self.games = 0
        self.reset()

    @property
    def room(self):
        """How many champions fit on my board: my level, and what an augment adds."""
        if not self.level:
            return self.level
        e = augments.total(self.taken.key(self.stage))
        return 1 if e.get("solo") else self.level + e["room"]

    def reset(self):
        with self.lock:
            self.goal = None         # comp shown now; changes only for a clearly better one
            self.picks = {}          # champion -> (situation, items shown)
            self.carry_now = self.tank_now = None
            self.locked = None       # comp the player committed to, until he lets go
            self.main = {}           # "carry"/"tank" -> champion the player chose himself
            self.golds = []          # (time, round, gold) of the last seconds
            self.rolled = []         # (time, round) of the last rerolls
            self.shelf = None        # the shop to show, a moment before it is sure
            self.offers, self.slipped = {}, {}   # champion -> when he was last for sale; when his card left its place
            self.settled = False     # the shop was read again since my gold changed
            self.cards = [None] * SHOP_SLOTS     # the shop on screen as last read, bought cards too
            self.xp_paid = 0         # gold spent on XP, from the XP itself
            self.xp_last = None      # (level, xp, needed, round) that was counted up to
            self.unpaid = []         # cards that left the shop, not yet known to be bought
            self.paid = []           # (champion, slot) bought from the shop on screen
            self.hidden = None       # a whole shop that vanished while gold was spent: (cards, gold before)
            self.spent = Counter(), 0.0               # components that left the item bench last, and when
            self.hung = {}           # {(champion, item): (first, last time I saw it on him)}
            self.less = {}           # since when a row of items misses one, per champion
            self.sign = None, 0.0, 0.0           # the game's own sign of a free place: seen now, since when, last look
            self.most = None, 0, 0.0             # places on my board, the most champions seen on them, and when
            self.open_at = None      # since when a place on my board is free for sure
            self.seats = None        # {place: height} of the bars on my bench, when they could be seen
            self.ranked = False      # the stars at the bars can be read
            self.rank_try, self.rank_off = None, False   # they don't agree with the copies I counted
            self.rank_gap = {}       # stars -> how many more champions have them than I count
            self.seats_at = 0.0      # when that was last confirmed
            self.seats_try = (None, 0.0)
            self.field_n = {}        # (my team, level) -> champions counted on the board
            self.got = {}            # champion -> when it was bought or left the board
            self.bought = {}         # champion -> when it was bought
            self.perhaps = set()     # left the shop, but nothing showed that I paid
            self.faced = None        # my bench as it was when the faces there were last named
            self.face_try = None, 0.0
            self.face_team = None    # (my board by its faces, the trait list and level then)
            self.sees = {}           # champion -> copies the picture shows
            self.again = {}          # on my bench while another of him stands on my board -> stars
            self.exact = set()       # those of them that nobody unnamed can be another copy of
            self.unseen = set()      # should be mine, but nobody in the picture is him for sure
            self.face_gone = {}      # champion -> since when he is nowhere
            self.paid_for = {}       # champion on my bench -> when my gold rose by exactly what all of him is worth
            self.benched, self.bench_at = set(), 0.0     # who sat on my bench when I last saw it, and when
            self.grown = None        # since when a 3-star stands there that nobody I count explains
            self.seen_at = {}        # champion -> when his face was last seen, and how many I could name then
            self.rose = 0.0          # when my gold last went up within a round, as a sale makes it
            self.held_for = {}       # champion out of sight but not sold -> (seconds I looked for him, last look)
            self.where, self.where_at = {}, 0.0      # champion on my board -> (x, y, stars) of his bar
            self.new = []            # (champion, when) came to the bench, its bar not yet known
            self.spot = {}           # champion -> (place on the bench, height of its bar there)
            self.left = set()        # sold for sure, until bought again
            self.away = {}           # champion -> since when that place is empty
            self.fresh = []          # (height, when, place) bars that came to the bench, not yet known whose
            self.badges, self.badge_try = {}, {}      # who wears an emblem: {champion: last seen}, {champion: (first, last)}
            self.roll_told = None    # (round, level) I told him to roll in
            self.gold_tip = None     # the roll or save decision of this round
            self.dim = set()         # known by an unclear face only: counted, but no tip names them
            self.looks = {}          # (champion, stars) -> {heights of its bar}
            self.seat_log = []       # (time, champions on the bench) of the last minute
            self.absent = {}         # champion that isn't on the bench -> (since when, bench then)
            self.thin = {}           # champion whose spare copy isn't on the bench -> since when
            self.sale = {}           # maybe sold -> (bench places taken before that, when)
            self.stood_there = 0.0, []       # the last good look: when, [(champion, stars, bench place or None)]
            self.creature = {}       # bar on my board an augment put there: (stars, x, y) -> since when
            self.stood_on = {}       # (champion, stars) on my board -> when last seen there
            self.selling = None      # gold for somebody I saw: [(champion, copies left, his bench places)], when
            self.bench_open = 0.0    # when my bench was last in sight
            self.advised = {}        # champion on my board -> spare copies the tip said to sell
            self.spare_sale = {}     # the same, once gold for it came: (copies, bench places before, when)
            self.way = {"name": None, "before": None, "since": 0, "wait": None, "round": None, "last": None}  # where I am heading
            self.my_name, self.name_votes = "", Counter()
            self.solved, self.solved_level = False, None
            self.team = None         # my exact board, when the traits leave no doubt
            self.free_at = None      # since when it has a free spot
            self.before = set()      # the last board that was clear
            self.ever = set()        # every champion I had this game
            self.stood = set()       # ever on my board
            self.joined = {}         # champion on my board -> since when
            self.emblems = []        # traits my emblems give
            self.solve_key = self.solve_out = self.plain_at = None
            self.solve_own = set()
            self.proof = {}          # emblem or champion -> the trait lists that showed it
            self.doubt = set()       # bought once, but maybe sold since
            self.told = {}           # champion -> seconds it was asked for on the board
            self.collab = None       # who has Collab this game, once that is clear
            self.collab_seen = {}    # champion -> whether its shop card said Collab
            self.streak = self.streak_try = self.no_flame = None     # wins in a row, or losses below zero; since when no flame is seen
            self.removed = set()     # auto-detected units you took away by hand
            self.units = {}          # id -> {count, items, carry, role, manual}
            self.my_traits = {}
            self.components = {}
            self.opponents = {}      # name -> {traits, seen, next, dead}
            self.upgrades = {}              # name -> {champion: stars} from the game's notes
            self.foes = {}                   # name -> what I saw of him in fights and on his board
            self.glimpses, self.fighting = {}, (None, None)      # the same, this round and not sure yet; (round, whom I fight)
            self.owner = "me"        # whose board is on screen
            self.last = None
            self.shown = None        # the panel stored last
            self.stored = None       # and whose it was
            self.unsure = self.force_me = False
            self.hint = None         # (name, time) from a click on the player list
            self.turned = 0.0        # when another board came on screen
            self.more = self.solved_more = 0     # traits that did not fit in the list
            self.shop = [None] * SHOP_SLOTS
            self.shop_try = None
            self.misses = Counter()
            self.augments = []       # names on the choice screen right now
            self.anvil = False       # they are what an anvil offers
            self.taken = augments.Taken()    # those I took, and who has the Bias
            self.aug_misses = 0
            self.level, self.stage = None, None
            self.level_try, self.stage_try = None, None
            self.gold_at = None
            self.gold = self.gold_try = self.xp = self.xp_try = None
            self.health = self.health_try = None
            self.full_at, self.lower = {}, {}    # when all copies I count were last in sight, and since when they aren't
            self.list_hid = None                 # since when something covers my trait list
            self.golden = {}                     # who shows 3 stars although I count fewer copies, and since when
            self.gold_row = {}                   # who wears his items under the 3-star mark, and since when
            self.health_n = self.health_at = 0       # health_at: the round I last read it in
            self.auto_bench = False  # components are read from the screen
            self.bench_try = self.equipped_try = self.marks_try = None
            self.said = {}           # champion -> ("keep" or "sell", round) the tips said last
            self.loose, self.made = {}, {}           # components a moment ago, (champion, item) just built -> when
            self.asked_build = ()                    # (champion, item) the tips say to build
            self.leaving = set()     # champions a tip takes off my board: no item for them
            self.there, self.stand, self.nameless = set(), 0, 0      # seen last: who is on my board, how many are, unknown on the bench
            self.looked = 0.0        # when I last knew the faces on my board and bench
            self.on_sale = set()     # champions my shop has had
            self.board_shown, self.board_next, self.board_flips = None, None, []     # for steady_board
            self.build_shown, self.build_since = None, {}    # for steady_build
            self.denied = {}         # champion on my board whom my trait list rules out -> since when
            self.odd = {}            # champion I didn't expect in the picture -> since when
            self.offered, self.passed = {}, {}   # champion a swap offers -> since which round; those he left out
            self.other = {"locked": None, "name": None, "since": 0.0, "shown": False, "left": {}}   # what fits better
            self.off_board = {}      # champion with items -> since when the board seems to be without him
            self.born_grey = {}      # {name: (first, last)} with a grey picture inside a red ring: alive, his own picture is grey
            self.listed = {}         # who fought for me last, and with how many stars
            self.blank_on = 0        # champions on my board I can't name
            self.kept = set()        # champions whose row of items is covered: theirs all the same
            self.proven, self.claims = {}, {}    # champion -> items I saw on him by his looks; (he, another name) -> since when, last
            self.foes_at = 0.0      # when an enemy was last on my board
            self.wears_at = {}       # champion -> place and stars when I last saw items on him
            self.second = {}         # second carry and second tank shown last
            self.told_builds = {}    # champion -> items the window shows for this comp
            self.fewer = 0.0, 0.0    # since when fewer items are seen, and when last
            self.gone = Counter()    # readings of the list without this player

    def see_names(self, names):
        """Player names read off the player list.
        Your own row shows no name, so these are all opponents."""
        with self.lock:
            names = list(dict.fromkeys(names))
            if len(names) < 4:                   # the damage tab is open, not the list
                return
            both = [n for n in names if n in self.names_try]
            if len(both) == len(names) == 7:     # the whole list, twice: that is the lobby
                old = {norm(x): x for x in self.names}
                kept = [match(n, old, .75) or n for n in names]
                if len(set(kept)) == 7:
                    if self.names and sum(n in self.names for n in kept) <= 2 < len(self.names):
                        self.reset()
                    self.names, self.names_try = kept, names
                    for gone in set(self.opponents) - set(kept):
                        del self.opponents[gone]
                    if self.owner != "me" and self.owner not in kept:
                        self.owner = "me"
                    return
            self.names_try = names
            same = {norm(n) for n in both if match(n, {norm(x): x for x in self.names}, .7)}
            if len(both) >= 5 and len(same) <= 2 and self.names:
                self.reset()                     # different lobby: new game
                self.names = []
            for n in both:
                if len(self.names) < 7 and not any(
                        difflib.SequenceMatcher(None, norm(n), norm(x)).ratio() > .75
                        for x in self.names):
                    self.names.append(n)

    def see_them(self, who, found, now=None):
        """Opponents' champions seen in one picture, [(champion, stars, how sure)]. who: None in a fight
        until his name is read. What is sure enough by now replaces what I saw of that player before."""
        with self.lock:
            if who is None and self.fighting[0] == self.stage:
                who = self.fighting[1]
            g = self.glimpses.get(who)
            if g is None or g["round"] != self.stage:
                g = self.glimpses[who] = {"round": self.stage, "looks": {}, "n": 0}
            g["n"] += 1
            now = now or g["n"] * 2. * enemies.NEAR            # no time given: a picture of its own
            for champ, stars, *p in found:
                g["looks"].setdefault(champ, []).append((now, p[0] if p else enemies.SURE, stars))
            if who is not None:
                self._believe(who)

    def facing(self, who):
        """The name of the one I'm fighting this round. What I saw so far was his."""
        with self.lock:
            if self.fighting == (self.stage, who):
                return
            self.fighting, g = (self.stage, who), self.glimpses.pop(None, None)
            if g and g["round"] == self.stage:
                old = self.glimpses.get(who)
                if old and old["round"] == self.stage:
                    for champ, looks in old["looks"].items():
                        g["looks"].setdefault(champ, []).extend(looks)
                self.glimpses[who] = g
                self._believe(who)

    def _believe(self, who):
        """Names for that player: who was seen clearly, or often enough."""
        g, rec = self.glimpses[who], self.foes.setdefault(who, {"units": {}})
        sure = {}
        for champ, looks in g["looks"].items():
            if enemies.believed([(t, p) for t, p, _ in looks]):
                # Stars count once enough pictures show them: one misread mark made a 1-star nine copies
                enough = lambda s: sum(x >= s for _, _, x in looks) >= enemies.LOOKS + (s == 3)
                sure[champ] = max(s for s in (1, 2, 3) if s == 1 or enough(s))
        if sure:
            if g.get("had") is None:             # what his damage list said is worth keeping for a while
                g["had"] = rec["units"] if rec.get("listed") and self.stage and self.stage[0] - rec["listed"][0] < 2 else {}
            rec["units"] = {**g["had"], **sure}

    def see_my_list(self, found):
        """Who fought for me last, [(champion, stars)], from my own damage list. It can be a shop visit
        old, so it only fills in what I don't see: copies I missed, or who stands there without a name."""
        with self.lock:
            if len(found) < 4 or self.owner != "me" or self.unsure:
                return
            self.listed = dict(found)
            on = (self.team or set()) | self.there
            for k, s in found:
                u, at = self.units.get(k), self.where.get(k)
                if u and not u["manual"] and k in on and s > stars(u["count"]) and not (at and at[2] < s):
                    u["count"] = 3 ** (s - 1)
                    self.lower.pop(k, None)
                elif not u and self.blank_on and k not in self.removed and k not in self.left and self._shows(k) \
                        and all(t in self.my_traits for t in self.static["champions"][k]["traits"]):
                    self.units[k] = {"count": 3 ** (s - 1), "items": [], "carry": None, "role": None, "manual": False, "auto": False}
                    self.misses[k] = 0

    def see_list(self, who, found, health=None):
        """All who fought for that player, [(champion, stars)], from the damage list. Nothing is guessed there."""
        with self.lock:
            if len(found) >= 3 and self.stage:
                rec = self.foes.setdefault(who, {"units": {}})
                rec.update(units=dict(found), listed=self.stage)
                if who in self.glimpses:
                    self.glimpses[who]["had"] = dict(found)
            if health is not None and health <= 0:
                self.gone[who] = 8
                o = self.opponent(who)
                o["dead"] = o["auto_dead"] = True

    def see_upgrades(self, notes):
        """Somebody else's new 2 or 3-star, as the game announced it."""
        with self.lock:
            known = {norm(n): n for n in self.names}
            for who, champ, stars, *_ in notes:
                who = match(who, known, .7) or (who if len(self.names) < 7 else None)
                if who and who != self.my_name:
                    have = self.upgrades.setdefault(who, {})
                    have[champ] = max(stars, have.get(champ, 0))

    @staticmethod
    def blank():
        return {"traits": {}, "units": [], "seen": None, "next": False, "dead": False}

    def opponent(self, name):
        return self.opponents.setdefault(name, self.blank())

    def click(self, name, now=None):
        """now is when the button went down, not when we got the lock."""
        now = now or time.time()
        with self.lock:
            if name != "me":
                name = next((n for n in self.names if norm(n) == norm(name)), name)
            self.hint = (name, now)

    # -- trait panel ------------------------------------------------------
    def look(self, owner, now=None):
        """The game's own marks say whose board is on screen (None: a board
        of somebody else, name not readable yet)."""
        with self.lock:
            self.hint, self.unsure = None, owner is None
            if owner and owner != self.owner:
                self.owner, self.turned, self.last = owner, now or time.time(), None

    def see_board(self, traits, confirmed=False, now=None, more=0):
        """A panel reading of self.owner's board. confirmed: the picture did
        not move since the last reading. True: read it again right away."""
        now = now or time.time()
        with self.lock:
            if not traits or self.unsure:
                return False
            self.more = more
            steady = confirmed or self.last == traits
            self.last = dict(traits)
            if not steady:
                return True
            if traits == self.shown and self.stored != self.owner and now - self.turned < 1:
                return True                      # still the panel of the board before
            self._store(traits, now)
        return False

    def see_traits(self, traits, started=None, now=None, visible=None):
        """Called for each reading of the panel; works out whose it is.
        visible() returns the names floating above the board, "me" for mine.
        Returns True when the panel should be read again right away.

        A board saved under the wrong player is worse than no board, so
        without evidence nothing is stored."""
        now = now or time.time()
        started = started or now
        if not traits:
            return False
        with self.lock:
            # Two equal readings in a row, so animations and half-loaded
            # panels are never stored
            steady = self.last == traits
            self.last = dict(traits)
            if not steady:
                return True
            hint = self.hint
            if hint:
                waited = started - hint[1]
                if waited < 0.6 or (waited < 2.5 and traits == self.shown and hint[0] != self.owner):
                    return True                  # the clicked board is still loading
                if waited > 8:
                    hint = self.hint = None
            elif traits == self.shown:
                self.unsure = False
                self._store(traits, now)         # same board as before
                return False
        # Reading names is slow, so the lock is not held meanwhile
        names = visible() if visible else set()
        with self.lock:
            if self.hint != hint:                # clicked meanwhile: start over
                return True
            self.hint = None
            owner = self._whose(traits, names, hint and hint[0])
            self.unsure = owner is None
            if owner:
                self.owner = owner
                self._store(traits, now)
        return False

    def _whose(self, traits, names, clicked):
        """The owner of the panel, or None when it can't be told."""
        if self.force_me:                        # "This is my board" was pressed
            self.force_me = False
            return "me"
        if len(names) == 1:
            name = next(iter(names))
            if name == "me" and clicked and clicked != "me" and not self._fits_me(traits):
                return clicked                   # I'm visiting the clicked player
            if (name != "me" and not clicked and self.owner == "me" and self.my_traits
                    and similarity(self.my_traits, traits) >= .8):
                return "me"                      # a fight at my place, my name hidden
            return name
        old = self.my_traits if self.owner == "me" else (
            self.opponents.get(self.owner, {}).get("traits") or {})
        if names:                                # a fight: two names on screen
            if clicked in names:
                return clicked
            if self.owner in names and similarity(old, traits) >= .5:
                return self.owner
            return "me" if "me" in names and self._fits_me(traits) else None
        if clicked:
            return clicked
        if self.owner != "me" and similarity(old, traits) >= .7:
            return self.owner
        return "me" if self._fits_me(traits) else None

    def _fits_me(self, traits):
        """Could this be my own board after a few changes?"""
        if not self.my_traits or similarity(self.my_traits, traits) >= .5:
            return True
        mine = set(self.fielded())
        maybe = solve_any(self.static, traits, before=list(self.units))[1] or set()
        return len(mine) >= 2 and len(maybe & mine) * 2 > len(mine)

    def vote_name(self, texts):
        """My own name is the one that keeps showing above my board."""
        with self.lock:
            if self.owner != "me" or self.my_name:
                return
            self.name_votes.update(t for t in texts if not match(
                t, {norm(n): n for n in self.names}, .75))
            top = self.name_votes.most_common(2)
            if top and top[0][1] >= 5 and (len(top) == 1 or top[0][1] >= 2 * top[1][1]):
                self.my_name = top[0][0]

    def see_collab(self, champion, has):
        """What a shop card said. Once one group is left, everybody is known."""
        with self.lock:
            self.collab_seen[champion] = has
            yes = {u for u, h in self.collab_seen.items() if h}
            left = [set(c) for c in self.static.get("collabs", ()) if yes <= set(c)]
            sure = [c for c in left if not any(u in c for u, h in self.collab_seen.items() if not h)]
            if yes and len(sure or left) == 1 and self.collab is None:
                self.collab = set((sure or left)[0]) | {"Sona"}
                self.solved_level = None         # solve my board again with this

    def see_streak(self, n):
        with self.lock:
            # Something covers the flame at times, and then it looks as if there was none
            self.no_flame = (self.no_flame or time.time()) if n == 0 else None
            if n is not None and n == self.streak_try and (n or not self.streak or time.time() - self.no_flame > 12):
                self.streak = n
            self.streak_try = n

    def _own(self):
        return {k for k, u in self.units.items() if not u.get("auto")}

    def _infer_mine(self, traits):
        """Fill in my board from my trait panel, whatever the shop showed."""
        self.solve_own = self._own()
        self.ever |= {k for k, u in self.units.items() if not u.get("auto")}
        self.ever |= {k for k, t in self.joined.items() if time.time() - t > 15}   # stood there for long
        old = self.solve_key
        args = (sorted(traits.items()), self.more, self.room, sorted(self.ever - self.removed),
                sorted(self.perhaps), sorted(self.before), sorted(self.emblems), sorted(self.collab or ()))
        if args != self.solve_key:               # the same question has the same answer
            self.solve_key = args
            self.solve_out = solve_mine(
                self.static, traits, self.more, self.room, self.ever - self.removed,
                self.before, self.emblems, self.collab) if self.room else ([], False, [])
            # Only the level went up, the list is the same: the same champions
            if (old and self.team and self.room and args[:2] == old[:2] and old[2] == self.room - 1 == len(self.team)
                    and all(time.time() - self.joined.get(k, time.time()) > 3 for k in self.team)):
                self.solve_out = [set(self.team)], True, []
            # Somebody I was never seen to own: rather one that left the shop unnoticed
            own, soft = self.ever - self.removed, self.perhaps - self.ever - self.removed
            teams, trust, _ = self.solve_out
            if soft and self.room and not (trust and len(teams) == 1 and set(teams[0]) <= own):
                again = solve_mine(self.static, traits, self.more, self.room, own | soft, self.before, self.emblems, self.collab)
                if again[1] and len(again[0]) == 1 and set(again[0][0]) <= own | soft:
                    self.solve_out = again
        teams, trust, emblem = self.solve_out
        self.team = set(teams[0]) if len(teams) == 1 and trust else None
        self.solved = bool(teams) and trust
        sure = set.intersection(*teams) if self.solved else set()
        maybe = set.union(*teams) if self.solved else set()
        if not self.solved:                      # started mid-game: nothing I saw myself
            got, may = solve_any(self.static, traits, self.ever - self.removed, size=self.room,
                                 before=self.before, more=self.more)
            if got is not None:
                self.solved, sure, maybe = True, got, may
                if got == may and len(got) == self.room:
                    self.team = set(got)
        if self.team:
            for k in self.before - self.team:    # on the bench now, or sold
                self.got[k] = time.time()
                self.new.append((k, time.time()))
            self.before = set(self.team)
            # An emblem or a champion I never saw is believed for good once two
            # different trait lists ask for it
            panel = tuple(sorted(traits.items()))
            for e in emblem:
                self.proof.setdefault("emblem " + e, set()).add(panel)
                if len(self.proof["emblem " + e]) >= 2 and e not in self.emblems:
                    self.emblems.append(e)
            for k in self.team:
                if self.units.get(k, {}).get("auto"):
                    self.proof.setdefault(k, set()).add(panel)
                    if len(self.proof[k]) >= 2:
                        self.units[k]["auto"] = False
            self.joined = {k: self.joined.get(k, time.time()) for k in self.team}
            self.stood |= self.team
            self.ever |= {k for k in self.team if not self.units.get(k, {"auto": True}).get("auto")}
            self.doubt -= self.team              # there they are
            self.left -= self.team
        if not self.solved:                      # keep what still fits the panel
            sure = {k for k, u in self.units.items() if u.get("auto")
                    and all(t in traits for t in self.static["champions"][k]["traits"])}
        for uid, u in self.units.items():        # dropped later, if it stays away
            if u.get("auto") and not u["items"] and uid not in self.main.values():
                self.misses[uid] = 0 if uid in sure else 4
        for uid in sorted(sure):                 # the same order every time: ties between two carries follow it
            if uid not in self.units and uid not in self.removed:
                self.units[uid] = {"count": self._from_hidden(uid), "items": [], "carry": None, "role": None,
                                   "manual": False, "auto": True}
        if self.solved:
            for uid in self.units:               # owned but not fielded: on the bench
                self.misses[uid] = 0 if uid in maybe else 4
        # The same trait list as when I saw who stands there
        if self.face_team and self.face_team[1] == (traits, self.level) and self.face_team[0] <= set(self.units):
            self._stand(self.face_team[0])

    def _their_board(self, traits):
        """Who stands on somebody else's board, from the trait list. With traits the list has
        no room for ("2+"), the board has to be tried at sizes near my own level."""
        sure = solve_any(self.static, traits)[0]
        level = self.level or 7
        for size in (level, level + 1, level - 1) if not sure and self.more else ():
            sure = solve_any(self.static, traits, size=size, more=self.more)[0]
            if sure:
                break
        return sorted(sure or [])

    def _unused(self, traits):
        """Forget emblems when the champions alone explain the list exactly:
        misread once, or no longer worn. A real one is believed again."""
        now, champs, shared = time.time(), self.static["champions"], self.static.get("sharedTraits", ())
        plain = Counter(t for k in self.team for t in champs[k]["traits"] if t not in shared)
        if self.emblems and not self.more and plain == Counter({t: n for t, n in traits.items() if t not in shared}):
            self.plain_at = self.plain_at or now
            if now - self.plain_at > 10:
                self.emblems = []
                self.proof = {k: v for k, v in self.proof.items() if not k.startswith("emblem ")}
        else:
            self.plain_at = None

    def _covered_list(self, traits, now):
        """A tooltip over my trait list leaves a few rows of it. Nobody left my board, and still
        half of who was just seen there would have traits that are gone."""
        old, shared = self.my_traits, self.static.get("sharedTraits", ())
        on = set(self.where) if now - self.where_at < LIST_HID else set()
        lost = {k for k in on if any(t in old and t not in traits for t in self.static["champions"][k]["traits"] if t not in shared)}
        if len(set(traits) - set(old)) > 1 or len(traits) >= len(old) or len(lost) < 2 or 2 * len(lost) < len(on):
            self.list_hid = None
            return False
        self.list_hid = self.list_hid or now
        return now - self.list_hid < LIST_HID

    def _store(self, traits, now):
        if self.owner == "me" and self._covered_list(traits, now):
            return
        self.shown, self.stored = dict(traits), self.owner
        if self.owner == "me":
            if (traits != self.my_traits or (self.level, self.more) != (self.solved_level, self.solved_more)
                    or self.solve_key and (sorted(self.emblems), sorted(self.perhaps)) != (self.solve_key[6], self.solve_key[4])
                    or self._own() - self.solve_own and not (self.team and self.team <= self.solve_own)):
                # the last: bought since then, which may tell a board I couldn't make out
                self.solved_level, self.solved_more = self.level, self.more
                self._infer_mine(traits)
            self.my_traits = dict(traits)
            if self.team:
                self._unused(traits)
            if self.solved:
                return
            for uid, u in self.units.items():
                # a fielded champion shows all its traits, unless the list is full
                shared = self.static.get("sharedTraits", ())
                need = any if len(traits) >= 9 else all
                on = need(t in traits for t in self.static["champions"][uid]["traits"]
                          if t not in shared)
                self.misses[uid] = 0 if on else self.misses[uid] + 1
            return
        o = self.opponent(self.owner)
        if o["traits"] != traits or not o["units"]:
            o["units"] = self._their_board(traits)
        o["traits"], o["seen"] = dict(traits), now

    def see_stage(self, stage, level, xp=None, gold=None):
        """All need two equal readings: one misread must not end the game."""
        level = level if level and level <= 10 else None        # "Lvl. 7" can run into the XP beside it
        with self.lock:
            if stage and stage == self.stage_try:
                if stage[0] == 1 and self.stage and self.stage[0] >= 2:
                    self.reset()                 # back at stage 1: new game
                    self.games += 1
                    self.names, self.names_try = [], []
                self.stage = stage
            self.stage_try = stage or self.stage_try
            if level and level == self.level_try:
                if level != self.level:
                    self.xp = None               # belongs to the old level
                self.level = level
            self.level_try = level or self.level_try
            if xp and xp == self.xp_try and level:
                self._count_xp(level, *xp)
            if gold is not None and gold == self.gold_try:
                if gold != self.gold:
                    self.settled = False
                if self.gold is not None and gold > self.gold and self.stage == self.gold_at:
                    self.rose = time.time()
                    self.sold(gold - self.gold)
                self.gold, self.gold_at = gold, self.stage
                self.golds = [x for x in self.golds if time.time() - x[0] < 10][-60:] + [(time.time(), self.stage, gold, self.xp_paid)]
                self._paid()
            self.gold_try = gold
            if xp and xp == self.xp_try:
                self.xp = xp
            self.xp_try = xp

    def _count_xp(self, level, have, need):
        """4 gold buys 4 XP. The game itself gives 2 when a round begins."""
        old, self.xp_last = self.xp_last, (level, have, need, self.stage)
        if old and old[3] == self.stage and old != self.xp_last:
            more = have - old[1] if level == old[0] else old[2] - old[1] + have if level == old[0] + 1 else 0
            self.xp_paid += max(0, more) // 4 * 4

    def sold(self, gain):
        """More gold in the middle of a round: a champion on the bench that is
        worth exactly this was perhaps sold, so don't count on it."""
        self._selling(gain)
        worth = {}
        for k in self.benched & set(self.units) - self.there:
            c, n = self.static["champions"][k]["cost"], self.units[k]["count"]
            worth[k] = c * n - (c > 1) * sum(n // 3 ** i % 3 for i in (1, 2))
        # all of him, or the only two who make it together. If the next look doesn't show them they are sold
        ways = [(k,) for k in worth if worth[k] == gain] or [w for w in combinations(worth, 2) if sum(worth[k] for k in w) == gain]
        for w in ways if len(ways) == 1 or ways and len(ways[0]) == 1 else ():
            self.paid_for.update(dict.fromkeys(w, time.time()))
        for k, u in self.units.items():
            # Whom I know by his face I see leave: gold from an orb or a won fight is no sale of his
            if self.misses[k] >= 4 and not u["manual"] and not (self.faced is not None and k in self.sees):
                cost, n = self.static["champions"][k]["cost"], u["count"]
                if gain in {cost, cost * n, cost * n - 1}:
                    if k not in self.doubt and self.seats is not None:
                        self.sale[k] = len(self.seats), time.time()
                    self.doubt.add(k)
        # He did what the tip said: gold for exactly that spare copy. It counts
        # as sold when a place on the bench goes empty too
        for k, n in self.advised.items():
            u = self.units.get(k)
            if self.seats is None or not u or u["manual"] or k not in (self.team or ()):
                continue
            cost = self.static["champions"][k]["cost"]
            for p in (1, 3, 9, n):
                if p <= n < u["count"] and gain == cost * p - (p >= 3 and cost > 1):
                    self.spare_sale[k] = p, len(self.seats), time.time()
                    return

    def _selling(self, gain):
        """Who of those I saw on my bench a moment ago is worth exactly this gold, one or up to three together.
        They are sold for sure once their places are empty, or when a fight hides the bench before I can
        look and there is only one way to make this gold."""
        now, (then, bars) = time.time(), self.stood_there
        if now - then > SOLD_IN:                 # too much can have happened since
            return
        worth = {}
        # Somebody who left my board just before this look may be whom the gold is for
        for k, n, seat in [b for b in bars if b[2] is not None] + [(k, n, None) for (k, n), t in self.stood_on.items() if now - t <= SOLD_IN]:
            u = self.units.get(k)
            if u and not u["manual"] and 3 ** (n - 1) <= u["count"] and self.got.get(k, 0) < then:
                c = self.static["champions"][k]["cost"]
                worth[k, n, seat] = c * 3 ** (n - 1) - (c > 1 < n)        # from the board too: then it isn't clear who it was
        ways = [w for n in (1, 2, 3) for w in combinations(worth, n) if sum(worth[b] for b in w) == gain
                and (n == 1 or all(seat is not None for *_, seat in w))]
        if ways:
            self.selling = ways, now

    def _sold_now(self, bars):
        """They are gone: [(champion, stars, bench place)]."""
        for k, n, _ in bars:
            if k in self.units and self.got.get(k, 0) < self.selling[1]:
                left = self.units[k]["count"] - 3 ** (n - 1)
                if left > 0:
                    self.units[k]["count"] = left
                else:
                    self._forget(k)
        self.stood_there = self.stood_there[0], [b for b in self.stood_there[1] if b not in bars]
        self.selling = None

    def _forget(self, k):
        del self.units[k]
        for old in (self.face_gone, self.proof, self.spot, self.sale):
            old.pop(k, None)
        for old in (self.ever, self.perhaps, self.doubt, self.benched):
            old.discard(k)
        self.left.add(k)

    def _check_sale(self, seats, now, field=0):
        """seats: the bench places taken, or None when the bench can't be seen."""
        if seats is not None:
            self.bench_open = now
        if not self.selling:
            return
        (ways, t), who = self.selling, lambda ways: {tuple(sorted(b[:2] for b in w)) for w in ways}
        if seats is not None:
            # Who went to my board or to another place on the bench isn't sold: then one bar more stands there
            fewer = field <= self.stand and len(self.faced or ()) - len(seats)
            gone = [w for w in ways if all(seat is None or seat not in seats for *_, seat in w)]
            if gone and len(who(gone)) == 1 and all(seat is not None for *_, seat in gone[0]) and fewer == len(gone[0]):
                self._sold_now(gone[0])
            elif now - t > 1.5:
                self.selling = None              # they all sit where they sat: gold from elsewhere
        elif now - t > 1:
            if len(who(ways)) == 1 and all(seat is not None for *_, seat in ways[0]) and t - self.bench_open < 2:       # sold at the last moment: the fight came first
                self._sold_now(ways[0])
            self.selling = None

    def advise_sale(self, spare):
        """The spare copies the window says to sell now: {champion on my board: copies}."""
        with self.lock:
            self.advised = dict(spare)

    def see_bars(self, seats, field, ranks=None, now=None):
        """The bench as the picture shows it: the hard limit for whom I can own."""
        now = now or time.time()
        with self.lock:
            # No bars at all is a fight, unless the whole team stands there unhurt
            if not self.level or not seats and field < self.room and not self.has_place(now):
                self.seats_try = (None, now)
                self._check_sale(None, now)
                return
            self._check_sale(seats, now, field)
            # Gold for exactly him, and his place on the bench is empty
            for u, (k, y, _) in list(self.spot.items()):
                if u in self.sale and now - self.sale[u][1] < 2.5 and k not in seats:
                    self.left.add(u)
                    self.doubt.add(u)
                    del self.sale[u], self.spot[u]
                    self.away.pop(u, None)
            if (seats, field) != self.seats_try[0]:
                self.seats_try = ((dict(seats), field), now)
                return
            old, waited = self.seats, now - self.seats_try[1]
            # fewer than before can be a covered bar or a champion in my hand
            # and the bench is hidden for a moment before the first blow of a fight
            if waited < (5 if not seats else .25 if old is None or set(old) <= set(seats) else 1.5):
                return
            if old is not None:
                left = list(old.values())
                for k, y in seats.items():
                    same = next((z for z in left if abs(y - z) < .0013), None)
                    if same is None:
                        self.fresh.append((y, now, k))
                    else:
                        left.remove(same)
                if not self.faces_hold(seats):
                    self._spots(old, seats, now)
            self._who()
            self.seats, self.seats_at = dict(seats), now
            self.ranked = ranks is not None
            if not self.faces_hold():
                self._ranks(ranks, field, now)
            self.seat_log = [x for x in self.seat_log if now - x[0] < 100] + [(now, len(seats))]
            if self.team:
                self.field_n[frozenset(self.team), self.level] = field
            for k, (p, n, t) in list(self.spare_sale.items()):
                if k not in self.units or now - t > 8:
                    del self.spare_sale[k]
                elif len(seats) < n:
                    self.units[k]["count"] = max(1, self.units[k]["count"] - p)
                    del self.spare_sale[k]
            for k, (n, t) in list(self.sale.items()):
                if now - t > 8:
                    del self.sale[k]
                elif now - t > 1 and len(seats) >= n:      # nobody left the bench: the gold came from elsewhere
                    self.doubt.discard(k)
                    del self.sale[k]
            if self.team is None or self.faces_hold():
                return
            self.doubt |= self.left - self.team
            gone = self.missing()
            # Gone for a few seconds is sold, also when the bench fills up later.
            # Only a covered bar that comes back clears it
            self.absent = {k: x for k, x in self.absent.items() if k in self.units and k not in self.team
                           and self.got.get(k, 0) < x[0] and (k in gone or len(seats) <= x[1])}
            self.absent.update((k, (now, len(seats))) for k in gone if k not in self.absent)
            for k, x in self.absent.items():
                if now - x[0] > 1:
                    self.doubt.add(k)
                    self.sale.pop(k, None)
            # A spare copy of somebody on the board that isn't there either
            thin = {k for k in self.team if k in self.units and self.units[k]["count"] > 1 and self.units[k]["count"] % 3
                    and self.got.get(k, 0) < now - 1.5 and not self.units[k]["manual"] and self._no_bar(k, 1)}
            self.thin = {k: self.thin.get(k, now) for k in thin}
            for k, t in list(self.thin.items()):
                if now - t > 1:
                    n = self.units[k]["count"]
                    self.units[k]["count"] = max(1, n - n % 3)
                    del self.thin[k]

    def _shows(self, k):
        """What one champion adds to my trait list."""
        shared = self.static.get("sharedTraits", ())
        return {t: 1 for t in self.static["champions"][k]["traits"] if t in self.my_traits and t not in shared}

    def _lack(self, team):
        """How many of each trait on my list these champions leave open."""
        n, shared = Counter(t for k in team for t in self._shows(k)), self.static.get("sharedTraits", ())
        n.update(self.emblems)
        return {t: c - n[t] for t, c in self.my_traits.items() if t not in shared and isinstance(c, int) and c > n[t]}

    def _copies_hid(self, k, now):
        """Fewer copies of him in sight, and my gold didn't go up since they all were: something is
        in front of them. Not for long, since gold can be spent in the same moment."""
        then = self.full_at.setdefault(k, now)
        return self.rose < then - 3 and now - self.lower.setdefault(k, now) < COPY_HID

    def _behind(self, k, lack, named, now):
        """Nowhere to be seen, and still mine: a tooltip or a fight hides him. Nobody is sold
        without my gold going up, and who was on my board is still counted in my trait list.
        named: how many I can name now. As many as with him: then he was a misread somebody else."""
        seen, then = self.seen_at.get(k, (None, 0))
        if seen is None or self.rose > seen - .5 or named >= then:
            return False
        was = k in (self.team or self.before or ())
        if was and (self.has_place(now) or self._shows(k) and not any(t in lack for t in self._shows(k))):
            return False
        spent, last = self.held_for.get(k, (0.0, now))
        spent += min(now - last, 2)              # a fight in between is no time I looked for him
        self.held_for[k] = spent, now
        return spent < (HELD if was else HELD / 2)

    def _hidden(self, own, lack, free):
        """Who of these stands behind something, when up to three of them together
        make up exactly the traits nobody in sight accounts for. Empty: can't tell."""
        for n in range(1, min(3, free) + 1):
            ways = [c for c in combinations(own, n) if sum((Counter(self._shows(k)) for k in c), Counter()) == Counter(lack)]
            if ways:
                return set(ways[0]) if len(ways) == 1 else set()
        return set()

    def stale(self, now):
        """A fight, or something in front of the board: I haven't seen my champions
        for a while, so nothing is said about moving or selling them."""
        with self.lock:
            return self.faced is not None and now - self.looked > 8

    def _denied(self, bars, now):
        """My trait list knows better than a face: whoever has a trait it doesn't show
        isn't on my board, nor is one more than it counts. With a moment's patience,
        because the list is read a little later than the board."""
        shared, n, no = self.static.get("sharedTraits", ()), self.my_traits, set()
        if n and not self.more and all(isinstance(c, int) for c in n.values()):
            on = {b["name"]: b.get("far", 0) for b in bars if b["name"] and b["seat"] is None}
            has = {k: [t for t in self.static["champions"][k]["traits"] if t not in shared] for k in on}
            no = {k for k in on if any(t not in n for t in has[k])}
            for t, c in n.items():
                with_ = sorted((k for k in on if t in has[k] and k not in no), key=lambda k: -on[k])
                no |= set(with_[:max(0, len(with_) - c)])
        # The list is misread at times, a clear face is not
        self.denied = {k: self.denied.get(k, now) for k in no if on[k] > CLEAR}
        no = {k for k in self.denied if now - self.denied[k] >= 2}
        return [{**b, "name": None, "isnt": b["isnt"] | {b["name"]}} if b["name"] in no and b["seat"] is None else b for b in bars]

    @staticmethod
    def _same_bar(b, c):
        return abs(b["x"] - c[1]) < .02 and abs(b["y"] - c[2]) < .02

    def _paid_out(self, k, now):
        """My gold rose by exactly his price since I last saw him."""
        return self.paid_for.get(k, 0) >= self.seen_at.get(k, (now, 0))[0]

    def _odd(self, bars, now):
        """A name can be misread, and that shows: somebody appears whom I never bought,
        or one more of B while an A is gone. Such a name counts as unread until it
        has stayed longer than a misreading does."""
        n = Counter()
        for b in bars:
            if b["name"]:
                n[b["name"]] += 3 ** (b["stars"] - 1)
        fresh = lambda k: self.got.get(k, 0) >= now - 2.5
        # also when only one of several copies is gone: the second one may sit on the bench
        gone = {k for k, u in self.units.items() if n.get(k, 0) < u["count"] and not u["manual"] and not fresh(k)
                and not (not n.get(k) and self._paid_out(k, now))}
        odd = {k for k, c in n.items() if k not in self.units
               or gone and c > self.units[k]["count"] and not self.units[k]["manual"] and not fresh(k)}
        # A face that clearly shows somebody I own is no misreading, whoever else is out of sight
        odd -= {k for k in odd if k in self.units and max(b.get("far", 9) for b in bars if b["name"] == k) <= .6}
        # nor one that fairly clearly does, with a clear one beside him and everybody else only not recognised
        if len(gone) <= sum(not b["name"] for b in bars):
            far = {k: sorted(b.get("far", 9) for b in bars if b["name"] == k) for k in odd}
            odd -= {k for k, f in far.items() if k in self.units and len(f) > 1 and f[0] <= .6 and f[-1] <= CLEAR}
        self.odd = {k: self.odd.get(k, now) for k in odd}
        # The program doesn't know every face, and takes one it doesn't know for the
        # nearest it does. So somebody my shop never had needs a clear match, and one
        # who has to be unlocked can't be mine at all
        far = lambda k: min(b.get("far", 0) for b in bars if b["name"] == k)
        near = lambda k: min(b.get("far", 9) for b in bars if b["name"] == k) <= .6
        never = {k for k in odd if k not in self.units and k not in self.on_sale
                 and (self.static["champions"][k].get("unlock") or far(k) > CLEAR)}
        wait = never | {k for k in odd if now - self.odd[k] < (SOON if self._offered(k, now, near(k)) and far(k) <= CLEAR else ODD)}
        if not wait:
            return bars
        # Nobody is missing for sure meanwhile, but whom I got the gold for
        self.face_gone = {k: t for k, t in self.face_gone.items() if self._paid_out(k, now)}
        return [{**b, "name": None, "isnt": set()} if b["name"] in wait else b for b in bars]

    def _offered(self, k, now, near):
        """Could I just have bought him? He is new to me and his card left its place in the
        shop, or he was in this shop or the one before and looks just like him (near)."""
        return k not in self.units and now - max(self.slipped.get(k, 0), self.offers.get(k, 0) if near else 0) < 90   # a fight may lie in between

    def pass_by(self, put, rnd):
        """put: {champion: stars} the swap tip names. Whoever it named for two whole
        rounds without him doing it is not offered again until he has more stars."""
        with self.lock:
            for k in put:                        # [first round, last round it was offered]
                first, last = self.offered.get(k, (rnd, rnd))
                self.offered[k] = (first if rnd - last < 2 else rnd), rnd
                if rnd - self.offered[k][0] >= 2:
                    self.passed[k] = put[k]
            for k in [k for k in self.passed if k in (self.team or ())]:
                del self.passed[k]

    def faces_hold(self, seats=None):
        """Is my bench still the one whose faces I named?"""
        seats = self.seats if seats is None else seats       # the bench isn't always read as early as the faces
        return self.faced is not None and seats is not None and self.faced == set(seats)

    def _all_there(self, board):
        """An empty bench and a free spot look like a fight in which some fell. But when
        everybody I own stands there unhurt, nobody fell."""
        own = {k for k, u in self.units.items() if not u.get("auto") and k not in self.doubt}
        return bool(own) and own == {b["name"] for b in board}

    @property
    def full(self):
        """As many on my board as it holds. Asked anew each time: a level gives a new place, also with
        an empty bench, when a look at the board can't be told from a fight."""
        return bool(self.level) and self.stand >= self.room and not (self.sign[0] and self.has_place(self.sign[2]))

    def see_sign(self, seen, now=None):
        """seen: what free_sign gives."""
        now = now or time.time()
        with self.lock:
            old, since, _ = self.sign
            if seen is not None and (seen or old is not None):      # never seen: maybe this arena hides it
                self.sign = seen, since if seen == old else now, now

    def has_place(self, now):
        """Does the game say that a place on my board is free? None: it doesn't tell, or not yet."""
        seen, since, last = self.sign
        if seen is None or now - last > 8:
            return None
        return False if not seen else True if now - since >= 1 else None

    def covered(self, now):
        """Fewer champions than a moment ago: a tooltip or a window over the board does that too, so
        for a while no free place is believed, unless the game's own sign is there."""
        sign = self.has_place(now)
        if sign is not None:
            return not sign
        return self.stand < self.most[1] and self.room == self.most[0] and now - self.most[2] < COVERED

    def see_faces(self, bars, now=None):
        """Who stands there, by their looks: the truth about my board and bench,
        where the shop only tells what I bought. bars: what Faces.look gives."""
        now = now or time.time()
        with self.lock:
            board, bench = [b for b in bars if b["seat"] is None], [b for b in bars if b["seat"] is not None]
            # In a fight the bench is hidden and people fall
            all_there = not bench and len(board) < self.room and (self.has_place(now) or self._all_there(board))
            if self.owner != "me" or self.unsure or not self.level or not bars or not bench and len(board) < self.room and not all_there:
                self.face_try = None, now
                return
            key = sorted((b["name"] or "", b["stars"], -1 if b["seat"] is None else b["seat"]) for b in bars)
            if key != self.face_try[0]:
                self.face_try = key, now
                return
            if all_there and now - self.face_try[1] >= (5 if self.seats else .5):     # a bench can be covered for a moment
                self.seats, self.seats_at = {}, now
            if now - self.face_try[1] < .5 or set(self.seats or {}) != {b["seat"] for b in bench}:
                return
            # An augment's creature takes no place and is nobody of mine, also once a level makes room for it
            self.creature = {c: t for c, t in self.creature.items() if not any(b["name"] and self._same_bar(b, c) for b in board)}
            bars = [b for b in bars if b["seat"] is not None or not any(now - t >= 2 and self._same_bar(b, c) for c, t in self.creature.items())]
            board = [b for b in bars if b["seat"] is None]
            self.stand = len(board)
            if len(board) >= self.most[1] or self.room != self.most[0]:
                self.most = self.room, len(board), now
            # The mark is the game's own word, so it wins over the copies I counted: after a
            # moment, as a face can be named wrong
            known = lambda k: self.units[k]["count"] if k in self.units else 9
            bars = [{**b, "stars": stars(self.units[b["name"]]["count"])} if isinstance(b["stars"], Hid) and b["name"] in self.units else b for b in bars]
            gold = {b["name"] for b in bars if b["name"] and b["stars"] == 3 and known(b["name"]) < 9}
            less = {b["name"] for b in bars if b["name"] and b["stars"] < 3 and b["seat"] is None}
            self.golden = {k: self.golden.get(k, now) for k in {*gold, *self.golden} - less if k in self.units}
            real = {k for k in gold if now - self.golden.get(k, now) > GOLDEN}
            unsure = gold - real                 # not believed yet, but no reason to count fewer either
            bars = [{**b, "stars": stars(known(b["name"]))} if b["name"] and b["stars"] == 3 and known(b["name"]) < 9 and b["name"] not in real else b for b in bars]
            bars = self._denied(self._odd(bars, now), now)
            self.nameless = sum(not b["name"] for b in bars if b["seat"] is not None)
            board = [b for b in bars if b["seat"] is None]
            blank = [b for b in bars if not b["name"]]
            sees = Counter()
            for b in bars:
                if b["name"]:
                    sees[b["name"]] += 3 ** (b["stars"] - 1)
            # Bars I can't name, on glowing hexes, and as many on my team by its traits
            # that I don't see: with one way to match them by their stars, that is them
            # A 3-star looks nothing like the face I learned, but its mark can't be mistaken and
            # nobody benches one: as many such bars as 3-stars I haven't named, and they are these
            # One bar more than my level has places: an augment's creature, which is nobody of mine
            gold = [i for i, b in enumerate(bars) if not b["name"] and b["stars"] == 3 and b["seat"] is None] if len(board) <= self.room else []
            done = [k for k, u in self.units.items() if stars(u["count"]) == 3 and sees.get(k, 0) < 9 and k not in {b["name"] for b in board}]
            # Bought while I looked away: one such bar, and only one 2-star of mine nowhere to be seen
            if len(gold) == 1 and not done:
                self.grown = self.grown or now
                two = [k for k, u in self.units.items() if stars(u["count"]) == 2 and k not in sees]
                done = two if len(two) == 1 and now - self.grown > GOLDEN else done
            else:
                self.grown = None
            if gold and len(gold) == len(done):
                bars = list(bars)
                for i, k in zip(gold, done):
                    sees[k] += 9
                    bars[i] = {**bars[i], "name": k if len(gold) == 1 else "?", "is": k}
                board, blank = [b for b in bars if b["seat"] is None], [b for b in bars if not b["name"]]
            # Seen on the bench only: another copy of him can still be the one I can't name on the board
            left = (self.team or set()) - {b.get("is") or b["name"] for b in board}
            open_ = [i for i, b in enumerate(bars) if not b["name"] and b["seat"] is None]
            if len(open_) == len(left) and 0 < len(left) < 4 and len(board) == len(self.team):
                ways = [w for w in permutations(sorted(left)) if all(k in self.units and k not in bars[i]["isnt"] for i, k in zip(open_, w))]
                if not ways:                     # a hex can glow so brightly that nobody on it looks like himself
                    # then only by the stars, and only if that takes nobody a copy and at most one copy was missed
                    lack = lambda i, k: 3 ** (bars[i]["stars"] - 1) - self.units[k]["count"]
                    ways = [w for w in permutations(sorted(left)) if all(k in self.units and stars(self.units[k]["count"]) <= bars[i]["stars"] for i, k in zip(open_, w))
                            and sum(max(0, lack(i, k)) for i, k in zip(open_, w)) <= 1]
                # The copies I would have missed: a 2-star is rather who I have two of than who I have one of
                off = [sum(stars(self.units[k]["count"]) != bars[i]["stars"] for i, k in zip(open_, w))
                       + .1 * sum(max(0, 3 ** (bars[i]["stars"] - 1) - self.units[k]["count"]) for i, k in zip(open_, w)) for w in ways]
                best = {tuple(sorted((k, bars[i]["stars"]) for i, k in zip(open_, w))) for w, n in zip(ways, off) if n < min(off) + .01}
                # Everybody would fit by his stars, but the looks say otherwise and give somebody copies I never saw: unclear
                fits = lambda: any(all(k in self.units and stars(self.units[k]["count"]) == bars[i]["stars"] for i, k in zip(open_, w)) for w in permutations(sorted(left)))
                if len(best) == 1 and not (min(off) >= 1 and fits()):
                    way, one = ways[off.index(min(off))], len({bars[i]["stars"] for i in open_}) == len(open_)
                    bars = list(bars)
                    for i, k in zip(open_, way):
                        sees[k] += 3 ** (bars[i]["stars"] - 1)
                        bars[i] = {**bars[i], "name": k if one else "?", "is": k}
                    board, blank = [b for b in bars if b["seat"] is None], [b for b in bars if not b["name"]]
            could = lambda k: any(k not in b["isnt"] for b in blank)
            self.blank_on = sum(not b["name"] for b in board)
            # Fewer bars than my level has places, and traits nobody in sight accounts for:
            # somebody stands behind a name plate. Then there is no free spot
            on = {b.get("is") or b["name"] for b in board}
            self.there = on - {None, "?"}
            open_traits = self._lack(on - {None, "?"})
            hidden, lack = set(), {} if None in on or len(board) >= self.room else open_traits
            if lack:
                # All of his copies on the bench, or sold: then it isn't him but an emblem
                seated = lambda k: sees.get(k, 0) >= self.units[k]["count"] or k not in sees and self._paid_out(k, now)
                own = [k for k in self.units if k not in on and self._shows(k) == lack and not seated(k)]
                hidden = set(own) if len(own) == 1 else set() if own else self._hidden(
                    [k for k in self.units if k not in sees and self._shows(k)], lack, self.room - len(board))
                own = own or hidden
                lack = lack if own else {}       # an emblem, or somebody who counts double
                if lack:
                    blank = blank + [{"isnt": set(self.static["champions"]) - set(own)}]
            self.stood_there = now, [(b["name"], int(b["stars"]), b["seat"]) for b in bars if b["name"] in self.units]
            self.stood_on.update({(k, n): now for k, n, seat in self.stood_there[1] if seat is None})
            if self.selling and self.selling[1] < now - 1:
                self.selling = None              # this look tells
            self.faced, self.sees, self.looked = {b["seat"] for b in bench}, dict(sees), now
            self.again = {b["name"]: b["stars"] for b in bars if b["seat"] is not None and b["name"] in self.there}
            # A place that is free for sure, also when I can't name everybody there
            empty = len(board) < self.room and not self.covered(now) and not lack and not hidden and bool(bench)
            self.open_at = (self.open_at or now) if empty else None
            self.exact = {k for k in sees if not could(k)}
            far = {k: min((b.get("far", 0) for b in bars if b["name"] == k), default=9) for k in sees}
            self.dim = {k for k in self.dim if k in self.units and far.get(k, 9) > CLEAR}
            named = sum(bool(b["name"]) for b in bars)
            # A fight hides my whole bench. Without gold for them, its champions are still there
            if bench:
                self.benched, self.bench_at = {b["name"] for b in bench if b["name"]}, now
            there = self.benched if not bench and self.rose < self.bench_at and now - self.bench_at < BENCH_HID else set()
            for k, n in sees.items():
                self.seen_at[k] = now, named
                self.held_for.pop(k, None)
                u = self.units.get(k)
                if u is None:
                    if k in self.removed:
                        continue
                    if far.get(k, 0) > CLEAR and not self._offered(k, now, True):
                        self.dim.add(k)
                    u = self.units[k] = {"count": n, "items": [], "carry": None, "role": None, "manual": False}
                    self.misses[k] = 0
                elif not u["manual"] and self.got.get(k, 0) < now - 2.5 and (k in self.exact or n > u["count"]):
                    # or he stands on my board with a bar I can't name just now
                    dim_ = k in (self.team or self.before or ()) and k not in on and any(not b["name"] and b["stars"] == stars(u["count"]) for b in board)
                    if n >= u["count"]:
                        self.full_at[k] = now
                        self.lower.pop(k, None)
                        u["count"] = n
                    elif k not in there and not dim_ and k not in unsure and not self._copies_hid(k, now):
                        u["count"] = n
                u["auto"] = False
                self.ever.add(k)
                self.doubt.discard(k)
                self.left.discard(k)
                for old in (self.absent, self.thin, self.sale, self.away, self.face_gone):
                    old.pop(k, None)
            # Nowhere to be seen for a few seconds: sold, unless somebody I can't name may be him
            self.unseen, behind = set(), set()
            # More bars than my level has places: an augment's creature, which has no name and is nobody of mine
            if blank and sum(not b.get("name") and "stars" in b and b["seat"] is None for b in blank) <= len(board) - self.room:
                extra = [b for b in blank if "stars" in b and b["seat"] is None and not b.get("name")]
                blank = [b for b in blank if b not in extra]
                old = lambda b: next((t for c, t in self.creature.items() if self._same_bar(b, c)), now)
                self.creature = {(b["stars"], b["x"], b["y"]): old(b) for b in extra}
            for k in [k for k, u in self.units.items() if k not in sees and not u["manual"] and self.got.get(k, 0) < now - 2.5]:
                # He has only 2-stars, or only the 3-star: a bar with one star isn't his
                paid = self._paid_out(k, now)
                whole = self.units[k]["count"] >= 3 and self.units[k]["count"] % 3 == 0 and self.listed.get(k) != 1     # my damage list says else
                maybe = any(k not in b["isnt"] and not (whole and b.get("stars") == 1) for b in blank)
                # He fought for me last, with the stars of a bar on my board I can't name, and nobody else explains his traits
                maybe = maybe or not paid and all(t in open_traits for t in self.static["champions"][k]["traits"]) and any(
                    b["stars"] == self.listed.get(k) for b in blank if b.get("seat", 0) is None)
                # Hardly anybody has a name: they are just walking back from a fight, say
                if (maybe or named * 2 < len(bars)) and not paid or k in there or self._behind(k, open_traits, named, now):
                    self.unseen.add(k)
                    self.face_gone.pop(k, None)
                    if not maybe and k not in there:
                        behind.add(k)
                    if not maybe and k not in there and k in (self.team or ()) and len(board) + len(hidden - {k}) < self.room:
                        hidden.add(k)
                # A bar with his stars that has no name is looked at for longer, though it looks like somebody else
                elif now - self.face_gone.setdefault(k, now) > (10 if not paid and any(b.get("stars") == stars(self.units[k]["count"]) for b in blank) else 3):
                    self._forget(k)
                else:
                    self.unseen.add(k)
            self.where = {b["name"]: (b["x"], b["y"], b["stars"]) for b in board
                          if b["name"] not in (None, "?") and sum(c["name"] == b["name"] for c in board) == 1}
            self.where_at = now
            if lack and not hidden:
                self.team = self.face_team = None
            elif board and None not in on:
                self.face_team = on | hidden, (self.my_traits, self.level)
                self.field_n[frozenset(self.face_team[0]), self.level] = len(board) + len(hidden)
                self.unseen -= hidden
                self._stand(self.face_team[0])
            elif self.team and (not set(self.where) <= self.team or any(k not in sees and not could(k) and k not in behind for k in self.team)):
                self.team = self.face_team = None         # the trait list was read as somebody else

    def _stand(self, team):
        """This is my board."""
        now = time.time()
        if self.team != team:
            for k in (self.team or set()) - team:
                self.got[k] = now
        self.team, self.solved = set(team), True
        self.before = set(team)
        self.joined = {k: self.joined.get(k, now) for k in team}
        self.stood |= team
        self.doubt -= team
        for k in self.units:
            self.misses[k] = 0 if k in team else 4

    def _ranks(self, ranks, field, now):
        """The marks at the bars on my board tell how many have 2 stars. Where
        that leaves one answer, correct the copies I counted."""
        team = self.team
        if not ranks or not team or field != len(team) or any(k not in self.units for k in team):
            self.rank_try = None
            return
        self.rank_off = any(sum(stars(self.units[k]["count"]) >= n for k in team)
                            != sum(v for s, v in ranks.items() if s >= n) for n in (2, 3))
        self.rank_gap = {n: sum(v for s, v in ranks.items() if s >= n) - sum(stars(self.units[k]["count"]) >= n for k in team)
                         for n in (2, 3)}
        key = tuple(sorted(ranks.items())), frozenset(team)
        if not self.rank_try or self.rank_try[0] != key:
            self.rank_try = key, now
        if now - self.rank_try[1] < 2:
            return
        free = {k: self.units[k] for k in team if not self.units[k]["manual"] and self.got.get(k, 0) < now - 2}
        for n in (2, 3):
            seen = sum(v for s, v in ranks.items() if s >= n)
            mine = {k for k in team if stars(self.units[k]["count"]) >= n}
            whole = 3 ** (n - 1)
            if len(mine) > seen and now - self.rank_try[1] >= 8:       # an open window can cover a mark for a moment
                # who was just seen with the mark himself keeps his stars: then the board is read wrongly, not he
                clear = {k for k, w in self.where.items() if w[2] >= n and now - self.where_at < 20}
                maybe = [k for k in mine if k in free and k not in clear]
                if len(maybe) == len(mine) - seen:
                    for k in maybe:
                        free[k]["count"] = whole - 1
            elif len(mine) < seen:
                maybe = [k for k in free if k not in mine and stars(free[k]["count"]) == n - 1]
                if len(maybe) != seen - len(mine):       # the ones that were a copy short
                    maybe = [k for k in maybe if free[k]["count"] >= whole - (1 if n == 2 else 3)]
                if len(maybe) == seen - len(mine):
                    for k in maybe:
                        free[k]["count"] = whole

    def _over(self, rank):
        """How many more champions of this many stars I count on the bench than
        it shows."""
        on, mine = self.team or (), 0
        for k, u in self.units.items():
            if self.got.get(k, 0) < self.seats_at - .3 and (k in on or k not in self.doubt):
                mine += ranks_of(u["count"])[k in on:].count(rank)
        return mine - sum(int(y // 10) + 1 == rank for y in self.seats.values())

    def _who(self):
        """One champion came to the bench and one bar appeared: that is its bar."""
        now = time.time()
        self.new = [x for x in self.new if now - x[1] < 5]
        self.fresh = [x for x in self.fresh if now - x[1] < 5]
        if not self.new or not self.fresh or now - min(self.new[0][1], self.fresh[0][1]) < .9:
            return                               # a moment, in case more is happening
        (k, t), (y, at, place) = self.new[0], self.fresh[0]
        if len(self.new) == len(self.fresh) == 1 and abs(t - at) < 3 and k in self.units and k not in (self.team or ()):
            n = stars(self.units[k]["count"])
            # not his: that bar has other stars, or he is known to be of another height
            if self.ranked and int(y // 10) + 1 != n or n == 1 and k in LOOKS and not self._fits(k, y, LOOKS[k]):
                self.new, self.fresh = [], []
                return
            self.looks.setdefault((k, n), set()).add(y)
            if self.seats and abs(self.seats.get(place, 0) - y) < .0013:
                self.spot[k] = place, y, self.units[k]["count"]
        self.new, self.fresh = [], []

    def _spots(self, old, seats, now):
        """Champions whose place on the bench I know. Somebody else's bar there,
        or none for a while, and it has left: sold, if it isn't on my board."""
        lift = lambda u, a, b: abs(a - b) < .0013 or u in self.stood and any(abs(a - b - d) < .0008 for d in (HOLDING, -HOLDING))
        for u, (k, y, n) in list(self.spot.items()):
            if u not in self.units or self.units[u]["count"] != n or u in (self.team or ()):
                del self.spot[u]                 # another star, or on my board
                self.away.pop(u, None)
            elif k in seats and lift(u, seats[k], y):
                if self.away.pop(u, None):       # it was only covered
                    self.doubt.discard(u)
            else:
                to = [j for j, z in seats.items() if lift(u, z, y) and not (j in old and lift(u, old[j], y))]
                if to and u not in self.doubt and now - self.away.get(u, now) < 4:      # moved to another place
                    self.spot[u] = to[0], y, n
                    self.away.pop(u, None)
                elif now - self.away.setdefault(u, now) > (1 if k in seats else 4):
                    self.doubt.add(u)
                    self.sale.pop(u, None)
                    if k in seats:               # somebody else sits there: gone for good
                        self.left.add(u)
                        del self.spot[u], self.away[u]

    def _no_bar(self, k, n):
        """Sure that no bar on the bench is this champion's with n stars. Others
        can be as tall, so a bar that fits proves nothing."""
        looks = self.looks.get((k, n), set()) | ({LOOKS[k]} if n == 1 and k in LOOKS else set())
        if self.ranked and not any(int(y // 10) + 1 == n for y in self.seats.values()):
            return True                          # nobody there has that many stars
        return bool(looks) and not any(self._fits(k, y, z) for y in self.seats.values() for z in looks)

    def _fits(self, k, y, z):
        """Can a bar at y be this champion's, seen before at z? Items lift it, and
        only somebody who stood on my board has those."""
        return abs(y - z) < .0013 or k in self.stood and abs(abs(y - z) - HOLDING) < .0008

    def missing(self):
        """Champions I should have on the bench but that are not there. Known by
        the height of their bar, the others by how many bars there are."""
        with self.lock:
            if self.seats is None or self.team is None or self.faces_hold():
                return set()
            on = self.team
            claims = [k for k, u in self.units.items() if k not in on and not u["manual"] and not u.get("auto")
                      and self.got.get(k, 0) < self.seats_at - .3]     # not seen since: can't tell
            bars, gone, open_ = list(self.seats.values()), set(), []
            for k in claims:
                if self._no_bar(k, stars(self.units[k]["count"])):
                    gone.add(k)
                elif k not in self.doubt:
                    open_.append(k)
            # spare copies of champions on the board take places too
            free = len(bars) - sum(bodies(u["count"]) - 1 for k, u in self.units.items() if k in on)
            if sum(bodies(self.units[k]["count"]) for k in open_) > free:
                # some are gone, and leaving the board looks the same as being
                # sold: only trust what was bought a moment ago
                for k in sorted(open_, key=lambda k: -self.bought.get(k, 0)):
                    free -= bodies(self.units[k]["count"])
                    if free < 0 or self.bought.get(k, 0) < self.seats_at - 40:
                        gone.add(k)
            return gone if not self.ranked else gone | self._short(on, [k for k in open_ if k not in gone])

    def bare(self):
        """Everybody I count on the bench, while the picture shows none there. It
        can be a fight about to start, so this only holds back the tips."""
        with self.lock:
            look, since = self.seats_try
            if self.faces_hold() or not look or look[0] or not self.team or time.time() - since < 1:
                return set()
            return {k for k, u in self.units.items() if k not in self.team and not u["manual"] and self.got.get(k, 0) < since}

    def _short(self, on, open_):
        """The same for each number of stars: more 1-stars than such bars."""
        gone = set()
        for n in (1, 2, 3):
            at = [k for k in open_ if stars(self.units[k]["count"]) == n]
            sure = {k for k in at if k in self.spot}
            free = (sum(int(y // 10) + 1 == n for y in self.seats.values()) - len(sure)
                    - sum(ranks_of(u["count"])[1:].count(n) for k, u in self.units.items() if k in on))
            rest = [k for k in at if k not in sure]
            if len(rest) > max(0, free):
                for k in sorted(rest, key=lambda k: -self.bought.get(k, 0)):
                    free -= 1
                    if free < 0 or self.bought.get(k, 0) < self.seats_at - 40:
                        gone.add(k)
        return gone

    def unsure_of(self, now):
        """Champions bought a while ago that I count on the bench but whose bar I
        never recognised there. In simulated matches one in four of them is gone,
        so a tip never names one: rather no champion than a guess."""
        with self.lock:
            if self.faced is not None:           # only whom I see there, and clearly
                return {k for k, u in self.units.items() if (k not in self.sees or k in self.dim) and k not in (self.team or ()) and not u["manual"]}
            if self.seats is None or self.team is None:
                return set()
            return {k for k, u in self.units.items()
                    if k not in self.team and not u["manual"] and k not in self.spot and k not in LOOKS
                    and stars(u["count"]) == 1 and not self.looks.get((k, 1)) and k in self.bought
                    and now - self.bought[k] > 30 and self.got.get(k, 0) < self.seats_at - .3}

    def shaky(self):
        """Champions I count on the bench while it holds fewer than I count: one
        of them is gone and I can't tell which, so none is worth a tip."""
        with self.lock:
            if self.faced is not None:           # only whom I see there
                return {k for k, u in self.units.items() if k not in self.sees and k not in (self.team or ()) and not u["manual"]}
            if self.seats is None or self.team is None:
                return set()
            old = {k for k in self.units if self.got.get(k, 0) < self.seats_at - .3}
            gone = self.missing()
            off = {k for k in old if k not in self.team and k not in gone and k not in self.doubt}
            mine = sum(bodies(self.units[k]["count"]) for k in off)
            if mine > len(self.seats):
                return off
            # With the spare copies of champions on my board it can be too many as well
            spare = sum(bodies(self.units[k]["count"]) - 1 for k in self.team if k in self.units and self.got.get(k, 0) < self.seats_at - .3)
            return self._crowd(off) | (set() if mine + spare <= len(self.seats) else {
                k for k in off if k not in self.spot and (self.units[k]["count"] == 2 or self._tall(k, stars(self.units[k]["count"])) is None)})

    def _tall(self, k, n):
        """Places where the bar can be this champion's with n stars, None if I
        never saw one of his."""
        looks = self.looks.get((k, n), set()) | ({LOOKS[k]} if n == 1 and k in LOOKS else set())
        return {p for p, y in self.seats.items() if any(self._fits(k, y, z) for z in looks)} if looks else None

    def _crowd(self, off):
        """Champions as tall as each other, with fewer bars of that height than
        I count: one of them is gone, but not which."""
        ask = [(k, n, self._tall(k, n)) for k in off for n in ranks_of(self.units[k]["count"])]
        out = set()
        for k, n, at in ask:
            if at is not None and k not in self.spot and sum(a is not None and a <= at for _, _, a in ask) > len(at):
                out.add(k)
        return out

    def copies(self, k):
        """How many copies I have, without spare ones that the bench has no room for."""
        with self.lock:
            n, on = self.units[k]["count"], self.team or ()
            if self.faces_hold() and k in self.sees:
                return n
            if k in on and self.seats is not None and self.got.get(k, 0) < self.seats_at - .3:
                spare = sum(bodies(self.units[u]["count"]) - 1 for u in on if u in self.units)
                loose = ranks_of(n)[1:]
                if spare > len(self.seats) or self.ranked and loose and (self.rank_off or any(
                        self._no_bar(k, s) or self._over(s) > 0 for s in loose)):
                    return max((x for x in (1, 3, 9) if x <= n), default=n)
            return n

    def seen_copies(self, k):
        """How many 1-star copies of a champion the bench shows for sure."""
        with self.lock:
            if self.seats is None or not self.ranked or self.units[k]["manual"]:
                return 9
            if self.faces_hold() and k in self.sees:
                return self.units[k]["count"] % 3 if k in self.exact else 1
            at, on = self._tall(k, 1), self.team or ()
            # somebody whose bar I don't know can be one of those that look like his
            if any(self._tall(u, 1) is None for u, x in self.units.items() if u != k and u not in self.doubt
                   and 1 in ranks_of(x["count"])[u in on:]):
                return 1
            return 1 if at is None or k in self._crowd({k, *(u for u in self.units if u not in (self.team or ()) and u not in self.doubt)}) else max(1, len(at))

    def counted(self):
        """How many champions stand on my board, when the picture showed it."""
        with self.lock:
            return self.field_n.get((frozenset(self.team), self.level)) if self.team else None

    def ask(self, champions, seconds=30):
        """These were asked for on my board. Whoever still isn't there after a
        while is not mine any more, or not wanted: stop asking."""
        now = time.time()
        with self.lock:
            for k in list(self.told):
                if k not in champions:
                    if now - self.told[k][1] > 5:
                        del self.told[k]
            for k in champions:
                since, last = self.told.get(k, (now, now))
                if now - last > 5:
                    since = now
                self.told[k] = (since, now)
                if now - since > seconds:
                    self.doubt.add(k)

    def my_panel(self, name, health):
        """Whether the open damage numbers are mine: the name on them is mine, or none of the
        opponents'. One of those can be unread all match (his name has letters I can't read): then
        only on my own board, and with a health that mine can have come down to."""
        if self.my_name and match(name, {norm(self.my_name): self.my_name}, .75):
            return True
        if match(name, {norm(n): n for n in self.names}, .75):
            return False
        return len(self.names) >= 7 or (len(self.names) >= 5 and self.owner == "me"
                                        and self.health is not None and 0 <= self.health - health <= MOST_LOST)

    def see_health(self, health):
        with self.lock:
            if health is None:
                return
            at = self.stage[0] * 7 + self.stage[1] if self.stage else 0
            # No fight costs that much, so a digit is covered: 66 looks like 6
            if self.health is not None and self.health - health > MOST_LOST * (
                    1 if str(health) in str(self.health) else max(1, at - self.health_at)):
                return
            if health == self.health:
                self.health_at = at
            self.health_n = self.health_n + 1 if health == self.health_try else 1
            self.health_try = health
            # health hardly ever goes up, so a rise has to stay on screen for a while
            if self.health_n >= (2 if self.health is None or health <= self.health else 6):
                self.health, self.health_at = health, at

    def see_alive(self, seen, out, ashen=()):
        """Knocked-out players: 0 health, or missing from the list for long.
        seen: names on the list now; out: those with 0 health; ashen: whose picture is grey, which is certain."""
        with self.lock:
            if not seen:                         # the list is not on screen
                return
            for n in self.names:
                self.gone[n] = 0 if n in seen and n not in out and n not in ashen else self.gone[n] + (8 if n in ashen else 4 if n in out else 1)
                o = self.opponents.get(n)
                if self.gone[n] >= 8:
                    o = self.opponent(n)
                    o["dead"] = o["auto_dead"] = True
                elif self.gone[n] == 0 and o and o.get("auto_dead"):
                    o["dead"] = o["auto_dead"] = False

    def see_bench(self, slots, count):
        """Components lying on my item bench."""
        with self.lock:
            if slots is not None and slots == self.bench_try:
                self.components, self.auto_bench = count, True
            if slots != self.bench_try:          # orbs of a creep round are still coming in
                self.lying_at = time.time()
            self.bench_try = slots

    @staticmethod
    def _same_place(old, new, mark):
        """Bars float at a height that belongs to the champion, and .01 higher
        with a star more. So another champion on the same hex is told apart."""
        if not old or not new:
            return False
        rise = old[1] - new[1] - .01 * (mark - old[2])
        return abs(old[0] - new[0]) < .008 and abs(rise) < .0035

    def _other_stars(self, copies, seen):
        """How much it speaks against a champion that so many copies don't make
        the stars seen at the health bar. More stars than seen is nearly proof,
        unless I count more of them than the board shows. Fewer is a hint only:
        a purchase is easily missed."""
        n = stars(copies)
        if n > seen:
            return 40 if self.rank_gap.get(n, 0) >= 0 else 0
        if n >= seen or self.rank_gap.get(seen, 0) > 0:
            return 0
        return 40 if seen == 3 and copies < 6 else 10       # nobody misses four purchases

    def see_equipped(self, groups, values, builds, enemies=0, marks=None, places=None, who=None, isnt=None):
        """Hand the item groups seen on the board to the champions they fit.
        values: {item: value per role}; the reading has no champion names, but
        marks has the stars of the champion above each group, or None, and
        places where the group is, in window heights. who: the champion above
        each group, by his looks, or None. isnt: {champion: how much
        speaks against him}, by his looks or because he stands elsewhere."""
        with self.lock:
            if groups is None:
                return
            # Thief's Gloves roll two random items, often on a training dummy
            none = [None] * len(groups)
            pairs = [t for t in zip(groups, marks or none, places or none, who or none, isnt or none) if not ("LL" in t[0] and len(t[0]) > 2)]
            if marks:           # new items count only under a bar that can be read: the rest is a fight or an enemy
                held = [Counter(u["items"]) for u in self.units.values()]
                pairs = [t for t in pairs if t[1] or t[3] or any(not Counter(t[0]) - h for h in held)]
            groups, marks, places, who, isnt = ([t[i] for t in pairs] for i in range(5))
            who = self._claims(groups, who, marks, places)
            groups = self._whole(groups, who)
            sure = {k: g for g, k in zip(groups, who) if k in self.units and who.count(k) == 1}
            self._wear(sure, groups)
            total = sum(map(len, groups))
            now = sum(len(u["items"]) for u in self.units.values() if u.get("seen_items"))
            again, self.equipped_try = groups == self.equipped_try, groups
            same, self.marks_try = again and marks == self.marks_try, marks
            # More items count at once. Fewer is nearly always a covered icon, a
            # fallen champion or a moment without a board: items don't come off by
            # themselves. So that has to last, and no fight may be going on.
            t = time.time()
            if total < now:
                if enemies or not again or t - self.fewer[1] > 6:
                    self.fewer = t, t
                    return
                self.fewer = self.fewer[0], t
                if t - self.fewer[0] < (FEWER if groups else NONE):
                    return
            self.fewer = 0.0, 0.0
            self.foes_at = t if enemies else self.foes_at
            units, ch, pairs = self.fielded(), self.static["champions"], []
            if self.team:                        # items show on the board, not on the bench
                units = {k: u for k, u in units.items() if k in self.team} or units
            # A board can be misread for a moment: who wears items stays on the list a while
            for k, u in self.units.items():
                self.off_board[k] = self.off_board.get(k, t) if k not in units and u["items"] else t
                stays = any(m and at and u["items"] and set(g) & set(u["items"]) and self._same_place(self.wears_at.get(k), at, m)
                            for g, m, at in zip(groups, marks, places))       # his row still hangs in the same spot
                if k not in units and u["items"] and (stays or t - self.off_board[k] < AWAY):
                    units[k] = u
            if not groups and not any(u.get("seen_items") for u in units.values()):
                return                           # nothing seen: keep manual entries
            builds = {**builds, **self.told_builds}      # what the window asked him to build
            for i, g in enumerate(groups):
                if who[i] in sure:
                    continue
                for k, u in units.items():
                    if k in sure:
                        continue
                    role = u["role"] or ch[k]["role"]
                    fit = sum(values[x].get(role, 0) for x in g) / len(g)
                    fit += 3 * len(set(g) & set(builds.get(k, ()))) + 6 * len(set(g) & set(u["items"]))
                    fit += .4 * ch[k]["cost"] + (2 if k in (self.carry_now, self.tank_now) else 0)
                    # In a locked comp the items go to its carry before anybody else
                    fit += 3 if self.locked and k == self.carry_now else 0
                    if fit <= 3:
                        continue
                    # Somebody with other stars than the picture shows is not the one
                    # unless those stars were over his items all along: then I miscounted him
                    at = self.wears_at.get(k)
                    known = at and at[2] == marks[i] and set(g) & set(u["items"])
                    if marks[i] and not u["manual"] and not known and (same or not set(g) & set(u["items"])):
                        fit -= self._other_stars(u["count"], marks[i])
                    if marks[i] and stars(u["count"]) == marks[i] > 1:
                        fit += 4                 # the copies I counted make just these stars
                    # Between fights he stands where he stood when I knew it was him
                    if marks[i] and not enemies and self._same_place(self.wears_at.get(k), places[i], marks[i]):
                        fit += 15
                    # A row he was recognised with, or that was his when the fight began, doesn't
                    # change hands because somebody else could use it better
                    if sorted(g) == sorted(u["items"]):
                        fit += 15 if self.proven.get(k) == sorted(g) else 9 if t - self.foes_at < 45 else 0
                    if isnt[i] and k in isnt[i] and not u["manual"]:
                        fit -= isnt[i][k]
                    pairs.append((fit, i, k))
            given, used = dict(sure), set()
            for fit, i, k in sorted(pairs, key=lambda p: -p[0]):
                if i not in used and k not in given:
                    given[k] = groups[i]
                    used.add(i)
            if not enemies and same:              # a first look can still be wrong
                for i, g in enumerate(groups):
                    k = next((k for k in given if given[k] is g), None)
                    old = self.wears_at.get(k)      # stars don't go down, so fewer means another champion
                    if k and marks[i] and places[i] and not (old and old[2] > marks[i]):
                        self.wears_at[k] = *places[i], marks[i]
            if not enemies:                      # faces don't know every 3-star: his items tell who he is
                gold = {k for k, g in given.items() for i, row in enumerate(groups)
                        if row is g and marks[i] == 3 and set(g) & set(self.units.get(k, {}).get("items", ()))}
                self.gold_row = {k: self.gold_row.get(k, t) for k in gold}
                for k in gold:
                    if t - self.gold_row[k] >= GOLDEN and not self.units[k]["manual"]:
                        self.units[k]["count"] = max(9, self.units[k]["count"])
            rows, had = Counter(x for g in groups for x in g), Counter(x for u in self.units.values() for x in u["items"])
            for k, u in self.units.items():
                # Something covers his row. Items don't come off by themselves: they are his until
                # they hang on somebody else or lie on my bench
                part = k not in given or k not in sure and k in self.kept and Counter(given[k]) < Counter(u["items"])
                lost = Counter(u["items"]) - Counter(given.get(k, []))
                keep = part and u["items"] and self.proven.get(k) == sorted(u["items"]) and not any(
                    rows[x] >= had[x] or x in (self.bench_try or ()) for x in lost)
                if not keep and sorted(u["items"]) != sorted(given.get(k, [])):
                    u["items"] = list(given.get(k, []))
                u["seen_items"] = k in given
                self.kept = self.kept | {k} if keep else self.kept - {k}

    def see_emblems(self, rows, plain=(), now=None):
        """rows: [(champion or None, does he wear nothing else)] for each emblem seen on my
        board, plain: who wears items without one. An emblem fills one of three places, and
        somebody who shows nothing but his emblem has given his other items away."""
        now = now or time.time()
        with self.lock:
            seen = {(k, alone) for k, alone in rows if k in self.units}
            self.badge_try = {x: (self.badge_try[x][0] if x in self.badge_try and now - self.badge_try[x][1] < 15 else now, now) for x in seen} | {
                x: v for x, v in self.badge_try.items() if x not in seen and now - v[1] < 15}
            for k, alone in seen:
                first = min(self.badge_try[x][0] for x in seen if x[0] == k)
                if now - first >= 2:
                    self.badges[k] = now
                if alone and now - self.badge_try[k, True][0] >= ALONE and self.units[k]["items"] and not self.units[k]["manual"]:
                    self.units[k]["items"] = []
            # Off again: he shows his items without it, or he is gone
            self.badges = {k: t for k, t in self.badges.items() if k in self.units and not (k in plain and now - t > 10)}

    def just_built(self, loose, now):
        """loose: my components. When exactly those of an item I told him to build
        are gone, he built it: {(champion, item)}, for the moment until it is seen
        on him. Else he would be told to build it again."""
        with self.lock:
            was, self.loose = self.loose, dict(loose)
            less = Counter(was) - Counter(loose)
            if less:
                self.spent = less + (self.spent[0] if time.time() - self.spent[1] < 10 else Counter()), time.time()
            if less and not Counter(loose) - Counter(was):
                for unit, item in self.asked_build:
                    if Counter(item) == less:
                        self.made[unit, item] = now
            self.made = {k: t for k, t in self.made.items() if now - t < 8}
            return set(self.made)

    def _claims(self, groups, who, marks, places):
        """A champion on the move is easily taken for another. So when all of these
        items were on somebody I recognised, or hang where they hung on him, another
        name has to last a while."""
        t, out = time.time(), list(who)
        self.claims = {x: c for x, c in self.claims.items() if t - c[1] < CLAIM}
        for i, (g, k) in enumerate(zip(groups, who)):
            if k not in self.units:
                continue
            old = next((j for j, u in self.units.items() if j != k and j not in who and u["items"]
                        and (self.proven.get(j) == sorted(u["items"]) or marks[i] and places[i] and self._same_place(self.wears_at.get(j), places[i], marks[i]))
                        and not Counter(g) - Counter(u["items"])), None)
            if old:
                first = self.claims.get((old, k), (t, t))[0]
                self.claims[old, k] = first, t
                if t - first < CLAIM:
                    # with an icon missing I leave it to the rest to say whose they are
                    out[i] = old if len(g) == len(self.units[old]["items"]) else None
        for g, k in zip(groups, out):
            if k in self.units:
                self.proven = {j: x for j, x in self.proven.items() if x != sorted(g)}
                self.proven[k] = sorted(g)
        return out

    def _whole(self, groups, who):
        """Items don't come off by themselves: when a row misses one that this champion
        wore, the icon is covered, unless it stays away. Else he would be told to build
        a fourth item, or one he has. But an icon that turned up under another champion
        isn't covered: he moved the item there."""
        t, out = time.time(), list(groups)
        less = {k: x for k, x in self.less.items() if k not in who and k in self.units     # until the whole row is seen again
                and not any(Counter(g) >= Counter(self.units[k]["items"]) for g in groups)}
        for k, u in self.units.items():          # how long each of his items has been in sight
            for x in {x for g in groups if not Counter(g) - Counter(u["items"]) for x in g}:
                self.hung[k, x] = self.hung.get((k, x), (t, t))[0], t
        seen, had = Counter(x for g in groups for x in g), Counter(x for u in self.units.values() for x in u["items"])
        for i, (g, k) in enumerate(zip(groups, who)):
            u = self.units.get(k)
            if u and who.count(k) == 1 and Counter(g) < Counter(u["items"]):
                gone = Counter(u["items"]) - Counter(g)
                if all(seen[x] >= had[x] or x in (self.bench_try or ()) for x in gone):      # as many as ever, only not on him
                    continue
                less[k] = self.less.get(k, t)
                spans = [self.hung.get((k, x), (0, 0)) for x in gone]
                if t - less[k] < (ICON if all(last - first > 10 for first, last in spans) else FEWER):     # one seen for a moment only may have been misread
                    out[i] = list(u["items"])
        self.less = less
        return out

    def _wear(self, sure, groups):
        """These items hang under champions I recognised: theirs for sure, so
        nobody else has been wearing the same ones."""
        seen = Counter(x for g in groups for x in g)
        for k, g in sure.items():
            u = self.units[k]
            if sorted(u["items"]) != sorted(g):
                for j, x in self.units.items():
                    if j not in sure and (x.get("seen_items") or j in self.kept) and sorted(x["items"]) == sorted(g):
                        x["items"], x["seen_items"] = [], False
                # New on him, not built just now, and somebody unnamed misses it: it was moved
                bare = [Counter(o) for o in groups if o not in sure.values()]
                for x in (Counter(g) - Counter(u["items"])).elements():
                    if time.time() - self.spent[1] < 60 and not Counter(x) - self.spent[0]:
                        continue
                    rest = [o for j, o in self.units.items() if j not in sure and x in o["items"]
                            and any(b < Counter(o["items"]) and b[x] < o["items"].count(x) for b in bare)]
                    # or there is no row of his at all: this is where his item went
                    rest = rest or [o for j, o in self.units.items() if j not in sure and x in o["items"]]
                    if rest and sum(o["items"].count(x) for o in self.units.values()) >= seen[x]:
                        j = next(j for j, o in self.units.items() if o is rest[0])
                        whole = self.proven.get(j) == sorted(rest[0]["items"])
                        rest[0]["items"].remove(x)
                        if whole:
                            self.proven[j] = sorted(rest[0]["items"])
                u["items"] = list(g)
            u["seen_items"] = True

    def see_carousel(self, keys, rnd):
        with self.lock:
            car = self.__dict__.get("car")
            if not car or car["round"] != (self.games, rnd):
                car = self.car = {"round": (self.games, rnd), "top": 0, "looks": [], "ever": set()}
            if keys:
                car["top"] = max(car["top"], len(keys))
                car["looks"] = car["looks"][-1:] + [set(keys)]
                car["ever"] |= set(keys)

    def carousel(self):
        """(items on the carousel now, all seen on it), or None. Two looks together: a
        champion behind a name plate for a moment isn't gone. Few badges: no carousel."""
        with self.lock:
            car = self.__dict__.get("car")
            if not car or car["round"] != (self.games, self.stage) or car["top"] < 5 or len(car["looks"]) < 2:
                return None
            return car["looks"][0] | car["looks"][1], set(car["ever"])

    def see_augments(self, names):
        with self.lock:
            if len(names) >= 2:
                self.augments, self.aug_misses = names, 0
            else:                    # tolerate one bad reading, then clear
                self.aug_misses += 1
                if self.aug_misses >= 2:
                    self.augments = []

    def see_anvil(self, names):
        """What an open anvil offers. None: no anvil is open, which its panel tells for sure."""
        with self.lock:
            if names is None:
                if self.anvil:
                    self.augments, self.anvil = [], False
            elif len(names) >= 2:
                self.augments, self.anvil, self.aug_misses = names, True, 0

    # -- shop -------------------------------------------------------------
    def for_sale(self):
        """The shop for the tips: they can't wait until it is sure, while he rolls."""
        return list(self.shop if self.shelf is None else self.shelf)

    def see_shop(self, slots):
        """A champion that leaves the shop while the rest stays was bought, once
        the gold for it is gone too: cards also vanish when a fight begins."""
        with self.lock:
            self.on_sale |= {s for s in slots if s and s != "?"}
            if slots != self.shop_try:       # wait for two equal readings
                self.shop_try = list(slots)
                return
            old, self.shop, self.settled = self.shop, list(slots), True
            seen = lambda a: a and a != "?"
            gone = [a for a, b in zip(old, slots) if seen(a) and not b]
            same = [a for a, b in zip(old, slots) if seen(a) and a == b]
            # Another name on a place is a new shop. A name where nothing could be
            # read is the old card coming back, when it is the same one
            swapped = any(seen(b) and a and a != b for a, b in zip(self.cards, slots))
            now, before = time.time(), self._gold_before()
            if swapped:                          # only the last two shops
                self.offers = {a: self.offers.get(a, now) for a in self.cards if seen(a)}
            self.offers.update((a, now) for a in slots if seen(a))
            if swapped:
                self.cards, self.paid = [None] * SHOP_SLOTS, []
                self.rolled = self.rolled[-9:] + [(now, self.stage)]
                for x in self.unpaid:            # bought just before the reroll
                    x["rolls"] += 1
            self.cards = [b if seen(b) else a for a, b in zip(self.cards, slots)]
            for uid, slot in [x for x in self.paid if slots[x[1]] == x[0]]:
                self.paid.remove((uid, slot))    # the card is back, so it was only covered
                u = self.units.get(uid)
                if u and not u["manual"]:
                    u["count"] -= 1
                    if u["count"] < 1:
                        del self.units[uid]
                        self.ever.discard(uid)
            self.perhaps -= {a for a in slots if a in self.perhaps}    # still for sale
            self.unpaid = [x for x in self.unpaid if x["rolls"] or slots[x["slot"]] != x["id"]]
            for x in self.unpaid:                # still gone while the others can be read
                if slots[x["slot"]] is None and any(map(seen, slots)):
                    x["seen"] = now
            if gone and same and not swapped and len(gone) <= 3:
                self.slipped.update((a, now) for a in gone)
                self.unpaid += [{"id": a, "slot": i, "at": now, "seen": now, "before": before, "rolls": 0,
                                 "xp": self.xp_paid, "seats": max((n for t, n in self.seat_log if now - t < 90), default=None), "round": self.stage}
                                for i, (a, b) in enumerate(zip(old, slots)) if seen(a) and not b]
            elif gone and not any(slots):
                self.hidden = [a for a in old if seen(a)], before, self.stage
            elif any(slots):
                self.hidden = None
            self._paid()

    def _gold_before(self):
        """The most gold I had in the last seconds of this round, XP bought
        meanwhile taken off. The number can change a moment before the cards do."""
        now = time.time()
        old = [x for x in self.golds if now - x[0] >= 4]
        late = [x for x in self.golds if now - x[0] < 4]
        if old and (not late or late[0][0] - old[-1][0] > 2):
            late.insert(0, old[-1])              # nothing was read in between, so the shop is as old
        # A reroll in between took 2 as well. Gold that is still there a moment after it was not
        # spent on it: that reroll was free. The gold may be read a little later than the cards
        rolls = lambda t: 2 * sum(at > t - ROLL_LAG and r == self.stage for at, r in self.rolled)
        return max((g - (self.xp_paid - p) - rolls(t) for t, r, g, p in late if r == self.stage), default=None)

    def _paid(self):
        """Settle the cards that left the shop. A card can also be covered, so
        it counts as bought only when exactly its gold is gone, not spent on XP
        or a reroll, or when there is one more champion on the bench."""
        now, ch, wait, sure = time.time(), self.static["champions"], [], set()
        cost = [ch[x["id"]]["cost"] + 2 * x["rolls"] for x in self.unpaid]
        same = {(x["before"], x["xp"]) for x in self.unpaid}
        if self.unpaid and self.gold is not None and None not in {b for b, _ in same}:
            before, xp = max(same)
            spent = before - self.gold - (self.xp_paid - xp)
            # rerolling is paid once, however many cards were bought before it
            rolls = 2 * max(x["rolls"] for x in self.unpaid)
            ways = [set(w) for k in range(1, len(cost) + 1) for w in combinations(range(len(cost)), k)
                    if sum(cost[i] - 2 * self.unpaid[i]["rolls"] for i in w) == spent - rolls]
            # Or only cards of this shop, when one from an earlier shop was never paid for
            fresh = [i for i, x in enumerate(self.unpaid) if not x["rolls"]]
            if fresh and len(fresh) < len(cost):
                before, xp = max((self.unpaid[i]["before"], self.unpaid[i]["xp"]) for i in fresh)
                spent = before - self.gold - (self.xp_paid - xp)
                ways += [set(w) for k in range(1, len(fresh) + 1) for w in combinations(fresh, k)
                         if sum(cost[i] for i in w) == spent and set(w) not in ways]
            names = {tuple(sorted(self.unpaid[i]["id"] for i in w)) for w in ways}
            # No telling which one it was, or the card I paid for may still be on screen
            if len(names) == 1 and self.settled:
                sure = ways[0]
        more = len(self.seats) if self.seats is not None else 0
        for i, x in enumerate(self.unpaid):
            up = (x["seats"] is not None and not x["rolls"] and more > x["seats"] and self.seats_at > x["at"] and x["seen"] - x["at"] >= 1
                  and len(self.unpaid) - len(sure) <= more - x["seats"])
            blind = self.gold is None and self.seats is None    # nothing to check it against
            if i in sure or up or blind:
                self.add_unit(x["id"])
                self.new.append((x["id"], now))
                if not x["rolls"]:
                    self.paid.append((x["id"], x["slot"]))
            elif now - x["seen"] < 8 and x["round"] == self.stage:
                wait.append(x)
            else:
                self.perhaps.add(x["id"])
        if sure:                                 # that gold can't pay for another one
            left = self.gold
            self.golds = [(t, r, min(g, left), p) for t, r, g, p in self.golds]
            for x in wait:
                x["before"], x["xp"], x["rolls"] = left, self.xp_paid, 0
        self.unpaid = wait

    def _from_hidden(self, uid):
        """A champion on my board that I never saw bought, but that was in a shop
        that vanished whole while gold was spent: how many copies fit that sum."""
        cards, before, rnd = self.hidden or ((), None, None)
        if uid not in cards or before is None or self.gold is None or rnd != self.stage:
            return 1
        cost, spent = self.static["champions"][uid]["cost"], before - self.gold
        return max(1, min(cards.count(uid), spent // cost))

    def add_unit(self, uid, manual=False):
        with self.lock:
            u = self.units.setdefault(uid, {"count": 0, "items": [], "carry": None,
                                            "role": None, "manual": manual})
            # Seen on the board a moment before the shop told: the same one. One that
            # has stood there for longer is another copy
            just = u.pop("auto", False) and time.time() - self.joined.get(uid, 0) < 8
            u["count"] += 0 if just else 1
            self.got[uid] = self.bought[uid] = time.time()
            self.left.discard(uid)
            self.dim.discard(uid)
            self.removed.discard(uid)
            self.doubt.discard(uid)
            self.sale.pop(uid, None)
            self.spare_sale.pop(uid, None)
            self.told.pop(uid, None)
            u["manual"] = u["manual"] or manual
            self.misses[uid] = 0

    def fielded(self):
        """Owned units that can be on the board, given my visible traits."""
        now, out = time.time(), {}
        for k, u in list(self.units.items()):
            if u["manual"] or self.misses[k] < 4:
                u["left"] = None
            else:
                u["left"] = u.get("left") or now
                if now - u["left"] >= GRACE:
                    # bought ones stay mine: a wrong reading of the board must not lose them
                    if u.get("auto") or (now - u["left"] >= FORGET and not u["items"] and k in self.doubt):
                        del self.units[k]
                    continue
            out[k] = u
        return out

    def _lead(self, units, options, now):
        """Best champion for a role. The current one stays unless another is
        clearly stronger, so roles don't swap back and forth."""
        ch = self.static["champions"]

        def worth(k):
            return ((1 + len(units[k]["items"])) * ch[k]["cost"] * min(units[k]["count"], 9) ** 0.6
                    * (1 if "fighter" in ch[k]["role"] else 1.05))
        if not options:
            return None
        top = max(options, key=worth)
        return now if now in options and worth(top) < 1.6 * worth(now) else top

    def board(self):
        """Units for the suggestion engine, with a main carry picked."""
        with self.lock:
            units = self.fielded()
            ch = self.static["champions"]
            carry = self.main.get("carry") if self.main.get("carry") in units else None
            if not carry:
                options = [k for k in units if (units[k]["role"] or ch[k]["role"]) != "tank"]
                carry = self._lead(units, options, self.carry_now)
            tanks = [k for k in units if (units[k]["role"] or ch[k]["role"]) == "tank"]
            tank = self.main.get("tank") if self.main.get("tank") in units else self._lead(units, tanks, self.tank_now)
            return [{"id": k, "items": list(u["items"]), "role": u["role"],
                     "carry": k == carry, "tank": k == tank,
                     "chosen": k == self.main.get("carry"), "count": u["count"]} for k, u in units.items()]


class Reader:
    """OCR of the three regions we care about."""

    def __init__(self, static, threads=None):
        from rapidocr import RapidOCR
        textmem.no_spinning()
        self.ocr = RapidOCR(params={
            "EngineConfig.onnxruntime.intra_op_num_threads": threads or max(2, min(4, (os.cpu_count() or 4) // 4)),
            "Global.log_level": "error",
            # our crops are already enlarged; the default would blow them up again
            "Det.limit_type": "max", "Det.limit_side_len": 1280})
        textmem.remember(self.ocr)
        self.steps, self.health = static["traits"], None
        self.pool, self.stars = ThreadPoolExecutor(4), static.get("starTraits", ())
        self.last_health = 100
        self.found, self.slow_at = {}, {}        # where text was: {part: (when, lines, picture)}; when I last looked the slow way
        self.cards = {}                          # augment cards on screen: name -> its picture
        self.icons, self.at_zero = None, []      # icons arrive later, from a download
        self.shop_row = None                     # (top, bottom) of the name row
        self.row_was = None                      # the last one that was found
        self.money_at = None                     # window size in which quick_money works
        self.more = 0                            # "2+": traits the list has no room for
        self.traits = {norm(t): t for t in static["traits"]}
        self.augs = {norm(a): a for a in static["augments"]}
        self.goods = {norm(n): n for n in [*static.get("specials", ()), *(
            x["name"] for g in ("items", "components") for x in static.get(g, {}).values())]}
        for shown, t in static.get("renamed", {}).items():
            self.traits[norm(shown)] = t
        for t, looks in {"K/DA": ("kvda", "kida", "klda", "k1da", "koa"), "R&B": ("r8b", "rb8")}.items():
            if t in static["traits"]:
                self.traits.update((x, t) for x in looks)
        self.champs = {norm(c["name"]): k for k, c in static["champions"].items()}
        for k, c in static["champions"].items():     # "Akali (K/DA)", "Nunu & Willump"
            self.champs.setdefault(norm(re.split(r" [(&]", c["name"])[0]), k)

    def crop(self, img, box):
        w, h = img.size
        if box is not BOARD:
            box = fit(box, img.size)
        part = img.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
        k = max(1.0, min(4.0, 1600 / h))         # small window: enlarge the text
        return part.resize((max(1, int(part.width * k)), max(1, int(part.height * k))),
                           Image.LANCZOS)

    def lines(self, img, small=1):
        """small: look for text in a picture this much smaller, which is a lot less work. It is still
        read in the full one."""
        det = self.ocr.text_det
        if isinstance(det, textmem.Finder):
            det.small = small
        r = self.ocr(np.asarray(img.convert("RGB"))[:, :, ::-1],
                     use_det=True, use_cls=False, use_rec=True)
        if r is None or r.txts is None:
            return []
        out = []
        for text, box in zip(r.txts, r.boxes):
            xs, ys = [p[0] for p in box], [p[1] for p in box]
            out.append((text, min(xs), min(ys), max(xs), max(ys)))
        return out

    def lines_again(self, what, part, small=1):
        """Like lines, for a part that is looked at all match long. Finding out where the text is takes
        longest, and it mostly is where it was: then only those places are read."""
        a, now, old = np.asarray(part.convert("RGB")), time.time(), self.found.get(what)
        thumb = cv2.resize(a, (max(1, a.shape[1] // 4), max(1, a.shape[0] // 4)), interpolation=cv2.INTER_AREA)
        if old and now - old[0] < AGAIN and old[2].shape == thumb.shape:
            diff = np.abs(old[2].astype(np.int16) - thumb).max(2) > 40
            for _, x0, y0, x1, y1 in old[1]:
                diff[max(0, int(y0 / 4) - 1):int(y1 / 4) + 2, max(0, int(x0 / 4) - 1):int(x1 / 4) + 2] = False
            if diff.sum() <= 2:                  # nothing new beside the texts
                out, same = [], 0
                for text, x0, y0, x1, y1 in old[1]:
                    r = self.ocr(a[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1, ::-1], use_det=False, use_cls=False, use_rec=True)
                    new = r.txts[0].strip() if r is not None and r.txts else ""
                    same += norm(new) == norm(text)
                    if new:
                        out.append((new, x0, y0, x1, y1))
                if same >= .6 * len(old[1]):
                    return out
        out = self.lines(part, small)
        self.found[what] = now, out, thumb
        return out

    def number(self, img, box, top=15):
        """Read a lone digit, which normal text detection tends to skip."""
        x0, y0, x1, y1 = [int(v) for v in box]
        x0, y0 = max(0, x0), max(0, y0)
        if x1 - x0 < 6 or y1 - y0 < 6:
            return None
        part = np.asarray(img.crop((x0, y0, x1, y1)).convert("RGB"))[:, :, ::-1]
        r = self.ocr(part, use_det=False, use_cls=False, use_rec=True)
        if r is None or not r.txts:
            return None
        m = re.search(r"\d{1,3}", r.txts[0])
        low = 0 if top > 15 else 1
        return int(m.group()) if m and low <= int(m.group()) <= top else None

    def word(self, img, x0, y0, x1, y1):
        """Text on one known spot, given in window heights."""
        h = img.height
        part = img.crop((int(x0 * h), int(y0 * h), int(x1 * h), int(y1 * h)))
        k = max(1.0, 48 / part.height)           # what the text reader works at
        part = part.resize((int(part.width * k), int(part.height * k)), Image.LANCZOS)
        r = self.ocr(np.asarray(part.convert("RGB"))[:, :, ::-1],
                     use_det=False, use_cls=False, use_rec=True)
        return r.txts[0].strip() if r is not None and r.txts else ""

    def quick_traits(self, img):
        """The trait panel read row by row on its fixed spots, several times
        faster than read_traits. None when anything about it is doubtful."""
        def row(n):
            y = .2435 + n * .0492
            text = self.word(img, .0975, y, .215, y + .0285)
            name = match(text, self.traits)
            if not name:
                return text, None, None
            if self.steps.get(name) == [1]:
                return text, name, 1
            m = re.match(r"\s*(\d{1,2})\s*(?=[A-Za-z])", text)
            if m:                                # active: the count is in a box
                return text, name, int(m[1])
            count, sure = self.below(img, y, name)
            if sure:
                return text, name, count
            # active, but the number in its box was lost beside the long name
            box = re.sub(r"\D", "", self.word(img, .0975, y, .1225, y + .0285))
            if box and int(box) in range(self.steps[name][0], 13):
                return text, name, int(box)
            return text, name, 1 if self.steps[name][0] == 1 else None       # a lone thin "1"
        rows, out, ended = list(self.pool.map(row, range(9))), {}, False
        for text, name, count in rows:
            if not name:
                if not ended and len(norm(text)) >= 3:
                    return None                  # something is there, but what?
                ended = True
            elif ended or count is None or name in out:
                return None
            else:
                out[name] = count
        self.more = self.read_more(img, out)
        return out or None

    def below(self, img, y, name):
        """The "1/2" under an inactive trait's name. (count, is it certain)"""
        low = self.word(img, .0975, y + .0175, .152 if name in self.stars else .142, y + .042)
        m = re.match(r"\s*(\d)\s*★", low)         # K/DA counts stars: "2★/3★"
        if m and name in self.stars and 0 < int(m[1]) < self.steps[name][0]:
            return int(m[1]), True
        digits, step = re.sub(r"\D", "", low.replace("l", "1").replace("I", "1")), self.steps[name][0]
        good = 2 <= len(digits) <= 3 and digits.endswith(str(step)) and 0 < int(digits[0]) < step
        return (int(digits[0]), True) if good else (None, False)

    def read_more(self, img, traits):
        """The "2+" below a full trait list."""
        m = re.match(r"\s*(\d)\s*[+＋十]", self.word(img, .0444, .6863, .11, .7163)) if len(traits) >= 9 else None
        return int(m[1]) if m else 0

    def read_traits(self, img):
        part = self.crop(img, TRAITS)
        lines, out, tops = self.lines(part), {}, {}
        for text, x0, y0, x1, y1 in lines:
            lead = re.match(r"\s*(\d{1,2})\s*(?=[A-Za-z])", text)
            name = match(text, self.traits)
            if not name:
                continue
            h, count = y1 - y0, int(lead.group(1)) if lead else None
            if count is None:                    # number on the same row, to the left
                for t, a0, b0, a1, b1 in lines:
                    if (re.fullmatch(r"\d{1,2}", t.strip()) and a1 <= x0 + h
                            and b0 < y1 + h * .7 and b1 > y0 - h * .3):
                        count = int(t)
            if count is None:                    # "1/2" just under the name
                for t, a0, b0, a1, b1 in lines:
                    m = re.match(r"\s*(\d{1,2})\D{0,4}/", t)      # "2★ / 3★" too
                    if m and 0 <= b0 - y0 < h * 2 and abs(a0 - x0) < h * 3:
                        count = int(m.group(1))
            if count is None:                    # "2/3" that was read as "213"
                steps = {str(s) for s in self.steps.get(name, ())}
                for t, a0, b0, a1, b1 in lines:
                    m = re.fullmatch(r"\s*(\d)\s*[1lI|/]\s*(\d{1,2})\s*", t)
                    if m and m[2] in steps and 0 <= b0 - y0 < h * 2 and abs(a0 - x0) < h * 3:
                        count = int(m[1])
            if count is None:                    # look closely at the "1/2" itself
                y = (TRAITS[1] + (y0 + y1) / 2 / part.height * (TRAITS[3] - TRAITS[1])) - .0155
                count = self.below(img, y, name)[0]
            if count is None:
                count = self.number(part, (x0 - h * 2.4, y0 - h * .3, x0 - h * .2, y1 + h * .6))
            solo = self.steps.get(name) == [1]    # single-champion traits are always 1
            out[name] = count if count and count <= 15 and not solo else 1
            tops[name] = y0
        # Active traits come first: below an inactive one nothing is active, so a
        # higher number there was read off the icon
        over = False
        for name in sorted(out, key=tops.get):
            step = self.steps[name][0]
            if step == 1 and len(self.steps[name]) == 1:
                continue
            if out[name] < step:
                over = True
            elif over:
                out[name] = 1
        self.more = self.read_more(img, out)
        return out

    def read_shop(self, img):
        """Find the row of names once, then read each slot directly. Reading
        a fixed spot can't 'miss' a name the way text detection can."""
        part = self.crop(img, SHOP)
        slots, scale = [None] * SHOP_SLOTS, part.width / (SHOP[2] - SHOP[0])
        step = SHOP_PITCH * scale
        lost = self.shop_row is None or self.shop_row[3] != img.size
        if lost and self.row_was and self.row_was[3] == img.size and not self.may("shop"):
            self.shop_row, lost = self.row_was, False      # most likely it is where it was
        if lost:
            rows = []
            for text, x0, y0, x1, y1 in self.lines(part):
                if match(text, self.champs):
                    rows.append((y0, y1, x0))
            if len(rows) < 2:
                return slots

            def misfit(start):                   # distance of names from card edges
                first = (start - SHOP[0]) * scale
                return sum(abs((x - first) / step - round((x - first) / step - .03) - .03)
                           for _, _, x in rows)
            start = min(SHOP_STARTS, key=misfit)
            rows.sort()
            self.shop_row = (*rows[len(rows) // 2][:2], (start - SHOP[0]) * scale, img.size)
        self.row_was = self.shop_row
        y0, y1, first, _ = self.shop_row
        pad = (y1 - y0) * 0.15
        for i in range(SHOP_SLOTS):
            box = (int(first + i * step), max(0, int(y0 - pad)),
                   int(first + (i + 0.76) * step), min(part.height, int(y1 + pad)))
            a = np.asarray(part.crop(box).convert("RGB"))[:, :, ::-1]
            res = self.ocr(a, use_det=False, use_cls=False, use_rec=True)
            text = res.txts[0] if res is not None and res.txts else ""
            # "?" = something is there but unreadable, so it is not a purchase
            slots[i] = match(text, self.champs) or slots[i] or (
                "?" if len(norm(text)) >= 3 else None)
        known = sum(bool(s) and s != "?" for s in slots)
        if known == 0 or (known == 1 and slots.count("?") >= 2):
            self.shop_row = None                 # layout moved or shop hidden
        return slots

    def read_collab(self, img, slot, champion):
        """Does this shop card list the trait Collab? None: can't tell."""
        if self.shop_row is None:
            return None
        w, h = img.size
        k, first = max(1.0, min(4.0, 1600 / h)), self.shop_row[2]
        left, step = fit(SHOP, img.size)[0] * w + first / k, (across(SHOP_PITCH + .5, img.size, "middle") - across(.5, img.size, "middle")) * w
        part = img.crop((int(left + slot * step), int(.86 * h), int(left + (slot + .8) * step), int(.955 * h)))
        z = max(1.0, 260 / part.height)
        got = {match(x[0], self.traits, .8) for x in self.lines(
            part.resize((int(part.width * z), int(part.height * z)), Image.LANCZOS))}
        if "Collab" in got:
            return True
        return False if set(champion["traits"]) <= got else None

    def read_streak(self, img):
        """The flame by the gold: orange 3 is 3 wins in a row, blue 3 is -3."""
        (x0, y0, x1, y1), (w, h) = fit((.5405, .815, .5685, .838), img.size), img.size
        a = np.asarray(img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))).astype(int)
        flame = a[:, :int(a.shape[1] * .5)].reshape(-1, 3)
        flame = flame[(flame.max(1) > 110) & (flame.max(1) - flame.min(1) > 60)]
        if len(flame) < 12:
            return 0
        red, _, blue = flame.mean(0)
        part = img.crop((int(x0 * w + (x1 - x0) * w * .64), int((y0 - .003) * h), int((x1 + .006) * w), int((y1 + .003) * h)))
        z = max(1.0, 64 / part.height)
        n = self.number(part.resize((int(part.width * z), int(part.height * z)), Image.LANCZOS), (0, 0, part.width * z, part.height * z), top=30)
        return None if n is None or abs(red - blue) < 25 else n if red > blue else -n

    def read_stage(self, img):
        """((stage, round), level, (xp, needed), gold)"""
        return self.read_round(img), *self.read_money(img)

    def read_round(self, img):
        for box in STAGES:
            a = np.asarray(self.crop(img, box).convert("RGB"))[:, :, ::-1]
            res = self.ocr(a, use_det=False, use_cls=False, use_rec=True)
            m = re.search(r"([1-9])\s*[-–]\s*([1-7])$",
                          res.txts[0].strip() if res is not None and res.txts else "")
            if m and (box is STAGES[0] or m[1] == "1"):
                return int(m[1]), int(m[2])
        return None

    def read_money(self, img):
        level = xp = gold = None
        part = self.crop(img, MONEY)
        lines, full = self.lines(part), part.width / (MONEY[2] - MONEY[0])
        at = None
        for t, x0, y0, x1, y1 in lines:
            m = re.search(r"L[vy][l1I]\.?\s*(\d{1,2})", t)
            if m:
                level, at = int(m[1]), (x0 + x1) / 2 / full
            m = re.search(r"(\d{1,2})\s*/\s*(\d{1,3})$", t)
            if m and int(m[1]) < int(m[2]):
                xp = int(m[1]), int(m[2])
        if at is not None:                       # gold sits a fixed distance from the level
            for t, x0, y0, x1, y1 in lines:
                if re.fullmatch(r"\d{1,3}", t.strip()) and abs((x0 + x1) / 2 / full - at - .342) < .02:
                    gold = int(t)
            if gold is None:
                mid = (at + .342) * full
                gold = self.number(part, (mid - full * .012, part.height * .25,
                                          mid + full * .012, part.height * .9), top=300)
        return level, xp, gold

    def quick_money(self, img):
        """read_money without searching for the text: the three numbers have fixed
        places, which is about ten times faster. Whatever is doubtful there is read
        the slow way, and so is everything until that has worked once in this window."""
        if self.money_at != img.size:
            got = self.read_money(img)
            if None not in got and self._money(img)[:3] == got:
                self.money_at = img.size         # the numbers are where I expect them
            return got
        level, xp, gold, empty = self._money(img)
        if empty:
            return None, None, None              # the whole bar is hidden
        if None in (level, xp, gold) and self.may("money"):
            return self.read_money(img)
        return level, xp, gold

    def may(self, what, every=.6):
        """Is it time for the slow way again? When something covers the text, it finds nothing either,
        and trying with every picture is most of the work there is."""
        now = time.time()
        if now - self.slow_at.get(what, 0) < every:
            return False
        self.slow_at[what] = now
        return True

    def _money(self, img):
        """(level, xp, gold, is there nothing at all) from their fixed places."""
        (x0, y0, x1, y1), (w, h) = fit(MONEY, img.size), img.size
        spot = lambda a, b, c, d: self.word(img, (x0 + (x1 - x0) * a) * w / h, y0 + (y1 - y0) * b,
                                            (x0 + (x1 - x0) * c) * w / h, y0 + (y1 - y0) * d)
        one, two, three = spot(.052, .1, .15, .88), spot(.166, .14, .25, .8), spot(.738, .18, .797, .82)
        level = re.fullmatch(r"L[vy][l1I]\.?\s*(\d{1,2})", one)
        xp = re.fullmatch(r"(\d{1,2})\s*/\s*(\d{1,3})", two)
        gold = re.fullmatch(r"\d{1,3}", three)
        return (int(level[1]) if level else None, (int(xp[1]), int(xp[2])) if xp and int(xp[1]) < int(xp[2]) else None,
                int(gold[0]) if gold else None, not norm(one) and not norm(two))

    @staticmethod
    def find_health(lines, width):
        """My own health: the one large number in the player list."""
        full = width / (PLAYERS[2] - PLAYERS[0])
        for t, x0, y0, x1, y1 in lines:
            x = PLAYERS[0] + (x0 + x1) / 2 / full
            if (re.fullmatch(r"\d{1,3}", t.strip()) and int(t) <= 100 and .934 < x < .949
                    and y1 - y0 > full * .0115):
                return int(t)
        return None

    def small_health(self, part):
        """A single digit is easily missed: look at the column of health only, enlarged."""
        full = part.width / (PLAYERS[2] - PLAYERS[0])
        x, k = int((.930 - PLAYERS[0]) * full), 3
        col = part.crop((x, 0, int((.953 - PLAYERS[0]) * full), part.height))
        col = col.resize((col.width * k, col.height * k), Image.LANCZOS)
        lines = [(t, x + a / k, b / k, x + c / k, d / k) for t, a, b, c, d in self.lines(col)]
        return self.find_health([l for l in lines if len(l[0].strip()) == 1 and l[0].strip() != "0"], part.width)

    def read_augments(self, img):
        """Titles of the three cards on the augment choice screen."""
        part = self.crop(img, AUGMENTS)
        self.cards, places = {}, augments.card_pictures(np.asarray(img))
        cols, lines = [[], [], []], self.lines_again("augments", part)
        for line in lines:
            cols[min(2, int((line[1] + line[3]) / 2 / part.width * 3))].append(line)
        out = []
        for i, col in enumerate(cols):
            col.sort(key=lambda l: l[2])
            texts = [l[0] for l in col]
            # long titles can wrap onto a second line, so try pairs first
            tries = [a + " " + b for a, b in zip(texts, texts[1:])] + texts
            hit = next((m for m in (match(t, self.augs, .88) for t in tries) if m), None)
            if hit and hit not in out:
                out.append(hit)
                self.cards[hit] = places[i]
        if len(out) >= 2:
            return out
        # An item choice (artifacts, radiants, emblems, components): titles that
        # are exactly an item's name, next to each other at the same height
        found = [(m, l[2]) for l in lines for m in [match(l[0], self.goods, .93)] if m]
        for _, y in found:
            row = list(dict.fromkeys(m for m, b in found if abs(b - y) < part.height * .04))
            if len(row) >= 2:
                return row
        return out

    def read_choice(self, img):
        """What an open anvil offers, from left to right: the names under the three to five
        pictures. A long name takes two lines."""
        part = self.crop(img, CHOICE)
        cards = []                               # [middle, [lines]]
        for t, x0, y0, x1, y1 in sorted(self.lines(part), key=lambda l: l[2]):
            x, near = (x0 + x1) / 2, .08 * part.height / (CHOICE[3] - CHOICE[1])
            card = next((c for c in cards if abs(c[0] - x) < near), None)
            card[1].append(t) if card else cards.append([x, [t]])
        found = [match(" ".join(ts), self.goods, .85) or next((m for t in ts for m in [match(t, self.goods, .9)] if m), None)
                 for _, ts in sorted(cards)]
        return list(dict.fromkeys(m for m in found if m))

    def read_players(self, img):
        """[(name, y as a fraction of the window)]"""
        part = self.crop(img, PLAYERS)
        top, height = PLAYERS[1], PLAYERS[3] - PLAYERS[1]
        out = []
        lines = self.lines_again("players", part, .6)
        self.upgrades = self.read_upgrades(part, lines)
        lines = [l for l in lines if not any(l[0] == u[3] for u in self.upgrades)]
        self.health, self.panel, self.facing = self.find_health(lines, part.width), None, None
        if self.health is None and self.last_health <= 35:
            self.health = self.small_health(part)
        if self.health is not None:
            self.last_health = self.health
        damage = next((l for l in lines if re.match(r"damage|healing|shield", l[0].strip(), re.I)), None)
        if damage:                               # one player's damage numbers cover the list
            self.health = None
            who = [l for l in lines if l[4] <= damage[2] + (damage[4] - damage[2]) * .6 and len(norm(l[0])) >= 3]
            arrow = [t.strip() for t, *_ in self.lines(self.crop(img, ARROW))]
            # Folded open, the list of whom I fought last stands left of mine, with name and health
            self.facing, rows = None, [l for l in lines if re.match(r"damage|healing|shield", l[0].strip(), re.I)]
            left = [l for l in who if l[1] < part.width * .35]
            if len(rows) > 1 and left and min(l[1] for l in rows) < part.width * .35:
                his = [l[0].strip() for l in lines if re.fullmatch(r"-?\d{1,3}", l[0].strip()) and l[4] < left[-1][2] and l[1] < part.width * .5]
                self.facing = left[-1][0], int(his[0]) if len(his) == 1 else None
            if who and len(arrow) == 1 and re.fullmatch(r"\d{1,3}", arrow[0]) and int(arrow[0]) <= 100:
                self.panel = who[-1][0], int(arrow[0])
            return []
        # rows with 0 health, as y fractions
        self.at_zero = [top + (l[2] + l[4]) / 2 / part.height * height for l in lines
                        if l[0].strip() in ("0", "O") and l[1] > part.width * .7]
        # who still has health: the number stands alone or is read as one with the name
        self.alive_at = [top + (l[2] + l[4]) / 2 / part.height * height for l in lines
                         if (re.fullmatch(r"[1-9]\d{0,2}", l[0].strip()) and l[1] > part.width * .7) or re.search(r"\D\s+[1-9]\d{0,2}$", l[0])]
        # the names all end at the same x; damage numbers and tooltips do not
        words = [l[3] for l in lines if len(norm(l[0])) >= 3 and not norm(l[0]).isdigit()
                 and not re.search(r"\s+\d{1,3}$", l[0])]
        edge = max(words, default=0, key=lambda e: sum(abs(e - o) < part.width * .06 for o in words))
        for t, x0, y0, x1, y1 in lines:
            merged = re.search(r"\s+\d{1,3}$", t)
            if not merged and abs(x1 - edge) > part.width * .06:
                continue
            t = re.sub(r"\s+\d{1,3}$", "", t.strip())    # health next to the name
            if len(norm(t)) >= 3 and not norm(t).isdigit():
                near = bool(merged) or any(
                    re.fullmatch(r"\d{1,3}|O", l[0].strip()) and l[1] > x1 - 4
                    and abs(l[2] + l[4] - y0 - y1) < (y1 - y0) * 1.6 for l in lines)
                out.append((t, top + (y0 + y1) / 2 / part.height * height, near))
        # An open champion panel covers the list and has text of its own
        if sum(near for *_, near in out) * 2 < len(out) and sum(self.grey(np.asarray(img), y) for _, y, _ in out) < 2:
            return []
        return [(t, y) for t, y, _ in out if not match(t, self.traits, .95)]

    def grey(self, a, y):
        """Is this row somebody who is out? Some living players have a grey picture of their own."""
        return ashen(a, y) and not any(abs(y - z) < .02 for z in self.alive_at)

    def read_upgrades(self, part, lines):
        """[(player, champion, stars, champion text)] from the notes the game puts over the
        player list when somebody makes a 2 or 3-star: name, under it portrait, champion and stars."""
        out, px = [], np.asarray(part.convert("RGB")).astype(int)
        for t, x0, y0, x1, y1 in lines:
            champ, h = self.champs.get(norm(t)), y1 - y0
            if not champ:
                continue
            above = [l for l in lines if 0 < y0 - l[2] < 2.2 * h and -2.5 * h < l[1] - x0 < .5 * h and len(norm(l[0])) >= 3]
            if not above:
                continue
            a = px[int(y1 - .05 * h):int(y1 + .9 * h), max(0, int(x0 - .1 * h)):int(x0 + 3.2 * h)]
            if not a.size:
                continue
            white = ((a.min(2) > 150) & (a[..., 2] >= a[..., 0] - 10)).astype(np.uint8)
            _, _, boxes, _ = cv2.connectedComponentsWithStats(white, connectivity=8)
            stars = sum(.25 * h < bw < .9 * h and .25 * h < bh < .9 * h and area > .25 * bw * bh
                        for _, _, bw, bh, area in boxes[1:])
            if stars in (2, 3):
                out.append((max(above, key=lambda l: l[2])[0], champ, int(stars), t))
        return out

    def read_row(self, img, y, names):
        """The name in the player list row at height y."""
        w, h = img.size
        part = img.crop((int(w - .34 * h), int((y - .024) * h), int(w - .108 * h), int((y + .024) * h)))
        k = max(1.0, min(4.0, 1600 / h))
        part = part.resize((int(part.width * k), int(part.height * k)), Image.LANCZOS)
        known, best = {norm(n): n for n in names}, None
        for t, *_ in sorted(self.lines(part), key=lambda l: -l[3]):
            t = re.sub(r"\s+\d{1,3}$", "", t.strip())
            hit = match(t, known, .7)
            if hit:
                return hit
            if best is None and len(norm(t)) >= 3 and not norm(t).isdigit():
                best = t
        return best if len(names) < 7 else None

    def read_board_names(self, img):
        """Player names above the little legends, as (texts that look like one)."""
        out = []
        for l in self.lines(self.crop(img, BOARD), .6):      # as good at this size, in 95 pictures
            t, n = l[0].strip(), norm(l[0])
            if (3 <= len(n) and len(t) <= 22 and not re.search(r"[/:%.,!?]|\d{4}", t)
                    and not n.isdigit() and n not in NOT_NAMES and not match(t, self.traits) and not match(t, self.champs)):
                out.append(t)
        return out


class Window:
    """Finds and captures the TFT window (Windows only)."""

    def __init__(self, watcher):
        import mss
        self.watcher = watcher
        from ctypes import wintypes
        self.wt = wintypes
        self.u = ctypes.WinDLL("user32", use_last_error=True)
        self.proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.u.EnumWindows.argtypes = [self.proc, wintypes.LPARAM]
        self.u.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.u.IsWindow.argtypes = self.u.IsWindowVisible.argtypes = [wintypes.HWND]
        self.u.GetWindowTextW.argtypes = self.u.GetClassNameW.argtypes = [
            wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.handle, self.checked, self.version = None, 0.0, -1
        self.u.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        self.u.IsIconic.argtypes = [wintypes.HWND]
        self.u.GetForegroundWindow.restype = wintypes.HWND
        self.u.GetAsyncKeyState.argtypes = [ctypes.c_int]
        self.u.GetAsyncKeyState.restype = ctypes.c_short
        self.mss = mss.MSS() if hasattr(mss, "MSS") else mss.mss()
        self.behind, self.covered_ok = None, False  # did the last picture come from the window itself

    def exe(self, h):
        """Program name behind a window, the same thing Task Manager shows."""
        k, pid = ctypes.WinDLL("kernel32"), self.wt.DWORD()
        k.OpenProcess.restype = self.wt.HANDLE
        k.OpenProcess.argtypes = [self.wt.DWORD, self.wt.BOOL, self.wt.DWORD]
        k.CloseHandle.argtypes = [self.wt.HANDLE]
        k.QueryFullProcessImageNameW.argtypes = [
            self.wt.HANDLE, self.wt.DWORD, self.wt.LPWSTR, ctypes.POINTER(self.wt.DWORD)]
        self.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = k.OpenProcess(0x1000, False, pid.value)      # name query only
        if not p:
            return ""
        size, path = self.wt.DWORD(1024), ctypes.create_unicode_buffer(1024)
        ok = k.QueryFullProcessImageNameW(p, 0, path, ctypes.byref(size))
        k.CloseHandle(p)
        return path.value.rsplit("\\", 1)[-1] if ok else ""

    def windows(self):
        found = []

        def each(h, _):
            if self.u.IsWindowVisible(h) and not self.u.IsIconic(h):
                title, cls = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
                self.u.GetWindowTextW(h, title, 256)
                self.u.GetClassNameW(h, cls, 256)
                r = self.wt.RECT()
                self.u.GetClientRect(h, ctypes.byref(r))
                if r.right >= 300 and r.bottom >= 200:
                    found.append((h, title.value, cls.value, r.right, r.bottom,
                                  self.exe(h)))
            return True
        self.u.EnumWindows(self.proc(each), 0)
        return found

    def find(self):
        w = self.watcher
        if (self.handle and self.version == w.choice_version
                and self.u.IsWindow(self.handle) and not self.u.IsIconic(self.handle)):
            return self.handle
        if self.version == w.choice_version and time.time() - self.checked < 1:
            return None
        self.checked, self.version = time.time(), w.choice_version
        found = self.windows()
        self.handle = pick_window(found, w.choice)
        w.windows = [] if self.handle and not w.show_all else [
            {"title": t or "(no title)", "id": [t, c], "size": f"{a}x{b}"}
            for _, t, c, a, b, _e in found if "item helper" not in t.lower()
            and c.lower() not in ("progman", "workerw")]
        return self.handle

    def rect(self, h):
        r, p = self.wt.RECT(), self.wt.POINT(0, 0)
        self.u.GetClientRect(h, ctypes.byref(r))
        self.u.ClientToScreen(h, ctypes.byref(p))
        return p.x, p.y, r.right, r.bottom

    def grab(self):
        self.covered_ok = False
        h = self.find()
        if not h:
            if self.behind:
                self.behind.stop()
            return None
        x, y, w, hh = self.rect(h)
        if w < 300 or hh < 200:
            return None
        self.behind = self.behind or capture.Behind()
        try:
            offset = capture.inside(self.u, h, x, y)
            img = offset and self.behind.grab(h, offset, (w, hh))
        except Exception:                # reading the screen still works
            img = None
        if img:
            self.covered_ok = True
            return img
        s = self.mss.grab({"left": x, "top": y, "width": w, "height": hh})
        return capture.picture(np.frombuffer(s.bgra, np.uint8).reshape(s.size[1], s.size[0], 4))

    def front(self):
        """Is the game or the helper the window in use? Otherwise something
        else may cover the game, and that is nobody's business."""
        if self.covered_ok:              # the picture holds the game window only
            return True
        h = self.u.GetForegroundWindow()
        if h and h == self.handle:
            return True
        title = ctypes.create_unicode_buffer(256)
        self.u.GetWindowTextW(h, title, 256)
        return title.value.startswith("TFT Item Helper")

    def clicked(self):
        """Mouse position in the game window (fractions) while pressed."""
        if not self.u.GetAsyncKeyState(1) & 0x8000:
            return None
        h = self.find()
        if not h or self.u.GetForegroundWindow() != h:
            return None
        p = self.wt.POINT()
        self.u.GetCursorPos(ctypes.byref(p))
        x, y, w, hh = self.rect(h)
        return ((p.x - x) / w, (p.y - y) / hh) if w and hh else None


class Watcher:
    def __init__(self, game, debug_dir):
        self.eyes, self.watched, self.round, self.portraits = enemies.Eyes(), 0.0, (None, 0.0), None
        self.fight = 0                           # how many red health bars there are
        self.asked_in, self.foe = 0, None        # foe: (round, when I last looked for his name, when to look again)
        self.under = None                        # what was under my health bars then, and what was read there
        self.items_at = 0.0                      # when items were last looked for
        self.asked = Counter()                   # shop cards looked at for Collab
        self.game, self.debug_dir = game, debug_dir
        self.status, self.players, self.want_debug = "Starting", [], False
        self.players_at, self.hurried, self.reading = 0.0, 0, False
        self.shop, self.icon_count = [], None
        self.away, self.row = False, None        # another board on screen; its row in the list
        self.panel, self.traits, self.read_at = None, None, 0.0
        self.more = 0
        self.slow, self.doubts, self.kept = False, 0, {}
        self.split = False                       # shop, items and faces are read by their own loops
        self.shop_img, self.shop_row = None, None   # the picture the shop was read from; its row of names
        self.took = {}                           # loop -> (seconds it took, the longest since the last recording)
        self.bars_at = 0.0                       # when the health bars were last looked at
        self.passed_on = {}                      # what was last read: (reading, since when)
        self.now, self.front = None, False       # the newest picture; is the game in use
        self.faces, self.faces_in = Faces(os.path.dirname(debug_dir)), 0
        self.came = {}                           # place on the bench -> since when somebody stands there
        self.lone = None                         # (champion, place, since): the one bar like nobody, and whose it must be
        self.windows, self.choice, self.choice_version = [], None, 0
        self.show_all = False                    # list the windows even if one was found
        self.choice_file = os.path.join(os.path.dirname(debug_dir), "window.json")
        try:
            with open(self.choice_file, encoding="utf-8") as f:
                self.choice = json.load(f)
        except (OSError, ValueError):
            pass

    def choose(self, ident):
        self.choice = [str(ident[0]), str(ident[1])]
        self.show_all = False
        self.choice_version += 1
        self.windows = []
        with open(self.choice_file, "w", encoding="utf-8") as f:
            json.dump(self.choice, f)

    def choose_again(self):
        """Forget the chosen window and offer the list again."""
        self.choice, self.show_all = None, True
        self.choice_version += 1
        if os.path.exists(self.choice_file):
            os.remove(self.choice_file)

    def start(self):
        if sys.platform != "win32":
            self.status = "Screen reading only works on Windows"
            return
        try:                                     # real pixels on scaled displays
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
        except OSError:
            pass
        try:                                     # the game always goes first
            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = ctypes.c_void_p
            kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)      # below normal
        except (OSError, AttributeError):
            pass
        cv2.setNumThreads(1)                     # handing out such small pieces of work costs more than it saves
        threading.Thread(target=self._scan, daemon=True).start()
        threading.Thread(target=self._mouse, daemon=True).start()

    def on_click(self, x, y):
        now = time.time()
        if x < 0.8 or not PLAYERS[1] < y < PLAYERS[3] or not self.players:
            return
        if now - self.players_at > 8:   # the list reorders; don't guess
            return
        name, at = min(self.players, key=lambda p: abs(p[1] - y))
        ys = [p[1] for p in self.players]
        if abs(at - y) < 0.04:
            self.game.click(name, now)
        elif len(ys) >= 7 and min(ys) - .1 < y < max(ys) + .1:
            self.game.click("me", now)                # the one row without a name

    def _mouse(self):
        win, down = Window(self), False
        while True:
            try:
                pos = win.clicked()
                if pos and not down:
                    self.on_click(*pos)
                down = pos is not None
            except Exception:
                pass
            time.sleep(0.03)

    def whose(self, texts):
        """Turn texts above the board into {"me", opponent names}."""
        g, found, fresh = self.game, set(), []
        known = {norm(n): n for n in g.names}
        for t in texts:
            if g.my_name and match(t, {norm(g.my_name): "me"}, .75):
                found.add("me")
            elif match(t, known, .75):
                found.add(match(t, known, .75))
            else:
                fresh.append(t)
        if not found and len(fresh) == 1:
            if len(g.names) >= 7:                # everyone else is known: it's me
                found.add("me")
            elif g.my_name:                      # an opponent missing from the list
                found.add(fresh[0])
        return found

    def step(self, img, reader, tick):
        """One look at everything. The program runs both halves side by side."""
        if self.board(img, reader):
            return True
        self.rest(img, reader, tick)

    def items(self, img, reader):
        """Items on my champions. Takes a while, so it has its own loop."""
        g = self.game
        rnd = g.stage
        if reader.icons and rnd and rnd[0] >= 2 and rnd[1] == 4:
            g.see_carousel(reader.icons.carousel(np.asarray(img)[:, :, ::-1]), rnd)
        if reader.icons and not self.elsewhere(img):
            a, now = np.asarray(img), time.time()
            # A fight: nobody gets items there, and looking for them is a lot of work
            if now - self.items_at < ITEMS_REST and len(red_bars(a)) > 1:
                return
            # As long as the same bars are there and nothing changes right under them, nobody's items do
            h, mid, rows = a.shape[0], a.shape[1] / 2, {}
            for x, y, *_ in health_bars(a)[3]:
                left, up = int(mid + (x - .045) * h), int((y + .003) * h)
                rows[round(x * 100), round(y * 100)] = a[up:up + int(.03 * h), max(0, left):left + int(.1 * h)]
            if (self.under and now - self.items_at < ITEMS_SAME and rows.keys() == self.under[0].keys()
                    and not any(changed(self.under[0][k], rows[k]) for k in rows)):
                (groups, enemies), reader.icons.places, reader.icons.badges = self.under[1:]
            else:
                groups, enemies = reader.icons.equipped(a[:, :, ::-1])
                self.items_at, self.under = now, (rows, (groups, enemies), reader.icons.places, reader.icons.badges)
            if not self.away:
                badges = getattr(reader.icons, "badges", ())
                whose = None if enemies or not groups else self.wearers(a, reader.icons.places)
                g.see_equipped(groups, g.static["itemValues"], g.static["best"], enemies,
                               marks_of(a, reader.icons.places) if groups else None,
                               [(x / a.shape[0], y / a.shape[0]) for x, y in reader.icons.places] if groups else None,
                               *(whose or (None, None)))
                if badges and not enemies:
                    g.see_emblems(list(zip(self.wearers(a, [at for at, _ in badges])[0], [alone for _, alone in badges])),
                                  {k for k, at in zip(whose[0], reader.icons.places) if k and at not in [b for b, _ in badges]} if whose else ())
                elif g.badges and whose:
                    g.see_emblems([], {k for k in whose[0] if k})

    def wearers(self, a, places):
        """The champion above each row of items, or None, and who it can't be there. The
        row starts right under the left end of his bar."""
        h, w = a.shape[:2]
        bars = [t for t in self.faces.tracks if time.time() - t["at"] < 2]
        out, isnt = [], []
        for x, y in places:
            up = [t for t in bars if -.042 < (x - w / 2) / h - t["x"] < .01 and .005 < y / h - t["y"] < .014]
            names = [t["name"] for t in up if t["name"]]
            out.append(names[0] if len(names) == 1 else None)
            there = {t["name"] for t in bars if t["name"] and t["seat"] is None and t["n"] > 1 and t not in up}
            unlike = up[0]["isnt"] or () if len(up) == 1 else ()      # looks deceive when he moves or glows
            isnt.append({**dict.fromkeys(unlike, 5), **dict.fromkeys(there, 30)})
        return out, isnt

    def learn_new(self, bars):
        """One champion of mine whose face I don't know, one bar on the bench that is
        like nobody and came there when I got him, and everybody else I own stands
        there by name: that is him. Seen so for a second, since a bar can be covered
        or glow for a moment."""
        g, was, now = self.game, self.lone, time.time()
        self.lone, there = None, {b["seat"] for b in bars}
        self.came = {k: self.came.get(k, now) for k in there if k is not None}
        new = [k for k in g.units if not self.faces.knows(k)]
        bare = [b for b in bars if not b["name"] or b.get("draft")]      # known from his 3D model only: learn the real look
        if len(new) != 1 or len(bare) != 1 or set(g.units) - {new[0]} - {b["name"] for b in bars}:
            return
        k, b = new[0], bare[0]
        if b["seat"] is None or b["stars"] != 1 or stars(g.units[k]["count"]) != 1:
            return
        if not -3 < self.came[b["seat"]] - g.got.get(k, 0) < 8:
            return
        if self.faces.rank(self.faces.small, b["x"], b["y"], b["seat"])[0][0] < .88:
            return
        same = was and was[:2] == (k, b["seat"])
        self.lone = k, b["seat"], was[2] if same else now
        if same and now - was[2] >= 1:
            self.faces.learn(k, b["x"], b["y"], b["seat"])

    def look(self, img, where=None):
        """Who the champions at the health bars are, by how they look."""
        g, now = self.game, time.time()
        if self.elsewhere(img) or not g.level:
            return
        if self.faces_in != g.games:
            self.faces.new_game()
            self.faces_in = g.games
        a = np.asarray(img)
        where = health_bars(a)[3] if where is None else where
        if a.shape[0] < 500 or not where:
            return
        bars = self.faces.look(a, where, set(g.units), now)
        if self.away:                            # turned to somebody else's board meanwhile
            return
        self.learn_new(bars)
        g.see_faces(bars, now)
        if g.my_traits.get("Heartsteel", 0) >= 3:
            on = [(b["name"], b["x"], b["y"]) for b in bars if b["seat"] is None]
            if len(on) < len(bars):              # in a fight some have left the picture, so who is left says nothing
                on = augments.named(on, [b["isnt"] or () for b in bars if b["seat"] is None], g.team or (), "Heartsteel" in g.emblems)
                g.taken.calm = now
            # Without anybody on the bench it may be a fight, where the heart is easily hidden
            for which in ("bias", "blue") if g.my_traits["Heartsteel"] >= 5 else ("bias",):
                who, sure = augments.who_has(a, on, which == "blue")
                if who and sure or who is not None and len(on) < len(bars):
                    with g.lock:
                        g.taken.see_bias(who, now, which, sure)

    def board(self, img, reader):
        """Whose board is it and what is on it. Must be quick, because a look
        at another player can be short. True: look again right away."""
        a, g, now = np.asarray(img), self.game, time.time()
        away, y = viewing(a)
        gone = away or y is not None
        if not self.split:
            self.away = gone
        owner = "me"
        if gone:
            owner, h, w = None, a.shape[0], a.shape[1]
            if y is not None:
                row = a[int((y - .02) * h):int((y + .02) * h), int(w - .3 * h):int(w - .118 * h)]
                if self.row and abs(self.row[0] - y) < .004 and self.row[2] and not changed(self.row[1], row):
                    owner = self.row[2]
                else:
                    owner = reader.read_row(img, y, g.names)
                    self.row = (y, row.copy(), owner)
            if not owner:                        # the list is covered: names above the board
                names = self.whose(reader.read_board_names(img)) - {"me"}
                owner = names.pop() if len(names) == 1 else None
        turned = owner != g.owner
        g.look(owner, now)
        x0, y0, x1, y1 = fit(TRAITS, img.size)
        panel = a[int(y0 * a.shape[0]):int(y1 * a.shape[0]), int(x0 * a.shape[1]):int(x1 * a.shape[1])]
        still = not changed(self.panel, panel)
        # An unchanged panel needs no second reading, only a check now and then
        if still and not turned and self.traits is not None and now - self.read_at < 4:
            return g.see_board(self.traits, True, now, self.more)
        fast = None if self.slow else reader.quick_traits(img)
        if fast is None and not turned and not self.slow and self.traits is not None and not reader.may("traits", .4):
            return False                         # covered, and looked at the slow way a moment ago
        if fast is None or still:                # an unchanged picture: time to double-check
            full = reader.read_traits(img)
            if fast is None or set(full) - set(fast):      # same names: the fast one counts better
                if fast is not None:
                    self.doubts += 1
                    self.slow = self.doubts >= 3     # the rows are elsewhere in this window
                fast = full
        self.traits, self.panel, self.read_at, self.more = fast, panel.copy(), time.time(), reader.more
        self.hurried = self.hurried + 1 if g.see_board(self.traits, still, now, self.more) else 0
        return 0 < self.hurried < 5              # a flickering panel must not block the rest

    def cached(self, img, box, read):
        """read(img), or its last answer while that part has not changed."""
        a, (x0, y0, x1, y1) = np.asarray(img), box if box is BOARD else fit(box, img.size)
        h, w = a.shape[:2]
        part, now, old = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)], time.time(), self.kept.get(box)
        if old and now - old[2] < 5 and not changed(old[0], part):
            return old[1]
        value = read(img)
        self.kept[box] = (part.copy(), value, now)
        return value

    def since(self, what, value, at):
        """How long this reading has been the same, in seconds from picture to
        picture. 0: it is new. at: when the picture was taken."""
        old = self.passed_on.get(what)
        if old is None or old[0] != value:
            self.passed_on[what] = value, at
            return 0
        return max(1e-3, at - old[1])

    def quick(self, img, reader):
        """Shop, round, level and gold: what changes with every click, so nothing
        slow may come before it. The game takes a reading that comes twice for true.
        Now that they come many times a second, the second one has to be a moment
        later, or a card in mid-air would count."""
        g, mine, shop = self.game, not self.elsewhere(img), None
        if mine:
            shop = list(self.cached(img, SHOP, reader.read_shop))
            self.shop, self.shop_img, self.shop_row = shop, (img, shop), reader.shop_row
            # Five names, or three where all are new, are another shop: show it now.
            # What was bought is counted once it is sure
            if self.split:
                names = [(a, b) for a, b in zip(g.shop, shop) if b]
                whole = "?" not in shop and (len(names) == 5 or len(names) > 2 and all(a != b for a, b in names))
                with g.lock:
                    g.shelf = shop if whole else None if shop == g.shop else g.shelf
        rnd = self.cached(img, (STAGES[0][0], .002, STAGES[1][2], .034), reader.read_round)
        money = self.cached(img, MONEY, reader.quick_money)
        at = getattr(img, "at", None) or time.time()
        old, gold = self.since("money", (rnd, money), at), self.since("gold", money[2], at)
        cards = mine and self.since("shop", shop, at)
        if not self.split or not old or old >= SURE:
            g.see_stage(rnd, *money)
        # After the gold the shop is looked at anew: the card I paid for may still be flying off
        # New cards count soon. A card that is gone may only be turning over in a reroll
        gone = mine and any(a and a != "?" and not b for a, b in zip(g.shop, shop))
        if mine and (not self.split or not cards or min(cards, gold) >= (GONE if gone else SURE)):
            g.see_shop(shop)
            if self.split and g.shop == shop:
                g.shelf = None                   # sure now
        if mine and self.split and at - self.bars_at >= .25:
            self.bars_at = at
            g.see_bars(*health_bars(np.asarray(img))[:3])
            g.see_sign(free_sign(np.asarray(img)))

    def watch_them(self, img, reader):
        """Whom I'm fighting: the name above the other little legend. No click needed."""
        g, now = self.game, time.time()
        if now - self.watched < .7:
            return
        self.watched = now
        self.fight = len(enemies.red_bars(np.asarray(img)))
        if self.fight < 2 or self.calm() or self.elsewhere(img) or g.fighting[0] == g.stage:
            return                               # it's the same one for the whole fight
        last = self.foe if self.foe and self.foe[0] == g.stage else (g.stage, 0.0, .75)
        if now - last[1] < last[2]:
            return
        names = self.whose(reader.read_board_names(img)) - {"me"}
        who = names.pop() if len(names) == 1 else None
        if who in g.names:
            g.facing(who)
        self.foe = g.stage, now, min(FOE, 2 * last[2])       # no name to be seen: less and less often

    def calm(self):
        """Nobody to fight now: creeps, or the round is so new that red bars are left from the last fight."""
        rnd, now = self.game.stage, time.time()
        if rnd != self.round[0]:
            self.round = rnd, now
        return not rnd or rnd[0] == 1 or rnd[1] == 7 or now - self.round[1] < 8

    def spot_them(self, img):
        """Who stands on the other side, in a fight or on a board I look at."""
        g, away = self.game, self.elsewhere(img)
        who = g.owner if away and g.owner != "me" and not g.unsure else None
        if self.eyes is False or away and who not in g.names or not away and self.calm():
            return
        try:
            found = self.eyes.look(np.asarray(img))
            if found:
                g.see_them(who, found, time.time())
        except Exception:                        # no network here: the rest must go on
            traceback.print_exc()
            self.eyes = False

    def elsewhere(self, img):
        """Is somebody else's board on screen, or was it in this picture?"""
        return self.away or getattr(img, "away", False)

    def rest(self, img, reader, tick):
        """Player list, items and augments, in turns."""
        self.watch_them(img, reader)
        turn, g, traits, mine = tick % 4, self.game, self.traits or {}, not self.elsewhere(img)
        if not self.split:
            self.quick(img, reader)
        if mine:
            if self.asked_in != g.games:
                self.asked, self.asked_in = Counter(), g.games
            if g.collab is None and self.shop_img:     # one card at a time, so nothing waits for it
                (shown, shop), reader.shop_row = self.shop_img, self.shop_row
                for i, u in enumerate(shop):
                    if u and u != "?" and self.asked[u] < 2 and u not in g.collab_seen:
                        self.asked[u] += 1
                        has = reader.read_collab(shown, i, g.static["champions"][u])
                        if has is not None:
                            g.see_collab(u, has)
                        break
            if not self.split:
                *bars, where = health_bars(np.asarray(img))
                g.see_bars(*bars)
                g.see_sign(free_sign(np.asarray(img)))
                self.look(img, where)
            if g.gold_try is not None:           # with the whole bar hidden, what is read there is the carousel's clock
                g.see_streak(self.cached(img, STREAK, reader.read_streak))
        if turn == 1 or (len(g.names) < 7 and tick < 40):
            found = self.cached(img, PLAYERS, reader.read_players)
            health, panel = reader.health, getattr(reader, "panel", None)
            if panel and g.my_panel(*panel):
                health = panel[1]
            g.see_health(health)
            facing = getattr(reader, "facing", None)
            name = facing and match(facing[0], {norm(n): n for n in g.names}, .75)
            if name or panel:
                try:
                    self.portraits = self.portraits or portraits.Portraits()
                    if name:
                        g.see_list(name, self.portraits.look(np.asarray(img)), facing[1])
                    if panel and g.my_panel(*panel):
                        g.see_my_list(self.portraits.look(np.asarray(img), portraits.MINE))
                except Exception:
                    traceback.print_exc()
            if g.health is not None:
                reader.last_health = g.health    # what I believe, not what was last read
            g.see_names([n for n, _ in found])
            g.see_upgrades(getattr(reader, "upgrades", ()))
            if g.names:                          # keep only real player names
                known = {norm(n): n for n in g.names}
                found = [(m, y) for m, y in ((match(t, known, .7), y) for t, y in found) if m]
            if found:
                self.players, self.players_at = found, time.time()
                a = np.asarray(img)
                out = {m for m, y in found if any(abs(y - z) < .02 for z in reader.at_zero)}
                grey, t = {m for m, y in found if ashen(a, y, True)}, time.time()
                g.born_grey = {m: g.born_grey.get(m, (t, t))[:1] + (t,) if m in grey else g.born_grey[m] for m in {*grey, *g.born_grey}}
                g.see_alive({m for m, _ in found}, out, {m for m, y in found if reader.grey(a, y)}
                            - {m for m, (first, last) in g.born_grey.items() if last - first > 30})      # who goes out right now has the ring for a moment
        # An anvil can be opened at any time, also in a fight on somebody else's board
        open_ = choosing(np.asarray(img))
        g.see_anvil(self.cached(img, CHOICE, reader.read_choice) if open_ else None)
        if mine and not open_ and (turn == 3 or (turn == 1 and g.augments)):
            # The choice screen hides the shop, so with cards for sale there is no need to
            # look, unless he has just chosen: a card may be read only while the screen fades
            if self.split and not g.augments and sum(bool(a and a != "?") for a in self.shop) >= 3:
                reader.cards = {}
                g.see_augments([])
            else:
                g.see_augments(self.cached(img, AUGMENTS, reader.read_augments))
            if g.augments:
                if len(reader.cards) >= 2:
                    with g.lock:
                        g.taken.see_cards(reader.cards, g.stage)
            elif any(g.taken.cards):
                small = augments.row(np.asarray(img))
                with g.lock:
                    g.taken.see_row(small, g.stage)
        if mine and reader.icons and turn in (1, 3):    # elsewhere it is their item bench
            slots = self.cached(img, SLOTS_AT, lambda i: reader.icons.bench(np.asarray(i)[:, :, ::-1]))
            g.see_bench(slots, components(slots) if slots else {})
        if turn == 2 and not self.split:
            self.items(img, reader)
        shop = self.shop
        if self.want_debug:
            self.want_debug = False
            os.makedirs(self.debug_dir, exist_ok=True)
            img.save(os.path.join(self.debug_dir, "screen.png"))
            with open(os.path.join(self.debug_dir, "read.json"), "w", encoding="utf-8") as f:
                json.dump({"size": img.size, "traits": traits, "shop": shop,
                           "round": self.game.stage, "level": self.game.level,
                           "xp": self.game.xp, "gold": self.game.gold,
                           "health": self.game.health,
                           "augments": self.game.augments,
                           "bench": self.game.bench_try, "equipped": self.game.equipped_try,
                           "icons": len(reader.icons.keys) if reader.icons else 0,
                           "players": self.players, "names": self.game.names,
                           "owner": self.game.owner}, f, indent=1)
            if sys.platform == "win32":
                os.startfile(self.debug_dir)     # show the user the two files
        self.reading = bool(traits or any(shop))
        self.status = "Reading TFT" if self.reading else "Waiting for your board to show"

    def _scan(self):
        try:
            self.status = "Loading text reader"
            win = Window(self)
            # The second reads what can wait, so it takes one processor and leaves the rest to the shop
            reader, second, third = (Reader(self.game.static, n) for n in (None, 1, None))

            def fetch():
                icons = Icons(download(self.game.static, os.path.join(
                    os.path.dirname(self.debug_dir), "icons")))
                second.icons = icons if icons.ready else None
                self.icon_count = len(icons.keys)
            threading.Thread(target=fetch, daemon=True).start()
        except Exception as e:
            self.status = f"Screen reader failed to start: {e}"
            return
        self.split = True
        threading.Thread(target=self._scan_quick, args=(third,), daemon=True).start()
        threading.Thread(target=self._scan_rest, args=(second,), daemon=True).start()
        threading.Thread(target=self._scan_items, args=(second,), daemon=True).start()
        threading.Thread(target=self._scan_faces, daemon=True).start()
        threading.Thread(target=self._scan_them, daemon=True).start()
        threading.Thread(target=self._scan_board, args=(reader,), daemon=True).start()
        while True:
            t = time.time()
            try:
                img, self.front = win.grab(), win.front()
                if img is None:
                    self.status, self.reading = "Waiting for the TFT window", False
                else:                            # known before anybody reads this picture
                    away, y = viewing(np.asarray(img))
                    img.away, img.at = away or y is not None, t
                    self.away = img.away
                self.now = img
                self.clock("grab", t)
            except Exception as e:
                self.status, self.reading = f"Read error: {e}", False
            time.sleep(max(0.02, (0.08 if self.now else 0.6) - (time.time() - t)))

    def clock(self, loop, start):
        """How long a look took, for the recording: only his computer can tell."""
        s = time.time() - start
        self.took[loop] = s, max(s, self.took.get(loop, (0, 0))[1])

    def _scan_items(self, reader):
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None:
                    self.items(img, reader)
                    self.clock("items", t)
            except Exception as e:
                self.status = f"Read error: {e}"
            time.sleep(max(0.3, 1 - (time.time() - t)))

    def _scan_them(self):
        """Fights are over in half a minute, so this has its own loop."""
        done = None
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None and img is not done:
                    self.spot_them(img)
                    self.clock("them", t)
                    done = img
            except Exception as e:
                self.status = f"Read error: {e}"
            time.sleep(max(.3, 1 - (time.time() - t)))

    def _scan_faces(self):
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None:
                    self.look(img)
                    self.clock("faces", t)
            except Exception as e:
                self.status = f"Read error: {e}"
            time.sleep(max(0.2, (1 if self.fight > 1 else .4) - (time.time() - t)))     # in a fight nobody is bought or sold on the board

    def _scan_board(self, reader):
        done = None
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None and img is not done:
                    self.board(img, reader)
                    self.clock("board", t)
                    done = img
            except Exception as e:
                self.status, self.reading = f"Read error: {e}", False
            time.sleep(max(0.02, 0.08 - (time.time() - t)))

    def _scan_quick(self, reader):
        done = None
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None and img is not done:
                    self.quick(img, reader)
                    self.clock("quick", t)
                    done = img
            except Exception as e:
                self.status, self.reading = f"Read error: {e}", False
            time.sleep(max(0.02, 0.1 - (time.time() - t)))

    def _scan_rest(self, reader):
        tick, done = 0, None
        while True:
            t, img = time.time(), self.now
            try:
                if img is not None and img is not done:
                    self.rest(img, reader, tick)
                    self.clock("rest", t)
                    tick, done = tick + 1, img
            except Exception as e:
                self.status, self.reading = f"Read error: {e}", False
            time.sleep(max(0.05, REST - (time.time() - t)))   # no hurry, and the game needs the processor
