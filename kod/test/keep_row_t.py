"""A row of items stays with who wore it when the fight began, and a second copy counts
though others aren't recognised at the moment. Both from the match of 1 January 23:33."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tft_helper as T
import watcher as W

clock = [1e9]
time.time = lambda: clock[0]
st = T.load_static()
unit = lambda n, *items: {"count": n, "items": list(items), "carry": None, "role": None, "manual": False, "seen_items": bool(items)}
g = W.Game(st)
g.units = {"Yone": unit(1, "WR"), "Gnar": unit(1), "Olaf": unit(3, "GG", "TG", "VN")}
g.misses = dict.fromkeys(g.units, 0)
values = {x: {"ad": 2, "ap": 1, "tank": 2, "AD": 2, "AP": 1, "Tank": 2} for x in ("WR", "GG", "TG", "VN")}
values = {x: dict.fromkeys({c["role"] for c in st["champions"].values()}, 2) for x in values}
for i in range(40):                                      # a fight, with moments without an enemy bar
    clock[0] += 1
    at = [(.6 + i * .003, .3), (.5 + i * .004, .4)]
    g.see_equipped([["GG", "TG", "VN"], ["WR"]], values, {"Gnar": ["WR"]}, enemies=int(i % 5 < 3), marks=[2, 1], places=at)
    assert g.units["Yone"]["items"] == ["WR"] and not g.units["Gnar"]["items"], (i, g.units)

bar = lambda k, far, s=1: {"name": k, "stars": s, "far": far, "isnt": set()}
g = W.Game(st)
g.units = {"Kayle": unit(1), "Viego": unit(1)}
names = lambda *bars: [b["name"] for b in g._odd(list(bars), clock[0])]
assert names(bar("Kayle", .71), bar("Kayle", .53), bar(None, 9)) == ["Kayle", "Kayle", None]     # Viego is the unnamed one
g.odd = {}
assert names(bar("Kayle", .71), bar("Kayle", .53)) == [None, None]                                # Viego may be one of them
g.odd = {}
assert names(bar("Kayle", .9), bar("Kayle", .53), bar(None, 9)) == [None, None, None]
print("KEEP ROW OK")
