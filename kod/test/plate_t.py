"""My own name plate in front of a champion: his bar, his stars and his items are still his."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import tft_helper as T
import watcher as W

GREEN, GREY, NAVY = (20, 200, 20), (115, 110, 100), (8, 8, 30)
def picture(plate, hurt=False):
    a = np.full((900, 1600, 3), (70, 75, 95), np.uint8)
    x, y = 800 - 380, 420                                # the bar: 52 wide, 5 high, in a black frame
    a[y - 2:y + 7, x - 2:x + 54] = 5
    a[y:y + 5, x:x + (30 if hurt else 52)] = GREEN
    if plate:
        a[y - 8:y + 8, x - 90:x + plate] = GREY
        a[y - 7:y + 7, x - 89:x + plate - 1] = NAVY
    return a
full, half = (W.health_bars(picture(p))[3] for p in (0, 25))
assert len(full) == len(half) == 1, (full, half)
assert abs(full[0][0] - half[0][0]) < .002 and isinstance(half[0][2], W.Hid) and not isinstance(full[0][2], W.Hid)
assert not W.health_bars(picture(0, True))[3] and not W.health_bars(picture(20, True))[3]       # hurt: no full bar

clock = [1e9]
time.time = lambda: clock[0]
st = T.load_static()
unit = lambda n: {"count": n, "items": [], "carry": None, "role": None, "manual": False}
def game(units, team):
    g = W.Game(st)
    g.owner, g.unsure, g.level, g.stage = "me", False, 4, (3, 2)
    g.units, g.team, g.before = {k: unit(n) for k, n in units.items()}, set(team), set(team)
    return g
def faces(g, seen, seconds=6):
    for _ in range(seconds * 2):
        clock[0] += .5
        g.seats = {b[2]: .65 for b in seen if b[2] is not None}
        g.see_faces([{"name": n, "stars": s, "seat": k, "x": i * .1, "y": .4, "far": .5, "isnt": set()} for i, (n, s, k) in enumerate(seen)], clock[0])
# The stars behind the plate count as one: no copies lost. A bar that shows one star is believed
g = game({"Karthus": 4, "Gnar": 1, "Olaf": 1, "Annie": 1}, ["Karthus", "Gnar", "Olaf"])
rest = [("Gnar", 1, None), ("Olaf", 1, None)]
faces(g, [("Karthus", 2, None), *rest, ("Karthus", 1, 0)])
faces(g, [("Karthus", W.Hid(1), None), *rest, ("Karthus", 1, 0)])
assert g.units["Karthus"]["count"] == 4, g.units
# His row of items is covered: they stay his, and nobody else gets them
g = game({"Karthus": 3, "Viego": 3}, ["Karthus", "Viego"])
values = st["itemValues"]
def items(groups, who, seconds):
    for _ in range(seconds):
        clock[0] += 1
        g.see_equipped(groups, values, st["best"], 0, [2] * len(groups), [(i * .2, .3) for i in range(len(groups))], who, [{}] * len(groups))
items([["BT", "BW"]], ["Karthus"], 5)
items([], [], 120)
assert sorted(g.units["Karthus"]["items"]) == ["BT", "BW"] and not g.units["Viego"]["items"], g.units
items([["BT"]], [None], 5)
assert sorted(g.units["Karthus"]["items"]) == ["BT", "BW"] and not g.units["Viego"]["items"], g.units
items([["BT", "BW"]], ["Viego"], 60)                     # seen on somebody else for long: moved
assert sorted(g.units["Viego"]["items"]) == ["BT", "BW"] and not g.units["Karthus"]["items"], g.units
# On the bench with all his copies, while an emblem gives his trait to the board: he isn't on the board
champs = st["champions"]
k = next(k for k, c in champs.items() if k != "Neeko" and "K/DA" in c["traits"])
g = game({k: 1, "Neeko": 1, "Olaf": 1, "Gnar": 1}, [k, "Olaf", "Gnar"])
count = W.Counter(t for u in (k, "Olaf", "Gnar") for t in champs[u]["traits"])
g.my_traits = {**count, **{t: count[t] + 1 for t in champs["Neeko"]["traits"]}}
faces(g, [(k, 1, None), ("Olaf", 1, None), ("Gnar", 1, None), ("Neeko", 1, 0)], 12)
assert "Neeko" not in (g.team or ()), g.team
print("PLATE OK")
# His items went to somebody who has one already, or to two others: only they wear them now
for after in ({"Ziggs": ["GS", "RG", "BT"]}, {"Ziggs": ["GS", "RG"], "Amumu": ["BT"]}):
    for order in (["Lulu", "Ziggs", "Amumu"], ["Amumu", "Ziggs", "Lulu"]):
        g = game({k: 3 for k in order}, order)
        items([["RG", "BT"], ["GS"]], ["Lulu", "Ziggs"], 20)
        items(list(after.values()), list(after), 60)
        assert {k: sorted(u["items"]) for k, u in g.units.items() if u["items"]} == {k: sorted(v) for k, v in after.items()}, g.units
print("MOVED ITEMS OK")
