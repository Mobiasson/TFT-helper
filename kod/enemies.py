"""Opponents' champions by their looks, seen in fights and on their boards. A small network,
trained on pictures of the champion models from the opponent's side (enemy_model.py)."""
import base64

import cv2
import numpy as np

SURE = .8             # what the network has to say before I believe it
LOOKS = 2             # and in so many pictures of the same round
# The network names these only by mistake so far: Seraphine as Baron Nashor, Tristana as Pyke
DOUBTED = {"Baron Nashor", "Pyke", "Rakan", "Smeech", "Sona"}


def red_bars(a):
    """[(x, y, stars)] of the opponent's health bars that are full: middle of the bar, x from
    the middle of the window, in window heights. a: the window as an RGB array."""
    from watcher import rank_mark
    h, w = a.shape[:2]
    top, x0 = int(.04 * h), max(0, int(w / 2 - .66 * h))
    p = a[top:int(.62 * h), x0:int(w / 2 + .66 * h)].astype(np.int16)
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    mask = ((r > 130) & (r * 5 > g * 11) & (r * 5 > b * 11)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, max(3, int(.006 * h)) | 1), np.uint8))
    _, _, boxes, middle = cv2.connectedComponentsWithStats(mask, connectivity=4)
    out = []
    for (x, y, bw, bh, area), (_, cy) in list(zip(boxes, middle))[1:]:
        if .050 < bw / h < .064 and .0018 < bh / h < .0085 and area > .6 * bw * bh:
            left = float(x + x0 - w / 2) / h
            out.append((left + .0285, float(cy + top + .5) / h, rank_mark(p, x, cy, h)))
    return out


def crop(a, x, y):
    h, w = a.shape[:2]
    cx, top = w / 2 + x * h, y * h - .015 * h
    part = a[max(0, int(top)):int(top + .165 * h), max(0, int(cx - .065 * h)):int(cx + .065 * h)]
    return cv2.resize(part, (72, 84), interpolation=cv2.INTER_AREA)


class Eyes:
    def __init__(self):
        self.net = None

    def load(self):
        import onnxruntime
        from enemy_model import MODEL, NAMES
        quiet = onnxruntime.SessionOptions()
        quiet.intra_op_num_threads = 1           # the game needs the processor
        self.names = NAMES
        self.net = onnxruntime.InferenceSession(base64.b85decode(MODEL), quiet, providers=["CPUExecutionProvider"])

    def look(self, a):
        """[(champion, stars)] of those I'm sure of among the red bars."""
        bars = red_bars(a)[:12]
        if not bars:
            return []
        if self.net is None:
            self.load()
        shifts = ((0, 0), (.005, 0), (-.005, 0), (0, .006))
        pictures = np.stack([crop(a, x + dx, y + dy).transpose(2, 0, 1) for x, y, _ in bars for dx, dy in shifts])
        out = self.net.run(None, {"x": pictures.astype(np.float32) / 127.5 - 1})[0]
        out = np.exp(out - out.max(1, keepdims=True))
        out = (out / out.sum(1, keepdims=True)).reshape(len(bars), len(shifts), -1).mean(1)
        return [(self.names[int(p.argmax())], s) for p, (_, _, s) in zip(out, bars) if p.max() >= SURE and p.argmax() < len(self.names) and self.names[int(p.argmax())] not in DOUBTED]   # the last one: nobody
