"""The augment pick follows the board, the items and the comp, not only the general tier.
The first case is Mikael's screenshot of December 27: Supercombobulator over a Heartsteel board."""
import json, os, sys
sys.path.insert(0, os.environ.get("ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import tft_helper as T, fit as F, meta, suits as S
SAYS = {"Management Track": "Gain a Manager Emblem and a Leona.", "Sword Overflow": "Gain 4 BF Swords."}
NAMES = sorted({*F.SWAPS, *F.PARTS, *F.SMITHS, *F.ITEMS, *F.REROLL, *F.LEVELS, *F.LATER, *F.HURTS, *F.CARRY, *F.ONES, *F.GOLD, *F.UNTIL,
                "Solo Leveling", "NO SCOUT NO PIVOT", "Management Track", "Wand Overflow", "TONS of Stats!", "Giant and Mighty", "Group Hug", "Comeback Story", "Expedition"})
T.fetch_riot = lambda: {"img": {}, "augments": {n: SAYS.get(n, "") for n in NAMES}}
T.CACHE = "/tmp/none_fit.json"
if os.path.exists(T.CACHE): os.remove(T.CACHE)
st = T.load_static(); bad = []
# what is checked here is the fit, not the grades, which change with the data
meta.AUGMENT_TIER.update({meta.plain(n): "A" for n in ("Supercombobulator", "Giant and Mighty", "Group Hug", "Sword Overflow")})
meta.AUGMENT_TIER[meta.plain("Management Track")] = "B"
def ok(what, good, more=""):
    print("ok  " if good else "FAIL", what, "" if good else more)
    if not good: bad.append(what)
def rate(comp, units, names, rnd=(3, 2), level=5, health=85, hand=None, before=None):
    """units: {champion: (copies, items)}"""
    own = {u: n for u, (n, _) in units.items()}
    board = [{"id": u, "items": list(k), "role": None, "count": n, "carry": False, "tank": False, "chosen": False} for u, (n, k) in units.items()]
    traits = {}
    for u in units:
        for t in st["champions"][u]["traits"]: traits[t] = traits.get(t, 0) + 1
    rows = T.rank_comps(st, own, [], rnd[0], (), traits); rows.sort(key=lambda c: c["name"] != comp)
    return T.rate_augments(st, names, traits, rows, board, {}, level, own, rnd=rnd, health=health, hand=hand, before=before)

heart = {"Sett": (3, ["BG"]), "Kayn": (3, []), "Ezreal": (3, ["BL"]), "K'Sante": (1, ["VN", "TG"]), "Ashe": (1, [])}
three = ["Management Track", "Supercombobulator", "Sword Overflow"]
r = rate("Heartsteel Aphelios Yone", heart, three); by = {x["name"]: x for x in r}
print("    ", [(x["name"], x["score"], x["why"]) for x in r])
ok("the screenshot: not Supercombobulator, and it is last", r[-1]["name"] == "Supercombobulator")
m = rate("Heartsteel Aphelios Yone", heart, ["Management Track", "Supercombobulator", "Wand Overflow"])[0]     # swords suit this comp now
ok("the screenshot: Management Track, for the comp", m["name"] == "Management Track" and "Manager" in m["why"], m)
ok("why not Supercombobulator is said", "swap out your Heartsteel Aphelios Yone board" in by["Supercombobulator"]["why"])
for n in F.SWAPS:
    q = rate("Heartsteel Aphelios Yone", heart, [n, "Group Hug"])
    ok(f"{n} counts against a comp under way", next(x for x in q if x["name"] == n)["score"] < (3 if meta.AUGMENT_TIER.get(meta.plain(n)) == "A" else 2))
q = rate("Heartsteel Aphelios Yone", {"Ashe": (1, []), "Olaf": (1, [])}, ["Supercombobulator", "Giant and Mighty"], (2, 1), 4)
ok("with a weak board it is fine", q[0]["name"] == "Supercombobulator" and "weak" in q[0]["why"], q)
q = rate("Heartsteel Aphelios Yone", {"Ashe": (1, []), "Olaf": (1, [])}, ["Supercombobulator", "Giant and Mighty"])
ok("in stage 3 no more", q[0]["name"] == "Giant and Mighty", q)
sword = lambda comp, u, items=(), hand=None: next(x["score"] for x in rate(comp, u, ["Sword Overflow", "Group Hug"], hand=hand) if x["name"] == "Sword Overflow")
viego = {"Viego": (3, []), "Briar": (3, []), "Amumu": (3, []), "Camille": (1, [])}
kayle = {"Kayle": (3, []), "Yorick": (3, []), "Olaf": (3, []), "Swain": (1, [])}      # one B.F. Sword among its item holders
ok("four swords aren't for a comp that wants one", sword("Swiftstriker Kayle", kayle) < 3, sword("Swiftstriker Kayle", kayle))
ok("swords suit Viego", sword("Viego Slayer Reroll", viego) > 3, sword("Viego Slayer Reroll", viego))
ok("less when his items are built", sword("Viego Slayer Reroll", {**viego, "Viego": (3, ["BL", "TL", "BB"]), "Yasuo": (3, ["BL", "BG", "TL"])}) < sword("Viego Slayer Reroll", viego))
ok("and when the swords are here", sword("Viego Slayer Reroll", viego, hand={"B": 4}) < sword("Viego Slayer Reroll", viego))
one = lambda n, **kw: rate(kw.pop("comp", "Heartsteel Aphelios Yone"), kw.pop("units", heart), [n, "Group Hug"], **kw)
at = lambda n, **kw: next(x for x in one(n, **kw) if x["name"] == n)
ok("Epic Rolldown is over at level 8", at("Epic Rolldown", level=8)["score"] < at("Epic Rolldown", level=7)["score"] - 1)
ok("gold for later isn't for 20 health", "too late" in at("Hedge Fund", health=20)["why"] and "too late" not in at("Hedge Fund")["why"])
ok("losing 20 health isn't for 45", at("Future Focused", health=45)["score"] < at("Future Focused", health=95)["score"])
ok("rerolls suit a reroll comp", at("Trade Sector", comp="Viego Slayer Reroll", units=viego)["score"] > at("Trade Sector")["score"])
ok("equal ones say so", "about as good" in rate("Heartsteel Aphelios Yone", heart, ["Giant and Mighty", "Group Hug"])[0]["why"])
ok("the pick stays while they are close", all(rate("Heartsteel Aphelios Yone", heart, ["Giant and Mighty", "Group Hug"], before=b)[0]["name"] == b for b in ("Giant and Mighty", "Group Hug")))
known = set(json.load(open("/tmp/riot_m9.json"))["augments"]) if os.path.exists("/tmp/riot_m9.json") else None
if known:
    fam = {S.family(n) for n in known}
    ok("every name is one of the game's", not [n for n in NAMES if n not in fam], [n for n in NAMES if n not in fam])
for m in st["meta"]:                              # every augment with every comp, half built: no crash, nothing empty
    units = {u: (1, []) for u in list(m["units"])[:5]}
    for s_, lv, hp in (((2, 1), 4, 100), ((3, 2), 6, 60), ((4, 2), 8, 20), (None, None, None)):
        for x in rate(m["name"], units, NAMES, s_ or (3, 2), lv, hp):
            assert x["why"] and x["why"][0].strip() and ".." not in x["why"] and "None" not in x["why"], x
print(len(bad), "FAILED" if bad else "failed", bad); sys.exit(bool(bad))
