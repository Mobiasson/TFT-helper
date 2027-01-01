"""A worn emblem counts: nobody is swapped out when that breaks a finished high trait step."""
import sys; sys.path.insert(0, "/home/claude")
import tft_helper as T, watcher as W
T.CACHE = "/tmp/none_keep.json"; T.fetch_riot = lambda: {"img": {}, "augments": {}}
st = T.load_static()
g = W.Game(st); w = W.Watcher(g, "/tmp/x/keep")
g.locked = "Juggernaut Vayne"; g.level, g.stage, g.xp, g.gold, g.health = 8, (4, 6), (8, 68), 51, 55
board = {"Camille": (3, []), "Locke": (1, []), "Nidalee": (3, ["JG", "RB"]), "Nunu & Willump": (1, []), "Olaf": (3, []),
         "Swain": (3, ["WW", "RV"]), "Varus": (3, []), "Vayne": (1, [])}
for k, (n, i) in {**board, "Viego": (1, []), "Shyvana": (1, [])}.items():
    g.add_unit(k, True); g.units[k].update(count=n, items=[x for x in i if x in st["items"]], manual=False)
g.team = set(board); g.emblems = ["Rock"]; g.my_traits = {"Rock": 7, "Frontman": 2}
T.view(st, g, w); r = T.view(st, g, w)["ready"]
assert "Locke" not in r["out"], (r["put"], r["out"])
print("EMBLEM KEEP OK", r["put"], r["out"])
