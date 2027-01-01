"""3 stars come from the mark, not from the copies counted: nobody at 3 stars is rolled for."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coach, tft_helper
static = tft_helper.load_static()
plan = static["plans"]["Hyperpop Reroll"]
comp = next(m for m in static["meta"] if m["name"] == "Hyperpop Reroll")
comp = {**comp, "units": [{"id": u, "owned": True} for u in comp["units"]]}
for done in (plan["roll"][:3], plan["roll"]):
    owned = {u: 9 if u in done else 4 for u in plan["roll"]}
    out = coach.coach(static["champions"], comp, plan, owned, list(owned)[:6], [], (4, 6), 6, (26, 36), 51, 45)
    text = " | ".join(s["do"] + ": " + s.get("why", "") for s in out["steps"])
    print(text)
    rolls = [s for s in out["steps"] if s["do"].startswith("Roll")]
    assert not any(u in s.get("why", "") for s in rolls for u in done), text
    if len(done) == len(plan["roll"]):
        assert not rolls, text
    got = tft_helper.rank_comps(static, owned, [], 4)
    row = next(c for c in got if c["name"] == "Hyperpop Reroll")
    assert not set(row["rollfor"]) & set(done) and bool(row["roll"]) == bool(row["rollfor"]), row
print("OK")

# The mark over his own items, or at his named bar, makes 3 stars out of fewer counted copies
import watcher
now = [1000.0]
watcher.time.time = lambda: now[0]
g = watcher.Game(static)
g.units = {"Kobuko": {"count": 5, "items": ["VV"], "carry": None, "role": None, "manual": False}}
g.team, g.level = None, 6
values, builds = static["itemValues"], static["best"]
for _ in range(2):
    g.see_equipped([["VV"]], values, builds, marks=[3], places=[(.5, .3)])
    now[0] += 1
assert g.units["Kobuko"]["count"] == 5, "too soon"
now[0] += watcher.GOLDEN
g.see_equipped([["VV"]], values, builds, marks=[3], places=[(.5, .3)])
assert g.units["Kobuko"]["count"] == 9, g.units
g.units["Kobuko"]["count"] = 5
for _ in range(2):
    now[0] += watcher.GOLDEN
    g.see_equipped([["VV"]], values, builds, marks=[2], places=[(.5, .3)])
assert g.units["Kobuko"]["count"] == 5, g.units
print("GOLD OK")

# 3-stars whose faces I don't know still count as on my board
g = watcher.Game(static)
board = ["Kobuko", "Ziggs", "Tristana", "Lulu"]
g.units = {k: {"count": 9 if k != "Lulu" else 3, "items": [], "carry": None, "role": None, "manual": False} for k in board}
g.level, g.seats, g.seats_at = 4, {}, now[0]
bars = [{"name": "Lulu" if s == 2 else None, "x": i * .1, "y": .5, "stars": s, "seat": None, "isnt": set()} for i, s in enumerate((3, 3, 3, 2))]
for _ in range(3):
    g.see_faces(bars, now[0]); now[0] += 1
assert g.there == set(board) and not g.nameless, (g.there, g.sees)
print("GOLD SEEN OK")

# A champion dragged to sell hides most of the board: the board shown stays, also over a level up
g = watcher.Game(static)
scene = lambda level: ((None,) * 5, level, (3, 3))
new = lambda team, dark: {"team": team, "put": [], "out": [], "buy": [], "field": team, "mine": sorted(board), "dark": dark, "exact": not dark, "purse": 50, "given": [1], "rest": []}
tft_helper.steady_board(g, new(board, 0), 100.0, scene(5), static)
assert tft_helper.steady_board(g, new(board[:1], 3), 101.0, scene(6), static)["team"] == board
assert tft_helper.steady_board(g, new(board[:1], 3), 101.0 + tft_helper.GAP, scene(6), static)["team"] == board[:1]
print("DRAG OK")
