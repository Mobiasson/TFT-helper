"""Opponents' champions by their looks, seen in fights and on their boards. A small network,
trained on pictures from recorded matches and of the champion models (enemy_model.py)."""
import base64
import zlib

import cv2
import numpy as np

SURE = .7             # what the network has to say in three pictures before I believe it: an explosion can last for two
LOOKS = 2             # so many pictures have to show a star, one more for the third
NEAR = 2              # seconds: pictures closer together than this show the same thing, so they count once


def red_bars(a):
    """[(x, y, stars)] of the opponent's health bars, also of those who are hurt: middle of the bar, x from
    the middle of the window, in window heights. a: the window as an RGB array."""
    from watcher import rank_mark
    h, w = a.shape[:2]
    top, x0 = int(.04 * h), max(0, int(w / 2 - .66 * h))
    p = a[top:int(.62 * h), x0:int(w / 2 + .66 * h)].astype(np.int16)
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    mask = ((r > 100) & (r * 5 > g * 11) & (r * 5 > b * 11)).astype(np.uint8)
    if mask.sum() < 20:
        return []
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, max(3, int(.006 * h)) | 1), np.uint8))
    dark = (r < 70) & (g < 75) & (b < 95) & (b + 12 > r)          # the empty part of a bar
    _, _, boxes, middle = cv2.connectedComponentsWithStats(mask, connectivity=4)
    out = []
    for (x, y, bw, bh, area), (_, cy) in list(zip(boxes, middle))[1:]:
        if not (.003 < bw / h < .064 and .0018 < bh / h < .0085 and area > .6 * bw * bh):
            continue
        left = float(x + x0 - w / 2) / h
        if left > .57:                           # the orange bars of the damage list
            continue
        up = p[max(0, int(y - .0055 * h)):max(1, int(y - .002 * h)), x + 1:x + max(4, bw)].reshape(-1, 3)
        if bh / h < .0045 and up.size and ((up.max(1) > 110) & (up.max(1) * 5 > up[:, 2] * 9) & (
                np.maximum(up[:, 0], up[:, 1]) * 5 > np.minimum(up[:, 0], up[:, 1]) * 8)).mean() > .7:
            continue                             # Gnar's rage, right under his health
        if bw / h <= .050:                       # hurt: the rest of the bar has to be there, empty
            row, end = int(cy + .5), int(x + .0555 * h)
            if bh / h < .0025 or end >= p.shape[1] or x < 8:
                continue
            rest = dark[row - 1:row + 2, int(x + bw + 2):end]
            under = p[int(y + bh + .0015 * h):int(y + bh + .0045 * h), x + 1:end]      # the mana, blue or empty
            if rest.size and rest.mean() < .85 or not under.size \
                    or ((under[..., 2] > under[..., 0] + 4) & (under[..., 0] < 110)).mean() < .85:
                continue
        out.append((left + .0285, float(cy + top + .5) / h, rank_mark(p, x, cy, h)))
    return out


def crop(a, x, y):
    """The champion under a bar. The bar itself is painted over: it says nothing about who it is."""
    h, w = a.shape[:2]
    left, right, top, low = (int(round(v)) for v in (w / 2 + (x - .0707) * h, w / 2 + (x + .0707) * h,
                                                     (y - .015) * h, (y + .15) * h))
    part = a[max(0, top):low, max(0, left):right]
    part = cv2.copyMakeBorder(part, 0, 0, max(0, -left), max(0, right - w), cv2.BORDER_CONSTANT)
    part = cv2.resize(part, (96, 112), interpolation=cv2.INTER_AREA)
    part[4:18, 16:73] = 90
    return part


def believed(looks):
    """Is this enough to name him? looks: [(time, how sure)]."""
    apart = []
    for t, p in sorted(looks):
        if apart and t - apart[-1][0] < NEAR:
            apart[-1] = apart[-1][0], max(p, apart[-1][1])
        else:
            apart.append((t, p))
    return sum(p >= SURE for _, p in apart) >= 3


class Eyes:
    def __init__(self):
        self.net = None

    def load(self):
        import onnxruntime
        from enemy_model import MODEL, NAMES
        quiet = onnxruntime.SessionOptions()
        quiet.intra_op_num_threads = 1           # the game needs the processor
        self.names = NAMES
        self.net = onnxruntime.InferenceSession(zlib.decompress(base64.b85decode(MODEL)), quiet,
                                                providers=["CPUExecutionProvider"])

    def look(self, a):
        """[(champion, stars, how sure)] of those among the red bars who look like somebody."""
        bars = red_bars(a)[:14]
        if not bars:
            return []
        if self.net is None:
            self.load()
        pictures = np.stack([crop(a, x, y) for x, y, _ in bars]).transpose(0, 3, 1, 2).astype(np.float32) / 127.5 - 1
        both = np.concatenate([pictures, np.roll(pictures, 2, 3)])
        out = self.net.run(None, {"x": both})[0]
        out = np.exp(out - out.max(1, keepdims=True))
        out = (out / out.sum(1, keepdims=True)).reshape(2, len(bars), -1).mean(0)
        return [(self.names[int(p.argmax())], s, float(p.max())) for p, (_, _, s) in zip(out, bars)
                if p.argmax() < len(self.names) and p.max() >= SURE]        # the last one: nobody
