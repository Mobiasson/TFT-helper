"""A duplicator that makes a star comes first, and a comp pair isn't benched for a lone outsider (match 24, 2-7)."""
import sys; sys.path.insert(0, "/home/claude")
import tft_helper as T, watcher as W
T.CACHE = "/tmp/none_star.json"; T.fetch_riot = lambda: {"img": {}, "augments": {}}
st = T.load_static()
g = W.Game(st); w = W.Watcher(g, "/tmp/x/star")
g.locked = "Hyperpop Reroll"; g.level, g.stage, g.xp, g.gold, g.health = 4, (2, 7), (6, 10), 33, 87
for k, (n, i) in {"Ziggs": (8, ["BT"]), "Amumu": (1, ["VN"]), "Kobuko": (2, []), "Seraphine": (1, []), "Tristana": (1, [])}.items():
    g.add_unit(k, True); g.units[k].update(count=n, items=i, manual=False)
g.team = {"Ziggs", "Amumu", "Kobuko", "Seraphine"}; g.bench_try = ["xTiny Champion Duplicator"]
T.view(st, g, w); v = T.view(st, g, w)
steps = [s["do"] for s in v["play"]["steps"]]
assert steps[0] == "Use the Tiny Champion Duplicator on Ziggs", steps
assert "Kobuko" not in v["ready"]["out"], (v["ready"]["put"], v["ready"]["out"])
print("STAR FIRST OK", steps, v["ready"]["out"])
