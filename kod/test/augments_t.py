"""What my augments change: the rules of a match with and without them.
Pictures (cards, the row above the board, the Bias) are checked by augments_seen.py."""
import os, sys, time
sys.path.insert(0, os.environ.get("ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import tft_helper as T, watcher as W, augments as A, lineup as L
AUGS = {n: "" for n in [*A.EFFECTS, "Heartsteel Crown", "Swordsmith", "Trade Sector+"]}
T.fetch_riot = lambda: {"img": {}, "augments": AUGS}
T.CACHE = "/tmp/none_augments.json"
if os.path.exists(T.CACHE): os.remove(T.CACHE)
st = T.load_static(); ch = st["champions"]; bad = []
def ok(what, good, more=""):
    print("ok  " if good else "FAIL", what, "" if good else more)
    if not good: bad.append(what)
rules = lambda *n, e=(): A.apply(st, tuple((x, True) for x in n), e)
hs = lambda units: sum("Heartsteel" in ch[u]["traits"] for u in units)

# every name and champion in the table exists
for n, e in A.EFFECTS.items():
    for u in [*e.get("unit", ()), *e.get("role", ())]: ok(f"{n}: {u}", u in ch) if u not in ch else None
    for t in [*e.get("trait", ()), *e.get("member", ()), *(e["emblem"] if isinstance(e.get("emblem"), list) else ())]:
        if t not in st["traits"]: ok(f"{n}: {t}", False)
ok("nothing taken changes nothing", rules() is st and rules("Swordsmith") is st)
ok("same augments, same rules", rules("Small Squad") is rules("Small Squad"))

s = rules("Small Squad")
for m, old in zip(s["meta"], st["meta"]):
    if hs(old["units"]) > 3:
        ok(f"{m['name']} with Small Squad: {', '.join(m['units'])}", hs(m["units"]) == 3 and len(m["units"]) == len(old["units"])
           and m["carry"] in m["units"] and set(m["builds"]) <= set(m["units"]) and len(set(m["units"])) == len(m["units"]))
        ok("  its win rate isn't shown", T.rank_comps(s, {}, [])[[c["name"] for c in T.rank_comps(s, {}, [])].index(m["name"])]["win"] is None)
    else:
        ok(f"{m['name']} stays", m is old) if m is not old else None
p, q = L.points(st, "Heartsteel"), L.points(s, "Heartsteel")
ok("three pay more than seven", q[3] > q[7] and q[3] > p[3] and q[7] <= p[7], (p, q))
ok("strength and fast agree", all(abs(L.strength(x, t, dict.fromkeys(t, 3), {}) - float(L.fast(x, sorted(t), dict.fromkeys(t, 3), {})(
    __import__("numpy").ones((1, len(t))), len(t))[0])) < 1e-6 for x in (st, s, rules("Battle of the Bands"), rules("Verticality II", "Rare Collection"),
    rules("Heartsteel Crown"), rules("Rock All Nite")) for t in ([m["units"] for m in st["meta"]])))
ok("two bands", L.strength(rules("Battle of the Bands"), ["Sett", "Gnar", "Olaf", "Karthus"], {}, {}) - L.strength(st, ["Sett", "Gnar", "Olaf", "Karthus"], {}, {}) > 2.9)
ok("one band", abs(L.strength(rules("Battle of the Bands"), ["Sett", "Taric"], {}, {}) - L.strength(st, ["Sett", "Taric"], {}, {})) < 1e-9)
c = rules("Heartsteel Crown")
ok("an emblem counts as one more", L.points(c, "Heartsteel")[2] == p[3] and L.points(c, "Heartsteel")[0] == 0)
ok("a random emblem only once it is seen", rules("Branching Out")["taken"]["emblem"] == [] and rules("Branching Out", e=("Rock",))["taken"]["emblem"] == ["Rock"])
h = rules("Punch Line")
ok("Sett fights now", h["champions"]["Sett"]["role"] == "adfighter" and "BL" in h["best"]["Sett"] and ch["Sett"]["role"] == "tank", h["best"]["Sett"])

for n, (name, at, tank, units, items) in A.HEROES.items():
    x = rules(n); m = x["meta"][0]
    ok(f"{name}: all there", all(u in ch for u in m["units"]) and tank in m["units"] and len(m["units"]) == 8 and all(k in T.ITEMS for k in m["builds"][m["carry"]])
       and len(m["builds"][tank]) == 3 and x["plans"][name]["style"] in T.coach.__globals__["CURVES"], m)
    y = W.Game(st); y.stage, y.level, y.gold = (3, 2), 5, 40; y.taken.names[0], y.taken.since[0] = n, (2, 1)
    for u in m["units"][:4]: y.add_unit(u, manual=True)
    y.units[m["carry"]]["count"] = 3
    z = W.Watcher(y, "/tmp/x_aug/debug"); v = T.view(st, y, z)
    ok(f"  suggested with half its champions", name in [c["name"] for c in v["comps"][:2]], [c["name"] for c in v["comps"][:3]])
    y2 = W.Game(st); y2.stage, y2.level, y2.gold = (2, 5), 4, 10; y2.taken.names[0], y2.taken.since[0] = n, (2, 1)
    other = next(c for c in st["meta"] if c["name"] == "Jazz Ahri")["units"]
    for u in [m["carry"], *other[:5]]: y2.add_unit(u, manual=True)
    v2 = T.view(st, y2, W.Watcher(y2, "/tmp/x_aug/debug"))
    ok("  first also over a board for another comp, and said to lock in", v2["comps"][0]["name"] == name and v2["choice"]["name"] == name
       and v2["choice"]["lock"], (v2["comps"][0]["name"], v2["choice"]))
    T.act(st, y2, z, {"do": "lock", "name": "Jazz Ahri"}); ok("  my own lock still counts", T.view(st, y2, z)["comps"][0]["name"] == "Jazz Ahri")
    T.act(st, y, z, {"do": "lock", "name": name}); ok("  can be locked", y.locked == name and T.view(st, y, z)["comps"][0]["name"] == name)
ok("no such comp without the augment", not any(m["name"] in {h[0] for h in A.HEROES.values()} for m in st["meta"]))

# augments about a trait: a comp with that trait goes first
import suits
for n in ("Deathbringer", "Rock All Nite", "Gathering Storm", "Running Wild", "Dance Party", "Hitmaker Crown"):
    t = next(iter(suits.about_trait(st, n)))
    y = W.Game(st); y.stage, y.level, y.gold = (3, 2), 5, 20; y.taken.names[0], y.taken.since[0] = n, (2, 1)
    for u in next(c for c in st["meta"] if c["name"] == "Jazz Ahri")["units"][:6]: y.add_unit(u, manual=True)
    z = W.Watcher(y, "/tmp/x_aug/debug"); v = T.view(st, y, z)
    ok(f"{n}: {t} comp first over another board", sum(t in ch[u["id"]]["traits"] for u in v["comps"][0]["units"]) >= 3, v["comps"][0]["name"])
    T.act(st, y, z, {"do": "lock", "name": "Jazz Ahri"}); v = T.view(st, y, z)
    ok("  locked elsewhere, such a comp is named", v["comps"][0]["name"] == "Jazz Ahri" and v["better"] in suits.lead(A.apply(st, y.taken.key(y.stage), ()), [n]), v["better"])
for t in ("Arcanist", "Beach Pop", "Choreographer", "Classical", "Heartsteel", "Hitmaker", "Illbeats", "Ionic Spark", "Jazz", "K/DA",
          "Pentakill", "Renegade", "Rock", "Slayer", "Swiftstriker", "True Damage", "Encore", "Manager"):     # traits that augments are about
    s2 = A.apply(st, ((f"{t} Crown", True),), ())
    ok(f"{t}: a comp for its augments", suits.lead(s2, [f"{t} Crown"]))
for t, c in A.TRAIT_COMPS.items():
    ok(f"{c[0]}: all there", all(u in ch for u in c[5].split(",")) and c[2] in c[5] and c[4] in c[5] and all(k in T.ITEMS for k in c[3].split())
       and sum(t in ch[u]["traits"] for u in c[5].split(",")) >= min(4, sum(t in x["traits"] for x in ch.values())))

# buying and selling
field = {"Sett": 3, "Olaf": 1, "Kennen": 1, "Kayn": 1}
def adv(x, gold, shop, **k): return L.advise(x, field, {"Zoe": 1, "Taric": 1}, shop, 5, gold, {}, stage=3, **k)
ok("no interest: buys at 20 gold", len(adv(rules("Hustler"), 20, ["Kayn"])["buy"]) >= len(adv(st, 20, ["Kayn"])["buy"]))
ok("no interest: nothing sold for it", adv(rules("Hustler"), 19, [])["sell_why"] != "interest")
fixed = adv(st, 20, [], fixed=["Sett", "Olaf", "Kennen", "Kayn"])
ok("who fought stays", not fixed["out"] and not {x["id"] for x in fixed["sell"]} & set(field), fixed)
def play(x, gold, level=6, rnd=(3, 3)):
    m = next(m for m in x["meta"] if m["name"] == "Jazz Ahri")
    comp = {**m, "units": [{"id": u, "owned": False} for u in m["units"]], "rivals": 0}
    t = x.get("taken"); return T.coach(ch, comp, x["plans"][m["name"]], {"Ahri": 1}, ["Ahri"], [], rnd, level, (0, 60), gold, 80, taken=t)["steps"]
say = lambda x, g, **k: " / ".join(s["do"] for s in play(x, g, **k))
ok("usual: stays at 50", "50 gold" in say(st, 52), say(st, 52))
ok("Hedge Fund: saves on to 60", "Save to 60" in say(rules("Hedge Fund"), 52), say(rules("Hedge Fund"), 52))
ok("Hustler: no saving", "Save to" not in say(rules("Hustler"), 32) and "50" not in say(rules("Hustler"), 52), say(rules("Hustler"), 32))
ok("Time Skip: no roll or level", not any(w in say(rules("Time Skip"), 60, level=8, rnd=(4, 3)) for w in ("Roll", "Level", "Buy")))

# the match
g = W.Game(st); w = W.Watcher(g, "/tmp/x_aug/debug")
g.stage, g.level = (3, 3), 6
ok("room is the level", g.room == 6)
g.taken.names[0], g.taken.since[0] = "Cursed Crown", (2, 1)
ok("Cursed Crown: two more", g.room == 8)
g.taken.names[0], g.taken.since[0] = "Solo Leveling", (3, 2)
ok("Solo Leveling: one", g.room == 1); g.stage = (4, 3); ok("and later all again", g.room == 6)
g.taken = A.Taken(); t0 = time.time()
for u in ("Sett", "Ezreal", "Yone", "Kayn", "Leona", "K'Sante"): g.add_unit(u, manual=True)
g.gold = 30; g.my_traits = {"Heartsteel": 5}
for comp in ("Heartsteel Yone", None):
    g.locked = comp
    for names in ([], ["Small Squad"], ["Hustler"], ["NO SCOUT NO PIVOT"], ["Punch Line"], ["The Golden Dragon"], ["Cursed Crown"], ["Duplicator Deal"]):
        g.taken.names[:len(names)] = names; g.taken.since = [(2, 1)] * 3
        v = T.view(st, g, w)
        ok(f"window with {names or 'nothing'}, {comp}", [x["name"] for x in v["took"]] == names)
        if names == ["Small Squad"]:
            ok("  at most three Heartsteel in the comp", hs(u["id"] for u in v["comps"][0]["units"]) <= 3, v["comps"][0]["units"])
        g.taken.names = [None] * 3
g.locked = "Heartsteel Yone"
T.view(st, g, w); a = T.view(st, g, w)["comps"][0]; g.taken.names[0] = "Small Squad"; b = T.view(st, g, w)["comps"][0]
ok("a locked comp keeps its name, with fewer Heartsteel", a["name"] == b["name"] and hs(u["id"] for u in a["units"]) > 3 == hs(u["id"] for u in b["units"]))
board = [dict(id=u, items=i, carry=c, count=n, role=None) for u, i, c, n in (("Yone", ["BN", "BG"], True, 3), ("Sett", [], False, 3), ("Kayn", [], False, 1))]
on = {"Yone", "Sett", "Kayn"}
def tip(bias, n=3, blue=None):
    k = A.Taken(); k.bias, k.bias_at, k.blue, k.blue_at, k.calm = bias, t0, blue, t0, t0
    first = A.bias_tip(st, k, board, on, {"Heartsteel": n}, t0)
    ok("moving the Bias isn't said at once", not (first and "Move" in first[0]), first)
    return A.bias_tip(st, k, board, on, {"Heartsteel": n}, t0 + 5)
ok("Bias on Sett: move it", tip(("Sett",)) and tip(("Sett",))[0] == "Move the Bias to Yone", tip(("Sett",)))
ok("Bias right: quiet", tip(("Yone",)) is None); ok("Bias unseen: quiet", tip(None) is None)
ok("Bias free: use it", tip(()) and tip(())[0] == "Put the Bias on Yone")
ok("five, the second not seen: quiet", tip(("Yone",), 5) is None and tip((), 5) is None)
ok("five, the second free", tip(("Yone",), 5, ())[0] == "Put the second Bias on Sett", tip(("Yone",), 5, ()))
ok("five, only the first free", tip((), 5, ("Sett",))[0] == "Put the Bias on Yone", tip((), 5, ("Sett",)))
k = A.Taken(); k.bias, k.bias_at = ("Sett",), t0; [A.bias_tip(st, k, board, on, {"Heartsteel": 3}, t0 + x) for x in (0, 2)]
ok("in a fight no move", A.bias_tip(st, k, board, on, {"Heartsteel": 3}, t0 + 5) is None)
ok("five, both right: quiet", tip(("Sett",), 5, ("Yone",)) is None)
ok("five, both free", tip((), 5, ())[0] == "Put the Bias on Yone")
ok("five, blue on the wrong one", tip(("Sett",), 5, ("Kayn",))[0] in ("Move the blue Bias to Yone", "Move the orange Bias to Yone"), tip(("Sett",), 5, ("Kayn",)))
bars = [("Kayn", 0, 0), ("Ashe", 1, 0), (None, 2, 0), ("Elise", 3, 0)]; every = set(A.BIAS) - {"Alune", "K'Sante"}
no = [(), every | {"K'Sante"}, every, every | {"Alune", "K'Sante"}]
ok("who stands on a heart: only Heartsteel, by who is left", [b[0] for b in A.named(bars, no, {"Kayn", "Alune", "K'Sante", "Elise"}, False)] == ["Kayn", "Alune", "K'Sante", None])
ok("with an emblem anybody can", A.named(bars, no, {"Kayn"}, True) == bars)
ok("one name for two bars: neither", [b[0] for b in A.named(bars[1:3], [every | {"K'Sante"}] * 2, {"Alune"}, False)] == [None, None])
ok("two Heartsteel: quiet", tip((), 2) is None)
st["augments"]["Arcane Viktor-y"] = {"traits": [], "desc": ""}; st["augments"]["Big Solo"] = {"traits": ["Heartsteel"], "desc": ""}
offers = T.rate_augments(st, ["Arcane Viktor-y", "Big Solo"], {"Heartsteel": 5}, [a], [], [], 7, {})
ok("Big Solo first with five Heartsteel", offers[0]["name"] == "Big Solo", offers)
offers = T.rate_augments(st, ["Arcane Viktor-y", "Big Solo"], {"Heartsteel": 1}, [a], [], [], 7, {})
ok("not with one", offers[0]["name"] == "Arcane Viktor-y", offers)
offers = T.rate_augments(st, ["Small Squad", "Swordsmith"], {"Heartsteel": 5}, [a], [], [], 6, {})
ok("Small Squad isn't picked with five Heartsteel", offers[0]["name"] == "Swordsmith", offers)
print(len(bad), "FAILED" if bad else "failed", bad); sys.exit(bool(bad))
