"""The game's own sign of a free place: what it proves, and items that are covered for a moment."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, cv2
import watcher as W
bad = []
def ok(what, x, *more):
    if not x: bad.append(what); print("FAILED", what, *more)
# drawn: a blue helmet, a grey one, none; in two window sizes
for h, w in ((900, 1600), (1440, 3440)):
    for color, want in (((60, 110, 240), True), ((50, 60, 65), False), (None, False)):
        a = np.full((h, w, 3), (75, 95, 105), np.uint8)
        if color:
            y0, y1, x0, x1 = int(.205 * h), int(.295 * h), int(w / 2 - .1975 * h), int(w / 2 - .0725 * h)
            m = cv2.resize(W._HELMET.astype(np.uint8), (x1 - x0, y1 - y0)) > 0
            a[y0:y1, x0:x1][m] = color
        ok(f"helmet {color} {w}", W.free_sign(a) == want)
import tft_helper as T
T.fetch_riot = lambda: {"img": {}, "augments": {}}
g = W.Game(T.load_static()); t = 1000.0
g.see_sign(False, t); ok("never seen: says nothing", g.has_place(t + 1) is None)
g.see_sign(True, t + 2); ok("not at once", g.has_place(t + 2.2) is None)
g.see_sign(True, t + 3.5); ok("then for sure", g.has_place(t + 3.6) is True)
g.see_sign(False, t + 4); ok("gone: full", g.has_place(t + 4.1) is False); ok("full: no free place", g.covered(t + 4.1))
ok("long ago: says nothing", g.has_place(t + 30) is None)
# a covered icon
real, now = time.time, [2000.0]
time.time = lambda: now[0]
g.units["Yone"] = {"count": 3, "items": ["BL", "WL", "WR"], "carry": None, "role": None, "manual": False}
ok("two of three seen: still three", g._whole([["BL", "WL"]], ["Yone"]) == [["BL", "WL", "WR"]])
now[0] += W.FEWER + 1
ok("for long: two", g._whole([["BL", "WL"]], ["Yone"]) == [["BL", "WL"]])
ok("another item: as seen", g._whole([["BL", "RR"]], ["Yone"]) == [["BL", "RR"]])
time.time = real
print("FREE PLACE", "FAILED " + str(bad) if bad else "OK"); sys.exit(bool(bad))
