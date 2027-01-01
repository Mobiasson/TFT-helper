"""Which comp to go for: the comps shown with the first augment, the one pick with its reasons and its
backup, and when it is time to lock in."""
import os, sys, time
sys.path.insert(0, os.environ.get("ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import tft_helper as T, watcher as W, augments as A, suits as S
NAMES = sorted({*A.EFFECTS, *S.SUITS, *A.HEROES, "Swordsmith II", "Rolling For Days", "Mad Science", "Choreographer Circlet", "Slayer Crown", "Champ Delivery++"})
T.fetch_riot = lambda: {"img": {}, "augments": {n: "" for n in NAMES}}
T.CACHE = "/tmp/none_choose.json"
if os.path.exists(T.CACHE): os.remove(T.CACHE)
st = T.load_static(); names = {m["name"] for m in st["meta"]}; bad = []
def ok(what, good, more=""):
    print("ok  " if good else "FAIL", what, "" if good else more)
    if not good: bad.append(what)

new = {"Pentakill Mordekaiser", "Beach Pop Taliyah", "Heartsteel Aphelios Yone", "Rock 7"}     # the comps of December 31
ok("every comp in the lists exists", all(c in names | new for f in S.SUITS.values() for c in f), [c for f in S.SUITS.values() for c in f if c not in names | new])
ok("a bigger size is the same augment", S.suits(st, "Jeweled Lotus II") == S.suits(st, "Jeweled Lotus") != {})
ok("an augment all comps take picks none", not S.suits(st, "Portable Forge"))
ok("an emblem suits the comp built on it", list(S.suits(st, "Slayer Crown")) == ["Viego Slayer Reroll"])
ok("one that suits any comp says so", (S.kind(st, "Portable Forge"), S.suits(st, "Portable Forge")) == ("any", {}))
ok("an emblem suits a comp with three of its trait", list(S.suits(st, "Arcanist Circlet")) == ["Vladimir Fast 9"], S.suits(st, "Arcanist Circlet"))
ok("a hero augment has its own comp", S.shown(st, "Punch Line", []) == [{"name": "Punch Line Sett", "carry": "Sett"}])
ok("the first augment counts double", S.pull(st, ["High Rolling"])["Qiyana Reroll"] > S.pull(st, ["Portable Forge", "High Rolling"])["Qiyana Reroll"] > 0)
base = T.rank_comps(st, {}, [])
none, some = S.shown(st, "Ascension", base), S.shown(st, "Ascension", T.rank_comps(st, {"Ahri": 1, "Illaoi": 1, "Lucian": 1, "Garen": 1}, []))
ok("at most three comps", 0 < len(none) <= 3)
ok("what I own decides which come first", some[0]["name"] == "Jazz Ahri", (none, some))
rows = T.rate_augments(st, ["Star Power", "Rolling For Days", "Mad Science", "Solo Plate"], {}, base, [], {}, 4, first=True)
ok("each offer has its comps", all(("comps" in r) and ("suits" in r) for r in rows))
ok("later offers don't", not any("comps" in r for r in T.rate_augments(st, ["Star Power"], {}, base, [], {}, 6)))

class Idle:
    status, reading, windows, icon_count, recorder = "", True, [], 0, None
def game(rnd, level, units, took=()):
    g = W.Game(st); g.stage, g.level, g.gold, g.health = rnd, level, 30, 90
    for u, n in units.items():
        g.add_unit(u, manual=True); g.units[u]["count"] = n
    for i, a in enumerate(took): g.taken.names[i], g.taken.since[i] = a, (2, 1)
    return g
T_NOW = [time.time()]
time.time = lambda: T_NOW[0]
def see(g, rnd=None, secs=12):
    if rnd: g.stage = rnd
    T.view(st, g, Idle); T_NOW[0] += secs; T.view(st, g, Idle); T_NOW[0] += secs
    return T.view(st, g, Idle)
g = game((1, 2), 1, {}); ok("nothing owned: no pick", see(g)["choice"] is None)
g = game((1, 3), 2, {"Qiyana": 1}); v = see(g)
ok("one champion: a pick, still early", v["choice"] and v["choice"]["early"] and v["choice"]["name"] == v["comps"][0]["name"], v["choice"])
g = game((2, 2), 4, {"Neeko": 2, "Lillia": 2, "Elise": 1}); a = see(g)
g.taken.names[0], g.taken.since[0] = "Star Power", (2, 1); b = see(g)
ok("the first augment sets the tone", b["choice"]["name"] == "K/DA Neeko" and b["choice"]["why"][0]["kind"] == "augment", (a["choice"], b["choice"]))
ok("and a backup, another one", b["choice"]["backup"] not in (None, "K/DA Neeko"))
ok("too early to lock", not b["choice"]["lock"])
JAX = {"Jax": 4, "Nasus": 3, "Seraphine": 3, "K'Sante": 1, "Lillia": 3, "Kennen": 1}
g = game((3, 1), 6, JAX); x = [see(g, r)["choice"] for r in ((3, 1), (3, 2), (3, 3), (3, 5))]
ok("a reroll with its carry is locked in stage 3, once it has held", [c["lock"] for c in x] == [False, False, True, True] and x[0]["name"] == "Jax Reroll", x)
w = g.way; fit = lambda n, s: {"name": n, "score": s, "team": ["Jax"], "comp": n}
w["took"], w["fresh"], w["wait"] = 0, None, None
T_NOW[0] += 60; ways = [fit("Ashe Reroll", 45), fit("Jax Reroll", 40)]
for i in range(3): T_NOW[0] += 15; y = T.steady_way(g, ways, (3, 6), {"Jax": 4}, 1)
ok("told to lock in, a new augment and a lead of 5 don't change it", y["name"] == "Jax Reroll", y)
ways = [fit("Ashe Reroll", 47), fit("Jax Reroll", 40)]
for i in range(3): T_NOW[0] += 15; y = T.steady_way(g, ways, (3, 7), {"Jax": 4}, 1)
ok("a lead of 7 does", y["name"] == "Ashe Reroll", y)
g = game((4, 1), 6, {"Annie": 5, "Elise": 1, "Swain": 1, "Lux": 2}); x = [see(g, r)["choice"] for r in ((4, 1), (4, 2), (4, 3), (4, 5))]
ok("two of its eight champions are too few to lock in", not any(c["lock"] for c in x), x)
h = game((2, 6), 5, {"Olaf": 3, "Gnar": 3}); near_, far_ = fit("Juggernaut Vayne", 30), fit("Rock Aurora", 40)
h.way.update(name="Juggernaut Vayne", took=1, round=(2, 1))
for i in range(3): T_NOW[0] += 15; y = T.steady_way(h, [far_, near_], (2, 6), {"Olaf": 3}, 1, {"Rock Aurora": 0, "Juggernaut Vayne": 2})
ok("no change to a comp I have nobody of", y["name"] == "Juggernaut Vayne", y)
KAYLE = {"Olaf": 2, "Galio": 1, "Swain": 2, "Bard": 1, "Mel": 1, "Yorick": 1, "Locke": 1}
g = game((3, 2), 7, KAYLE); x = [see(g, r)["choice"] for r in ((3, 2), (3, 5), (3, 7), (4, 1), (4, 2))]
ok("a level 8 comp not before 4-1", not any(c["lock"] for c in x[:3]), x)
g.locked = "Jax Reroll"; v = see(g)
ok("locked in: no pick any more", v["choice"] is None and v["locked"] == "Jax Reroll")
banned = frozenset({"TV"}); T.without(st, banned)
taken = A.apply(st, (("Bite Marks", True),))
ok("an augment stays counted when an item is left out", "Bite Marks Elise" in T.without(taken, banned)["plans"])
print(f"{len(bad)} FAILED" if bad else "all passed"); sys.exit(bool(bad))
