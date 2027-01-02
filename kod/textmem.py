"""The text reader's memory. The same names and numbers are on the screen all match long, and reading
them is by far the most work the helper has. So a piece of text that was read before is recognised by
its looks, and only what is new is really read."""
import threading
import time
from collections import OrderedDict

import cv2
import numpy as np

HIGH = 32            # all pieces are compared at this height
SAME = .20           # how much any small spot may differ, of the contrast of the text: a digit differs by far more
SURE = .88           # readings less certain than this are not kept long
LONG, SHORT = 90, 3  # seconds a reading is good for, before it is checked again
MOST = 60            # pieces kept per width
FLAT = 24            # less contrast than this: no text, only a background


def shape(img):
    """A piece of the screen without its brightness: what the letters look like."""
    h, w = img.shape[:2]
    g = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    wide = max(4, int(round(w * HIGH / h / 4)) * 4)          # boxes differ by a pixel from look to look
    g = cv2.resize(g, (wide, HIGH), interpolation=cv2.INTER_AREA if h > HIGH else cv2.INTER_LINEAR).astype(np.float32)
    low, high = np.percentile(g[::2, ::2], (10, 99))
    return (g - low) / max(high - low, FLAT)


class Memory:
    """Stands in for the recogniser of the text reader: same call, same answer."""

    def __init__(self, rec):
        self.rec, self.lock = rec, threading.Lock()
        self.kept = {}                           # width -> {number: [shape, (text, score, words), good until]}
        self.n = self.asked = self.read = 0

    def __getattr__(self, name):
        return getattr(self.rec, name)

    def find(self, s, now):
        with self.lock:
            have = list(self.kept.get(s.shape[1], {}).items())
        have = [(k, e) for k, e in have if e[2] > now]
        if not have:
            return None
        d = np.abs(np.stack([e[0] for _, e in have]) - s)
        # a mean first: most are out by a mile
        near = np.flatnonzero(d.mean((1, 2)) < SAME / 2)
        for i in near[np.argsort(d[near].mean((1, 2)))][:3]:
            if cv2.blur(d[i], (5, 5)).max() < SAME:
                k, e = have[i]
                with self.lock:
                    row = self.kept.get(s.shape[1], {})
                    if k in row:
                        row.move_to_end(k)
                return e[1]
        return None

    def keep(self, s, got, now):
        with self.lock:
            row = self.kept.setdefault(s.shape[1], OrderedDict())
            self.n += 1
            row[self.n] = [s, got, now + (LONG if got[1] >= SURE else SHORT)]
            while len(row) > MOST:
                row.popitem(last=False)

    def __call__(self, args):
        one = isinstance(args.img, np.ndarray)
        imgs, now = [args.img] if one else list(args.img), time.time()
        shapes = [shape(i) for i in imgs]
        got = [self.find(s, now) for s in shapes]
        new = [i for i, g in enumerate(got) if g is None]
        self.asked, self.read = self.asked + len(imgs), self.read + len(new)
        out = None
        if new or not imgs:
            args.img = imgs[new[0]] if one else [imgs[i] for i in new]
            out = self.rec(args)
            if len(out.txts or ()) != len(new):              # nothing to rely on
                args.img = imgs[0] if one else imgs
                return self.rec(args)
            for i, text, score, words in zip(new, out.txts, out.scores, out.word_results or [None] * len(new)):
                got[i] = text, score, words
                self.keep(shapes[i], got[i], now)
            args.img = imgs[0] if one else imgs
            self.last = out
        from copy import copy
        out = copy(out if out is not None else self.last)
        out.imgs, out.txts, out.scores, out.word_results = imgs, *(tuple(g[j] for g in got) for j in range(3))
        return out


class Finder:
    """Stands in for the part of the text reader that finds where text is: can look at a smaller picture."""

    def __init__(self, det):
        self.det, self.small = det, 1

    def __getattr__(self, name):
        return getattr(self.det, name)

    def __call__(self, img):
        k, self.small = self.small, 1
        if k == 1:
            return self.det(img)
        out = self.det(cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
        if out.boxes is not None:
            out.boxes = np.asarray(out.boxes) / k
        return out


def no_spinning():
    """The text reader's threads wait for work by turning in circles, which costs as much as working.
    Let them sleep instead."""
    try:
        from rapidocr.inference_engine.onnxruntime.main import OrtInferSession as Session
        make = Session._init_sess_opts
        if getattr(make, "calm", False):
            return

        def calm(cfg):
            o = make(cfg)
            o.add_session_config_entry("session.intra_op.allow_spinning", "0")
            o.add_session_config_entry("session.inter_op.allow_spinning", "0")
            return o
        calm.calm = True
        Session._init_sess_opts = staticmethod(calm)
    except Exception as e:                       # another version of the reader: it works as before
        print(f"Text reader: {e}")


SHARED = None


def remember(ocr):
    """Give this text reader the memory. All readers share one, and one recogniser."""
    global SHARED
    try:
        if SHARED is None:
            load = getattr(ocr, "_load_rec_model", None)
            rec = load() if load else ocr.text_rec
            SHARED = Memory(rec) if rec else None
        if SHARED:
            ocr.text_rec = SHARED
        load = getattr(ocr, "_load_det_model", None)
        det = load() if load else ocr.text_det
        if det:
            ocr.text_det = Finder(det)
    except Exception as e:
        print(f"Text reader: {e}")
