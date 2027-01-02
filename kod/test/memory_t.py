"""The text reader's memory: known text isn't read again, one other digit is. And the picture all share."""
import os
import sys
import time
import types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2
import numpy as np
import capture
import textmem


def text(t, back=30, noise=0):
    a = np.full((30, 20 + 15 * len(t), 3), back, np.uint8)
    cv2.putText(a, t, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, .75, (230, 225, 215), 2, cv2.LINE_AA)
    if noise:
        a = np.clip(a + np.random.default_rng(1).integers(-noise, noise + 1, a.shape), 0, 255).astype(np.uint8)
    a.flags.writeable = False
    TEXT.append((a, t))
    return a


TEXT, read, sure = [], [], .97
def rec(args):
    one = isinstance(args.img, np.ndarray)
    got = [next(t for a, t in TEXT if a is i) for i in ([args.img] if one else args.img)]
    read.extend(got)
    return types.SimpleNamespace(imgs=args.img, txts=tuple(got), scores=(sure,) * len(got), word_results=(None,) * len(got))


clock = [1e6]
time.time = lambda: clock[0]
m = textmem.Memory(rec)
ask = lambda *imgs: m(types.SimpleNamespace(img=list(imgs))).txts
assert ask(text("50"), text("Karthus")) == ("50", "Karthus") and read == ["50", "Karthus"]
read.clear()
assert ask(text("Karthus", 40, 3), text("50", 36, 3)) == ("Karthus", "50") and not read, read     # other light, same words
# one digit more or less is another number, each of them
numbers = [f"{n}" for n in range(10, 100)]
assert ask(*map(text, numbers)) == tuple(numbers)
for n in range(10, 100):
    assert ask(text(f"{n}", 35, 2)) == (f"{n}",), n
read.clear()
assert ask(text("71"), text("New here")) == ("71", "New here") and "New here" in read
# looked at again after a while, and soon when it wasn't sure
read.clear(); clock[0] += textmem.LONG + 1
assert ask(text("Karthus")) == ("Karthus",) and read == ["Karthus"]
sure, clock[0] = .6, clock[0] + 200
ask(text("Olaf")); read.clear(); clock[0] += 1
assert ask(text("Olaf")) == ("Olaf",) and not read
clock[0] += textmem.SHORT
assert ask(text("Olaf")) == ("Olaf",) and read == ["Olaf"]

# the smaller picture gives boxes in the size of the big one, and only once
sizes = []
def det(img):
    sizes.append(img.shape[:2])
    return types.SimpleNamespace(boxes=np.array([[[6, 6], [12, 6], [12, 12], [6, 12]]], float))
f = textmem.Finder(det)
f.small = .6
assert abs(f(np.zeros((100, 200, 3), np.uint8)).boxes[0][0][0] - 10) < .01 and f(np.zeros((100, 200, 3), np.uint8)).boxes[0][0][0] == 6
assert sizes == [(60, 120), (100, 200)], sizes

# the shared picture: right colours, no copy, black over the edge
a = np.zeros((40, 60, 4), np.uint8); a[:, :, 0], a[:, :, 2] = 10, 200        # blue, green, red
p = capture.picture(a)
assert p.size == (60, 40) and np.asarray(p)[0, 0].tolist() == [200, 0, 10] and np.shares_memory(np.asarray(p), p.a)
assert p.crop((10, 5, 30, 25)).size == (20, 20) and p.crop((50, 30, 70, 50)).getpixel((15, 15)) == (0, 0, 0)
print("MEMORY OK")
