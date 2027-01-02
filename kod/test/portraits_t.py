"""Opponents' champions read from the damage list; who is out of the match."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2
import numpy as np
import portraits as P
import tft_helper as T
import watcher as W

p = P.Portraits()
assert set(P.NAMES) == set(T.load_static()["champions"])
H, WI = 900, 1600
art = np.frombuffer(P.zlib.decompress(P.base64.b85decode(P.PICTURES)), np.uint8).reshape(-1, 20, 20, 3)
a = np.full((H, WI, 3), (18, 31, 32), np.uint8)
show = ["Jinx", "Nidalee", "Akali (K/DA)", "Karthus", "Zeri"]
for k, n in enumerate(show):
    s, x, y = round(P.ICON * H), WI - P.THEIRS * H, (P.FIRST + k * P.STEP) * H
    x0, y0 = int(round(x - s / 2)), int(round(y - s / 2))
    a[y0:y0 + s, x0:x0 + s] = cv2.resize(art[P.NAMES.index(n)], (s, s))[..., ::-1]
assert [n for n, _ in p.look(a)] == show, p.look(a)
assert p.look(a, P.MINE) == []
g = W.Game(T.load_static())
g.names = ["Anna", "Berit"]
g.stage = (4, 2)
g.see_list("Anna", [("Jinx", 2), ("Zeri", 1)], 50)
assert "Anna" not in g.foes                          # two names may be a mistake
g.see_list("Anna", [("Jinx", 2), ("Zeri", 1), ("Lux", 3)], 50)
assert g.foes["Anna"]["units"] == {"Jinx": 2, "Zeri": 1, "Lux": 3} and not g.opponents.get("Anna", {}).get("dead")
g.see_them("Anna", [("Ekko", 1)])
g.see_them("Anna", [("Ekko", 1)])
g.see_them("Anna", [("Ekko", 1)])
assert g.foes["Anna"]["units"] == {"Jinx": 2, "Zeri": 1, "Lux": 3, "Ekko": 1}
g.see_list("Anna", [], -3)
assert g.opponents["Anna"]["dead"]
g.see_alive({"Anna", "Berit"}, {"Anna", "Berit"}, {"Berit"})      # a grey picture is certain at once
assert g.opponents["Berit"]["dead"]
print("PORTRAITS OK")
g = W.Game(T.load_static())
g.owner, g.unsure = "me", False
unit = lambda n: {"count": n, "items": [], "carry": None, "role": None, "manual": False}
g.units = {"Jinx": unit(1), "Zeri": unit(1), "Lux": unit(1), "Ekko": unit(4)}
g.team = {"Jinx", "Zeri", "Lux"}
g.where = {"Zeri": (0, .3, 1)}
g.see_my_list([("Jinx", 2), ("Zeri", 2), ("Lux", 1), ("Ekko", 3)])
assert [g.units[k]["count"] for k in ("Jinx", "Zeri", "Lux", "Ekko")] == [3, 1, 1, 4]     # Zeri stands there with one star, Ekko isn't on the board
print("OWN LIST OK")
# Nobody I see has his looks, but he fought for me last and a bar with his stars has no name: not sold
import time
clock = [1e9]
time.time = lambda: clock[0]
for listed in (True, False):
    g = W.Game(T.load_static())
    g.owner, g.unsure, g.level, g.stage = "me", False, 4, (3, 2)
    g.units = {k: unit(n) for k, n in {"Camille": 3, "Gnar": 1, "Olaf": 1, "Annie": 1}.items()}
    g.team = {"Camille", "Gnar", "Olaf", "Annie"}
    g.my_traits = dict(W.Counter(t for k in g.units for t in g.static["champions"][k]["traits"]))
    g.listed = {"Camille": 2} if listed else {}
    bars = [("Gnar", 1, None), ("Olaf", 1, None), ("Annie", 1, None), (None, 2, None), (None, 2, None), ("Annie", 1, 0)]
    for _ in range(40):
        clock[0] += .5
        g.seats = {0: .65}
        g.see_faces([{"name": n, "stars": s, "seat": k, "x": i * .1, "y": .4, "far": .5, "isnt": {"Camille"}} for i, (n, s, k) in enumerate(bars)], clock[0])
    assert ("Camille" in g.units) == listed, (listed, g.units)
print("LISTED STAYS OK")
# Sold after that fight, and somebody new without a name in his place: his own traits are off the list
g = W.Game(T.load_static())
g.owner, g.unsure, g.level, g.stage = "me", False, 4, (3, 2)
g.units = {k: unit(1) for k in ("Camille", "Gnar", "Olaf", "Annie")}
g.my_traits = dict(W.Counter(t for k in ("Gnar", "Olaf", "Annie", "Smeech") for t in g.static["champions"][k]["traits"]))
g.listed = {"Camille": 1}
for _ in range(40):
    clock[0] += .5
    g.seats = {0: .65}
    g.see_faces([{"name": n, "stars": 1, "seat": k, "x": i * .1, "y": .4, "far": .5, "isnt": {"Camille"}}
                 for i, (n, k) in enumerate([("Gnar", None), ("Olaf", None), ("Annie", None), (None, None), ("Annie", 0)])], clock[0])
assert "Camille" not in g.units, g.units
# A player with a grey picture of his own and a health number is still in
a = np.zeros((900, 1600, 3), np.uint8)
a[:, 1500:] = np.random.default_rng(0).integers(40, 200, (900, 100, 1))
r = W.Reader.__new__(W.Reader)
r.alive_at = []
assert W.ashen(a, .5) and r.grey(a, .5)
r.alive_at = [.505]
assert not r.grey(a, .5)
print("SOLD AND GREY OK")
