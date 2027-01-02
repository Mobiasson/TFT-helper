"""Recognises champions by how they look. Between fights everybody stands still
in the same pose, seen by the same camera, right under the own health bar."""
import base64
import io
import json
import os
import zlib

import cv2
import numpy as np

HEIGHT = 400                                     # pictures are compared at this height
TOP, DEEP, WIDE = .012, .118, .055               # what is cut out, from the middle of the bar
WEIGHT = np.array([.6, 1.2, 1.2], np.float32)    # light changes more than colour
STONE = np.array([105, 120, 118], np.float32) * WEIGHT
CAP = 40.0                                       # a covered or glowing spot counts at most this much
SURE, APART = .86, .08                          # how alike the best has to be, and how far ahead of the next
NEVER = 1.12                                    # so different can't be him, even on a glowing hex


def shrink(a):
    """The window as Lab colours, 400 pixels high. a: RGB array."""
    h, w = a.shape[:2]
    small = cv2.resize(a, (round(w * HEIGHT / h), HEIGHT), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_RGB2LAB).astype(np.float32) * WEIGHT


def cut(small, x, y):
    """The part under a bar whose middle is at x, y: x from the middle of the
    window, both in window heights. None at the edge of the picture."""
    h, w = small.shape[:2]
    x0, y0 = int(round(w / 2 + (x - WIDE) * HEIGHT)), int(round((y + TOP) * HEIGHT))
    x1, y1 = x0 + int(round(2 * WIDE * HEIGHT)), y0 + int(round((DEEP - TOP) * HEIGHT))
    return small[y0:y1, x0:x1] if x0 >= 0 and y0 >= 0 and x1 <= w and y1 <= h else None


def bodies_in(part, empty):
    """Where somebody stands: what differs from the same place without him."""
    mask = cv2.morphologyEx((np.abs(part - empty).sum(2) > 20).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, label, box, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    for i in range(1, n):
        if box[i, 4] < 12:
            mask[label == i] = 0
    return mask


class Face:
    """One picture of a champion: the colours of its own pixels only."""

    def __init__(self, name, part, mask, usual=.9, size0=1.0, floor=1.0):
        self.floor = floor                       # above 1: looks a bit like the empty floor, so on the board it counts as less alike
        self.name, self.part, self.mask, self.usual, self.size0 = name, part.astype(np.float32), mask, usual, size0
        self.sizes = {}

    def at(self, size, most):
        key = round(size, 2), most
        if key not in self.sizes:
            (h, w), size = self.mask.shape, size / self.size0
            m = self.mask.astype(np.float32)
            both = cv2.resize(np.dstack([self.part * m[..., None], m]), (max(8, round(w * size)), max(8, round(h * size))),
                              interpolation=cv2.INTER_AREA)
            ys, xs = np.nonzero(both[..., 3] > .5)
            if len(ys) > most:
                pick = np.linspace(0, len(ys) - 1, most).astype(int)
                ys, xs = ys[pick], xs[pick]
            v = both[ys, xs, :3] / both[ys, xs, 3:]
            base = np.minimum(np.abs(v - STONE).sum(1), CAP).mean() if len(ys) else 1
            self.sizes[key] = ys, xs - both.shape[1] / 2, v, max(base, 1)
        return self.sizes[key]

    def differ(self, small, x, y, size, dys, dxs, most):
        """0 is the same picture, 1 no better than bare stone. Best of all shifts."""
        ys, xs, v, base = self.at(size, most)
        if len(ys) < 25:
            return 9.0, 0, 0
        h, w = small.shape[:2]
        oy, ox = np.meshgrid(dys, dxs, indexing="ij")
        oy, ox = oy.ravel()[:, None], ox.ravel()[:, None]
        yy = ys[None] + int(round((y + TOP * size) * HEIGHT)) + oy
        xx = np.round(xs + w / 2 + x * HEIGHT).astype(int)[None] + ox
        yy, xx = np.clip(yy, 0, h - 1), np.clip(xx, 0, w - 1)
        d = np.minimum(np.abs(small[yy, xx] - v).sum(2), CAP).mean(1) / base
        i = int(d.argmin())
        return float(d[i]), int(oy[i, 0]), int(ox[i, 0])


def differ_all(faces, small, x, y, size, dys, dxs, most):
    """What Face.differ says of each of these faces, worked out in one go. dys, dxs:
    the shifts to try, one row a face, or one row for all."""
    looks = [f.at(size, most) for f in faces]
    n, (h, w) = max(len(l[0]) for l in looks), small.shape[:2]
    ys, xs = np.zeros((len(faces), n), np.intp), np.zeros((len(faces), n), np.float32)
    v, part = np.zeros((len(faces), n, 3), np.float32), np.zeros((len(faces), n), np.float32)
    for i, (b, c, colours, base) in enumerate(looks):
        k = len(b)
        if k:
            ys[i, :k], xs[i, :k], v[i, :k], part[i, :k] = b, c, colours, 1 / (k * base)
    dys, dxs = np.atleast_2d(dys), np.atleast_2d(dxs)
    oy = np.repeat(dys, dxs.shape[1], 1)         # (faces or 1, shifts)
    ox = np.tile(dxs, (1, dys.shape[1]))
    yy = np.clip(ys[:, None] + int(round((y + TOP * size) * HEIGHT)) + oy[..., None], 0, h - 1)
    xx = np.clip(np.round(xs + w / 2 + x * HEIGHT).astype(np.intp)[:, None] + ox[..., None], 0, w - 1)
    at, flat, d = yy * w + xx, small.reshape(-1, 3), np.empty(yy.shape[:2], np.float32)
    for i in range(0, len(faces), 4):            # a few at a time stay in the processor's cache
        c = flat.take(at[i:i + 4], axis=0)
        c -= v[i:i + 4, None]
        np.abs(c, out=c)
        c = c[..., 0] + c[..., 1] + c[..., 2]
        d[i:i + 4] = np.einsum("fsn,fn->fs", np.minimum(c, CAP, out=c), part[i:i + 4])
    best = d.argmin(1)
    out = []
    for i, (l, k) in enumerate(zip(looks, best)):
        row = min(i, len(oy) - 1)
        out.append((float(d[i, k]), int(oy[row, k]), int(ox[row, k])) if len(l[0]) >= 25 else (9.0, 0, 0))
    return out


def pack(faces):
    """Faces as text, small enough to ship in a source file."""
    out = io.BytesIO()
    np.savez(out, info=np.array(json.dumps([[f.name, f.size0, round(f.usual, 3), *f.mask.shape, *([round(f.floor, 3)] if f.floor != 1 else [])] for f in faces])),
             masks=np.concatenate([np.packbits(f.mask.astype(bool).ravel()) for f in faces]),
             colours=np.concatenate([np.clip(np.round(f.part / WEIGHT), 0, 255).astype(np.uint8)[f.mask > 0] for f in faces]))
    return base64.b85encode(zlib.compress(out.getvalue(), 9)).decode()


def unpack(text):
    with np.load(io.BytesIO(zlib.decompress(base64.b85decode(text)))) as z:
        info, masks, colours = json.loads(str(z["info"])), z["masks"], z["colours"]
    out, m, c = [], 0, 0
    for name, size0, usual, h, w, *floor in info:
        n = (h * w + 7) // 8
        mask = np.unpackbits(masks[m:m + n])[:h * w].reshape(h, w)
        k, part = int(mask.sum()), np.zeros((h, w, 3), np.float32)
        part[mask > 0] = colours[c:c + k] * WEIGHT
        out.append(Face(name, part, mask, usual, size0, *floor))
        m, c = m + n, c + k
    return out


STILL = 1.5          # seconds a champion who doesn't move keeps his name without another look


class Faces:
    """Names the champions at the health bars. Knows the faces that came with
    the program and learns the others when their champion is bought."""

    def __init__(self, folder=None):
        try:
            from looks import LOOKS
            self.faces = unpack(LOOKS)
        except ImportError:
            self.faces = []
        try:                                     # drawn from the 3D models: good enough to tell him among those I own
            from looks import DRAFTS
            self.drafts = unpack(DRAFTS)
        except ImportError:
            self.drafts = []
        self.path = os.path.join(folder, "faces.json") if folder else None
        self.own = {}                            # name -> [face, matches in which it was seen that way]
        self.taught = set()                      # learned in this match
        self.tracks, self.empty, self.small, self.last = [], {}, None, None
        if self.path and os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    kept = json.load(f)
                self.own = {x.name: [x, n] for x, n in zip(unpack(kept["faces"]), kept["times"])}
            except (OSError, ValueError, KeyError, zlib.error):
                pass

    def new_game(self):
        self.taught, self.tracks, self.last = set(), [], None

    def knows(self, name):
        return any(f.name == name for f in self.faces) or name in self.own and (name in self.taught or self.own[name][1] > 1)

    def ready(self):
        return self.faces + [f for n, (f, times) in self.own.items() if n in self.taught or times > 1]

    def drafted(self, mine):
        """Champions of mine that I only know from their 3D model."""
        return {f.name for f in self.drafts if f.name in mine and not self.knows(f.name)}

    def rank(self, small, x, y, seat, drafted=()):
        """[(how different, name)], most alike first. 1 is what somebody else gets."""
        size, first = 1.0 if seat is not None else .68 + .48 * min(y, .6), []
        as_him = lambda d, f: d / f.usual * (f.floor if seat is None else 1)
        faces = self.ready() + [f for f in self.drafts if f.name in drafted]
        if not faces:
            return []
        for f, (d, oy, ox) in zip(faces, differ_all(faces, small, x, y, size, range(-2, 14, 3), range(-3, 4, 2), 80)):
            first.append((as_him(d, f), oy, ox, f))
        first.sort(key=lambda t: t[0])
        best = {f.name: d for d, _, _, f in first[16:][::-1]}
        first, around = first[:16], np.arange(-2, 3)
        dys, dxs = (np.array([t[i] for t in first])[:, None] + around for i in (1, 2))
        near = [differ_all([t[3] for t in first], small, x, y, s, dys, dxs, 250) for s in (size * .94, size, size * 1.07)]
        for (_, _, _, f), *found in zip(first, *near):
            d = as_him(min(t[0] for t in found), f)
            best[f.name] = min(d, best.get(f.name, 9))
        return sorted((d, n) for n, d in best.items())

    def look(self, a, where, mine=(), now=0.0):
        """where: [(x, y, stars, seat or None)] as health_bars gives it. Returns
        one entry a bar: name (None if not sure), x, y, stars, seat, isnt."""
        key = [(round(x, 3), round(y, 3), s, k) for x, y, s, k in where], sorted(mine), len(self.taught)
        same = self.last and self.last[0] == key
        if same and (now - self.last[1] < 2 or all(t["name"] and t["n"] > 2 for t in self.tracks)):
            for t in self.tracks:
                t["at"] = now
            return self.tracks
        small = self.small = shrink(a)
        seats, out, drafted = {k for *_, k in where if k is not None}, [], self.drafted(mine)
        if seats:                                # how the bench looks where nobody sits
            for k in set(range(9)) - seats:
                self.empty[k] = self.strip(small, k)
        for x, y, s, seat in where:
            t = next((t for t in self.tracks if t["stars"] == s and t["seat"] == seat and abs(t["x"] - x) < .006
                      and abs(t["y"] - y) < .003 and now - t["at"] < 6), None)
            # Known for sure a moment ago, and still on the same spot: that is him
            if t and t["name"] and t["n"] > 2 and seat == t["seat"] and now - t.get("ranked", 0) < STILL and len(where) == len(self.tracks):
                t.update(x=x, y=y, at=now)
                out.append(t)
                continue
            t = t or {"name": None, "stars": s, "seat": seat, "read": None, "n": 0, "isnt": None}
            order = self.rank(small, x, y, seat, drafted)
            name = self.pick(order, mine)
            if name and name == t["read"]:
                t["n"] += 1
            elif name:
                t["read"], t["n"] = name, 1
            if name and (t["n"] >= 2 or order[0][0] < .6 and order[0][1] == name):
                t["name"] = name
            t["draft"] = t["name"] in drafted
            other = {n for d, n in order if d > (NEVER if seat is None else 1.0)} - drafted   # a model can't rule him out
            t["far"] = next((d for d, n in order if n == t["name"]), 9.0)
            t.update(x=x, y=y, stars=s, at=now, ranked=now, isnt=other if t["isnt"] is None else other & t["isnt"])
            out.append(t)
        # Two of one name, and one of them only just like him: that is somebody else
        for t in out:
            if t["name"] and t["far"] > SURE and any(o is not t and o["name"] == t["name"] and o["far"] < SURE - .1 for o in out):
                t.update(name=None, read=None, n=0)
        self.tracks, self.last = out, (key, now)
        return out

    @staticmethod
    def pick(order, mine):
        if len(order) < 2:
            return None
        if order[0][0] < SURE and order[1][0] - order[0][0] > APART:
            return order[0][1]
        # Not clear: between those I should have, when nobody else fits better
        own = [x for x in order if x[1] in mine]
        if own and own[0][0] < SURE + .08 and own[0][0] - order[0][0] < .03 and (len(own) < 2 or own[1][0] - own[0][0] > .7 * APART):
            return own[0][1]
        return None

    @staticmethod
    def strip(small, seat):
        """The whole height of one place on the bench."""
        x0 = int(round(small.shape[1] / 2 + (-.5025 + .1115 * seat - WIDE) * HEIGHT)) - 3
        return small[int(.6 * HEIGHT):int(.84 * HEIGHT), max(0, x0):x0 + int(round(2 * WIDE * HEIGHT)) + 6].copy(), max(0, x0)

    def learn(self, name, x, y, seat):
        """This bar on the bench is his: remember how he looks."""
        if self.small is None or seat not in self.empty:
            return False
        part, (back, x0) = cut(self.small, x, y), self.empty[seat]
        if part is None:
            return False
        h, w = part.shape[:2]
        px = int(round(self.small.shape[1] / 2 + (x - WIDE) * HEIGHT)) - x0
        py = int(round((y + TOP) * HEIGHT)) - int(.6 * HEIGHT)
        if px < 0 or py < 0 or back[py:py + h, px:px + w].shape != part.shape:
            return False
        mask = bodies_in(part, back[py:py + h, px:px + w])
        if not 90 < mask.sum() < 1100:
            return False
        # Mostly bare stone: the empty place I compared with was lit up by a dragged champion
        stone = np.abs(part[mask > 0] - np.median(part[mask == 0], 0)).sum(1) < 30
        if stone.mean() > .65:
            return False
        face, old = Face(name, part.copy(), mask), self.own.get(name)
        # Seen the same way in another match: then it is his for good
        again = old and name not in self.taught and old[0].differ(self.small, x, y, 1.0, range(-2, 5), range(-3, 4), 250)[0] < .55
        self.own[name] = [old[0] if again else face, old[1] + 1 if again else 1]
        self.taught.add(name)
        self.last = None
        if self.path:
            try:
                with open(self.path + ".new", "w", encoding="utf-8") as f:
                    json.dump({"times": [n for _, n in self.own.values()], "faces": pack([f for f, _ in self.own.values()])}, f)
                os.replace(self.path + ".new", self.path)
            except OSError:
                pass
        return True
