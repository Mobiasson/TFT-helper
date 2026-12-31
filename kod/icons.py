"""Recognises item icons on screen: the item bench and items on champions."""
import os
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

SLOT = (0.0051, 0.0287, 0.2425, 0.2835)          # first bench slot: x0, x1, y0, y1
SLOT_STEP, SLOTS = 0.0498, 10
BOARD = (0.12, 0.10, 0.80, 0.80)                 # where champions stand
FRAME = .55                # so much more gold on a frame than around it
ICON, ICON_STEP = 0.0117, 0.01367                # size and spacing of items on a champion


def inner(img, cut):
    h, w = img.shape[:2]
    return img[int(h * cut):int(h * (1 - cut)), int(w * cut):int(w * (1 - cut))]


def vector(img):
    """Small normalised version, without the corner where a count can sit."""
    img = cv2.resize(img, (32, 32), interpolation=cv2.INTER_AREA).astype("float32")
    keep = np.ones((32, 32), bool)
    keep[:14, :15] = False
    v = img[keep].ravel()
    v -= v.mean()
    return v / (np.linalg.norm(v) + 1e-6)


def download(static, folder):
    """{key: image} for components ("c" + letter) and finished items."""
    os.makedirs(folder, exist_ok=True)
    jobs = [("c" + k, c["icon"]) for k, c in static["components"].items()]
    jobs += [(k, i["icon"]) for k, i in static["items"].items()]
    jobs += [("x" + n, url) for n, url in static.get("tools", {}).items()]     # Reforger and the like

    def one(job):
        key, url = job
        path = os.path.join(folder, key + ".png")
        if not os.path.exists(path) and url:
            req = urllib.request.Request(url, headers={"User-Agent": "tft-item-helper"})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
        raw = np.fromfile(path, np.uint8)        # imread can't open every Windows path
        return key, cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)

    def safe(job):
        try:
            return one(job)
        except Exception:
            return job[0], None
    with ThreadPoolExecutor(8) as pool:
        return {k: v for k, v in pool.map(safe, jobs) if v is not None}


class Icons:
    def __init__(self, images):
        self.art = {}
        for k, img in images.items():
            if img.ndim == 3 and img.shape[2] == 4:
                img = (img[:, :, :3] * (img[:, :, 3:] / 255.0)).astype("uint8")
            self.art[k] = img
        self.keys = [k for k in self.art if not k.startswith("x")]     # what a champion can wear, and components
        self.lying = self.keys + [k for k in self.art if k.startswith("x")]       # what can lie on the bench
        self.vectors = np.stack([vector(inner(self.art[k], .06)) for k in self.lying]) if images else None
        self.cache, self.places, self.badges = {}, [], []
        self.pool = ThreadPoolExecutor(3)        # three items at a time, so a new item shows sooner

    @property
    def ready(self):
        """A missing icon or two only leaves that item unknown."""
        return sum(k.startswith("c") for k in self.keys) >= 6

    def bench(self, img):
        """What lies on the item bench: [None | key | "x" + tool | "?"], or None if the
        bench is not on screen (carousel, loading, menus)."""
        h, w = img.shape[:2]
        w = min(w, h * 16 / 9)                   # the interface scales with the height
        x0, x1, y0, y1 = SLOT[0] * w, SLOT[1] * w, SLOT[2] * h, SLOT[3] * h
        shift, out = max(1, round(w * .0012)), []
        for n in range(SLOTS):
            top = y0 + n * SLOT_STEP * h
            slot = img[int(top):int(top + y1 - y0) + 1, int(x0):int(x1) + 1]
            if inner(slot, .2).mean() < 12:
                out.append(None)
                continue
            if inner(slot, .2).std() < 8:          # one flat colour is no item: something lies over the window
                out.append("?")
                continue
            tries = []
            for dy in range(-shift, shift + 1):
                for dx in range(-shift, shift + 1):
                    part = img[int(top) + dy:int(top + y1 - y0) + 1 + dy,
                               max(0, int(x0) + dx):int(x1) + 1 + dx]
                    tries += [vector(inner(part, .08)), vector(inner(part, .13))]
            best = (np.stack(tries) @ self.vectors.T).max(axis=0)
            i = int(best.argmax())
            clear = best[i] - np.partition(best, -2)[-2] > .2
            out.append(self.lying[i] if best[i] > .82 or (best[i] > .7 and clear) else "?")
        return out if out.count("?") <= 6 else None

    def equipped(self, img):
        """Items on champions, as groups that hang together. Returns (mine,
        number of enemy groups), told apart by the colour of the health bar."""
        h, w = img.shape[:2]
        ui = min(w, h * 16 / 9)                  # the interface scales with the height
        size = ICON * ui
        if size < 13:
            return None, 0                       # window too small to tell icons apart
        x0, y0, x1, y1 = [int(v * s) for v, s in zip(BOARD, (w, h, w, h))]
        area, hits = img[y0:y1, x0:x1], []
        spots = self._under_bars(area, size, ICON_STEP * ui)
        # look for candidates at half size first, then check those in full
        half = cv2.resize(area, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) if size > 20 else area
        k = .5 if size > 20 else 1.0
        # without colours: a third of the work, and the check in full has them
        half = cv2.cvtColor(half, cv2.COLOR_BGR2GRAY)

        def places(key):
            small, found = self._scaled(key, round(size * k), True), []
            for a, b, c, d in spots:
                part = half[int(b * k):int(d * k), int(a * k):int(c * k)]
                if min(part.shape) < len(small):
                    continue
                m = cv2.matchTemplate(part, small, cv2.TM_CCOEFF_NORMED)
                for _ in range(4):
                    _, v, _, (px, py) = cv2.minMaxLoc(m)
                    if v < .55:
                        break
                    m[max(0, py - 5):py + 6, max(0, px - 5):px + 6] = -1
                    found.append((v, px + int(a * k), py + int(b * k)))
            out = []
            for _, x, y in sorted(found, reverse=True):      # the squares overlap a little
                if all(abs(x - p) > 5 or abs(y - q) > 5 for p, q in out):
                    out.append((x, y))
            return out[:4]

        def look(key):
            found = []
            for px, py in places(key):
                v, fx, fy = self._refine(area, key, px / k, py / k, size)
                if v > .84:
                    found.append((v, key, fx, fy))
                elif v > .6 and key == "WR":     # the number under Guinsoo's hides the lower part
                    v, fx, fy = self._refine(area, key, px / k, py / k, size, .55)
                    if v > .88:
                        found.append((v - .1, key, fx, fy))
            return found
        for found in self.pool.map(look, [k for k in self.keys if not k.startswith("c")]):
            hits += found
        for a, b, c, d in spots:
            hits += [(v, key, x + a, y + b) for v, key, x, y in self._framed(area[b:d, a:c], size)]
        hits.sort(reverse=True)
        kept = []
        for v, key, x, y in hits:
            if all(abs(x - b) > size * .6 or abs(y - c) > size * .6 for _, b, c in kept):
                kept.append((key, x, y))
        groups = []
        for key, x, y in sorted(kept, key=lambda t: t[1]):
            for g in groups:
                gap = (x - g[-1][1]) / (ICON_STEP * ui)
                if abs(y - g[-1][2]) < size * .25 and len(g) < 3 and (.8 < gap < 1.2 or 1.8 < gap < 2.2):
                    g.append((key, x, y))
                    break
            else:
                groups.append([(key, x, y)])
        mine, enemies = [], 0
        for g in groups:
            self._neighbours(area, g, size, ICON_STEP * ui)
            green, red = self._bar(area, g, size, ICON_STEP * ui)
            if green > red:
                mine.append((sorted(t[0] for t in g), (g[0][1] + x0, g[0][2] + y0)))
            elif red:
                enemies += 1
        # Emblems take a place too. A row starts at his emblem when that comes first
        self.badges, step = [], ICON_STEP * ui   # [(where the row starts, does he wear nothing else)]
        for a, b, c, d in spots:
            for x, y in self._emblems(area[b:d, a:c], size):
                x, y = x + a, y + b
                green, red = self._bar(area, [(0, x, y)], size, step)
                if green <= red or green < 25 or any(abs(x + x0 - q[0][0]) < 6 and abs(y + y0 - q[0][1]) < 6 for q in self.badges):
                    continue
                row = next((i for i, (_, (gx, gy)) in enumerate(mine) if abs(gy - y - y0) < size * .3 and -2.3 < (x + x0 - gx) / step < 2.3), None)
                if row is None:
                    self.badges.append(((x + x0, y + y0), True))
                else:
                    names, (gx, gy) = mine[row]
                    mine[row] = names, (min(gx, x + x0), gy)
                    self.badges.append((mine[row][1], False))
        mine.sort()
        self.places = [at for _, at in mine]     # where each group starts, in pixels
        return [names for names, _ in mine], enemies

    @staticmethod
    def _under_bars(area, size, step):
        """The parts of the board where items can be, as [(x0, y0, x1, y1)]: they
        hang under a health bar, so under something green or red. See _bar."""
        b, g, r = cv2.split(area)
        less = lambda c, f: cv2.convertScaleAbs(c, alpha=f)
        green = cv2.min(cv2.subtract(g, cv2.max(less(r, 1.55), less(b, 1.55))), cv2.subtract(g, 119))
        red = cv2.min(cv2.subtract(r, cv2.max(less(g, 2.15), less(b, 2.15))), cv2.subtract(r, 99))
        # In blocks of 8 pixels: enough to say where to look
        n, (h, w) = 8, area.shape[:2]
        some = cv2.morphologyEx(cv2.max(green, red), cv2.MORPH_OPEN, np.ones((1, 5), np.uint8))   # bars, not sparks
        some = cv2.dilate(some, np.ones((n, n), np.uint8), anchor=(0, 0))[::n, ::n]
        left, right = int(3 * step / n) + 2, int((5.4 * step + size) / n) + 3
        down = int((1.75 + .25) * size / n) + 3
        reach = cv2.dilate((some > 0).astype(np.uint8), np.ones((down, left + right + 1), np.uint8), anchor=(right, down - 1))
        # Square by square, each a little over the next, and from each only what is needed
        out, side, over = [], 24, int((size + 16) / n) + 1
        for y in range(0, reach.shape[0], side):
            for x in range(0, reach.shape[1], side):
                a, b, bw, bh = cv2.boundingRect(reach[y:y + side + over, x:x + side + over])
                t = (x + a) * n, (y + b) * n, min(w, (x + a + bw) * n), min(h, (y + b + bh) * n)
                if min(t[2] - t[0], t[3] - t[1]) > size + 6:
                    out.append(t)
        return out if sum((c - a) * (d - b) for a, b, c, d in out) < .8 * w * h else [(0, 0, w, h)]

    def _neighbours(self, area, group, size, step):
        """Next to a sure item a partly covered one needs less evidence, as
        long as no other item looks nearly as likely."""
        for side in (-1, 1, -1, 1):
            if len(group) >= 3:
                return
            _, x, y = group[0] if side < 0 else group[-1]
            x += side * step
            if x < 0:
                continue
            found = sorted(((self._refine(area, k, x, y, size), k) for k in self.keys
                            if not k.startswith("c")), reverse=True)
            (v, fx, fy), key = found[0]
            if v > .70 and v - found[1][0][0] > .12 and abs(fx - x) < 5 and abs(fy - y) < 5:
                group.insert(0 if side < 0 else 3, (key, fx, fy))

    @staticmethod
    def _bar(area, group, size, step):
        x, y = int(group[0][1]), int(group[0][2])
        part = area[max(0, int(y - size * .75)):max(0, int(y - size * .1)),
                    max(0, x - int(step)):x + int(step * 3)].astype(int)
        b, g, r = part[:, :, 0], part[:, :, 1], part[:, :, 2]
        return (int(((g > 120) & (g > r * 1.6) & (g > b * 1.6)).sum()),
                int(((r > 100) & (r > g * 2.2) & (r > b * 2.2)).sum()))

    def _scaled(self, key, size, gray=False):
        size = max(6, int(size))
        if gray:
            if (key, size, "gray") not in self.cache:
                self.cache[key, size, "gray"] = cv2.cvtColor(self._scaled(key, size), cv2.COLOR_BGR2GRAY)
            return self.cache[key, size, "gray"]
        if (key, size) not in self.cache:
            self.cache[key, size] = cv2.resize(inner(self.art[key], .04), (size, size),
                                               interpolation=cv2.INTER_AREA)
        return self.cache[key, size]

    def _framed(self, area, size):
        """Items in a gold frame. They show the whole picture, a little smaller,
        so it's the frame that is looked for, and the middle that is compared."""
        a, n = area.astype(np.int16), max(9, round(size * .9))
        blue, green, red = a[..., 0], a[..., 1], a[..., 2]
        gold = ((red > 95) & (green > 80) & (green - blue > 18) & (red > green - 12)).astype(np.float32)
        ring = np.zeros((n + 4, n + 4), np.float32)     # gold on the frame, none right around it
        ring[1:-1, 1:-1] = 1 / (4 * n + 4)
        ring[2:-2, 2:-2] = 0
        around = np.full((n + 4, n + 4), -1 / (4 * n + 12), np.float32)
        around[1:-1, 1:-1] = 0
        share, found = cv2.matchTemplate(gold, ring + around, cv2.TM_CCORR), []
        for _ in range(6):
            _, v, _, (x, y) = cv2.minMaxLoc(share)
            if v < FRAME:
                break
            share[max(0, y - 6):y + 7, max(0, x - 6):x + 7] = 0
            x, y = x + 1, y + 1
            part, best = area[max(0, y - 1):y + n + 4, max(0, x - 1):x + n + 4], []
            for key in self.keys:
                if key.startswith("c"):
                    continue
                if ("framed", key, n) not in self.cache:
                    whole = cv2.resize(self.art[key][:, :, :3], (n, n), interpolation=cv2.INTER_AREA)
                    self.cache["framed", key, n] = whole[3:n - 3, 3:n - 3]
                best.append((float(cv2.matchTemplate(part, self.cache["framed", key, n], cv2.TM_CCOEFF_NORMED).max()), key))
            best.sort(reverse=True)
            if best[0][0] > .75 and best[0][0] - best[1][0] > .15:
                found.append((best[0][0], best[0][1], x, y))
        return found

    @staticmethod
    def _emblems(area, size):
        """Emblems, whatever their trait: a pale grey square with a black sign, in a thin dark line."""
        n = round(size) + 1
        if min(area.shape[:2]) < n + 2 or n < 16:
            return []
        hi, lo = area.max(2).astype(np.int16), area.min(2).astype(np.int16)
        pale, dark, black = [(m).astype(np.float32) for m in ((hi > 95) & (hi - lo < 45), hi < 75, hi < 60)]
        ring, line, mid = np.zeros((3, n + 2, n + 2), np.float32)
        ring[3:-3, 3:-3] = 1
        ring[5:-5, 5:-5] = 0
        ring[[3, 3, -4, -4], [3, -4, 3, -4]] = 0
        line[1:-1, 1:-1] = 1
        line[2:-2, 2:-2] = 0
        line[1] = 0                              # there his bar is
        mid[6:-6, 6:-6] = 1
        P, D, B = (cv2.matchTemplate(a, k / k.sum(), cv2.TM_CCORR) for a, k in ((pale, ring), (dark, line), (black, mid)))
        score, out = np.where((P > .62) & (D > .5) & (B > .22) & (B < .62), P + D, 0), []
        for _ in range(3):
            _, v, _, (x, y) = cv2.minMaxLoc(score)
            if v < 1.15:
                break
            out.append((x + 1, y + 1))
            score[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
        return out

    def _refine(self, area, key, x, y, size, upper=1):
        best = (-1, 0, 0)
        for s in sorted({int(size), int(size) + 1, round(size) + 1, max(6, int(size) - 1)}, key=lambda s: abs(s - size)):
            if -1 < best[0] < .45:               # the size it should have is far off: no other gets to .6
                break
            a, b = max(0, int(x) - 4), max(0, int(y) - 4)
            part = area[b:b + s + 9, a:a + s + 9]
            if part.shape[0] < s or part.shape[1] < s:
                continue
            _, v, _, (px, py) = cv2.minMaxLoc(
                cv2.matchTemplate(part, self._scaled(key, s)[:round(s * upper)], cv2.TM_CCOEFF_NORMED))
            best = max(best, (float(v), a + px, b + py))
        return best


def components(slots):
    """{letter: count} from a bench reading."""
    return dict(Counter(s[1] for s in slots if s and s.startswith("c")))
