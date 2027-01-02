"""Somebody sold right before a fight is gone at once: gold for exactly him, and his place empty or the
fight hides the bench. And an augment's creature is nobody I sold."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tft_helper as T
import watcher as W

clock = [1e9]
time.time = lambda: clock[0]
st = T.load_static()
cost = {n: sorted(k for k, c in st["champions"].items() if c["cost"] == n and not c.get("unlock")) for n in (1, 2, 3, 4)}
A, B, C, D = cost[3][0], cost[3][1], cost[4][0], cost[2][0]
unit = lambda n: {"count": n, "items": [], "carry": None, "role": None, "manual": False}


def game(bars, gold=20, **more):
    """A look at the board and bench, just now. bars: (champion, stars, bench place)."""
    g = W.Game(st)
    g.stage, g.level, g.gold, g.gold_at, g.gold_try = (3, 2), 6, gold, (3, 2), gold
    for k, s, _ in bars:
        g.units.setdefault(k, unit(0))["count"] += 3 ** (s - 1)
    for k, n in more.items():
        g.units[k]["count"] = n
    g.misses = dict.fromkeys(g.units, 0)
    g.stood_there, g.benched, g.bench_open = (clock[0], list(bars)), {k for k, _, p in bars if p is not None}, clock[0]
    g.stood_on = {(k, s): clock[0] for k, s, p in bars if p is None}
    g.stand, g.faced = sum(p is None for *_, p in bars), {p for *_, p in bars if p is not None}
    return g


def rise(g, by, after=.5):
    clock[0] += after
    for _ in range(2):
        g.see_stage((3, 2), 6, gold=(g.gold if _ else g.gold) + by if not _ else g.gold_try)


def fight(g, seconds=3):
    for _ in range(seconds * 2):
        clock[0] += .5
        g.see_bars({}, 2)


count = lambda g, k: g.units.get(k, {}).get("count", 0)
# the fight begins before anybody looked again
g = game([(A, 2, None), (A, 1, 3), (D, 1, 4)]); rise(g, 3); assert count(g, A) == 4; fight(g); assert count(g, A) == 3, g.units
g = game([(A, 2, None), (C, 1, 3)]); rise(g, 4); fight(g); assert C not in g.units and count(g, A) == 3
# his place is empty: no waiting
g = game([(A, 1, 3), (B, 1, 5)]); rise(g, 3); g.see_bars({3: .5}, g.stand); assert B not in g.units and count(g, A) == 1
# two it may have been, and no look: nothing is guessed
g = game([(A, 1, 3), (B, 1, 5)]); rise(g, 3); fight(g); assert count(g, A) == count(g, B) == 1
# two at once, and then a third
g = game([(A, 1, 3), (D, 1, 5), (C, 1, 6)]); rise(g, 5); g.see_bars({6: .5}, g.stand); assert set(g.units) == {C}
rise(g, 4); fight(g); assert not g.units
# three gold can be one champion or two: only a look at the bench tells
E = cost[1][0]
g = game([(A, 1, 3), (D, 1, 5), (E, 1, 6)]); rise(g, 3); fight(g); assert len(g.units) == 3
g = game([(A, 1, 3), (D, 1, 5), (E, 1, 6)]); rise(g, 3); g.see_bars({3: .5}, g.stand); assert set(g.units) == {A}
# the gold came from elsewhere: everybody sits where he sat
g = game([(A, 1, 3)]); rise(g, 3)
for _ in range(5):
    clock[0] += .5; g.see_bars({3: .5}, g.stand)
fight(g); assert count(g, A) == 1
# gold that is nobody's price, and gold in the middle of a fight
g = game([(A, 1, 3)]); rise(g, 5); fight(g); assert count(g, A) == 1
g = game([(A, 1, 3)]); fight(g, 5); rise(g, 3); fight(g); assert count(g, A) == 1

# seven bars at level 6: the one without a name is the creature, and not the one I sold
def look(g, bars, seconds):
    for _ in range(int(seconds * 2)):
        clock[0] += .5
        g.see_bars({s: .5 for *_, s in bars if s is not None}, sum(s is None for *_, s in bars))
        g.see_faces([{"name": k, "stars": n, "seat": s, "far": .4, "isnt": set(), "x": i * .1, "y": .3 if s is None else .8} for i, (k, n, s) in enumerate(bars)], clock[0])
team = cost[1][:4] + cost[2][1:3]
for extra in (0, 1):
    g = W.Game(st); g.stage, g.level, g.gold, g.gold_at, g.gold_try = (3, 2), 6, 20, (3, 2), 20
    names = [(k, 1, None) for k in team[:5 + extra]] + [(None, 2, None)]
    g.units = {k: unit(1) for k in team[:5 + extra]}; g.units[A] = unit(3); g.misses = dict.fromkeys(g.units, 0)
    look(g, names + [(A, 2, 2), (team[0], 1, 1)], 4); assert A in g.units
    look(g, names + [(team[0], 1, 1)], 20)
    assert (A in g.units) == (not extra), (extra, g.units.keys())

# Two without a name at the moment: their stars say who they are, whatever the looks rule out. Nobody gets copies for it
P, Q = A, B
g = W.Game(st); g.stage, g.level, g.gold, g.gold_at, g.gold_try = (3, 2), 6, 20, (3, 2), 20
g.units = {**{k: unit(1) for k in team[:4]}, P: unit(3), Q: unit(1)}; g.misses = dict.fromkeys(g.units, 0)
known = [(k, 1, None) for k in team[:4]]
look(g, known + [(P, 2, None), (Q, 1, None)], 4)
face = lambda i, k, n, no=(): {"name": k, "stars": n, "seat": None, "far": .4, "isnt": set(no), "x": i * .1, "y": .3}
for _ in range(12):
    clock[0] += .5
    g.see_faces([face(i, *b[:2]) for i, b in enumerate(known)] + [face(4, None, 2, {P}), face(5, None, 1, {Q})], clock[0])
assert (count(g, P), count(g, Q)) == (3, 1), g.units
print("SOLD OK")
