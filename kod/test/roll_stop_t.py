"""A roll once begun has one number: down to it, then stop. And copies are bought for the carry and tank only."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coach, lineup, tft_helper as T
T.CACHE = "/tmp/none19.json"; T.fetch_riot = lambda: {"img": {}, "augments": {}}
st = T.load_static(); ch = st["champions"]
C = {c["name"]: c for c in T.rank_comps(st, {}, [])}
comp = C["Heartsteel Aphelios Yone"]; plan = st["plans"][comp["name"]]
owned = {"Yone": 1, "Leona": 1, "Alune": 2, "Sett": 2, "Kayn": 3}
def tips(gold, rolling):
    return [s["do"] for s in coach.coach(ch, comp, plan, owned, list(owned), [], (4, 3), 8, (0, 68), gold, 75, streak=-1, rolling=rolling)["steps"]]
for gold in range(50, 29, -1):
    got = tips(gold, gold < 50)
    assert not any(t.startswith("Save to") or t.startswith("Stay at") for t in got), (gold, got)
    assert any(t.startswith("Roll down to 30") or t == "Stop rolling" or gold < 36 and t.startswith("Save for level") for t in got), (gold, got)
    assert gold < 36 or "Roll down to 30 gold" in got, (gold, got)
focus, three = T.buy_focus(st, comp, {})
assert "Yone" in focus and "Ezreal" not in focus and "Kayn" not in focus and not three, (focus, three)
def buys(have, shop, focus, three=()):
    return [b["id"] for b in lineup.advise(st, dict(have), {}, shop, 8, 50, {}, [u["id"] for u in comp["units"]],
                                           list(have), 4, False, True, focus=focus, three=three)["buy"]]
have = {"Yone": 3, "Leona": 1, "Kayn": 3, "Ezreal": 1, "K'Sante": 3, "Alune": 1, "Sett": 1, "Aphelios": 3}
got = buys(have, ["Kayn", "K'Sante", "Ezreal", "Sett", "Yone"], set(focus))
assert not set(got) - set(focus), got
assert "Kayn" in buys(have, ["Kayn"], set(focus), {"Kayn"})
print("ROLL STOP OK")

# Through the window: the number holds while he rolls, then it says stop, and stays stopped
g = type("G", (), {"gold_tip": None})()
def said(do, gold, t, key=((4, 3), 8), stars=()):
    steps = [{"do": do, "why": ""}]
    T.hold_gold(g, steps, key, stars, gold, t)
    return steps[0]["do"]
assert said("Roll down to 30 gold", 50, 0) == "Roll down to 30 gold"
assert said("Save to 40 gold, then roll", 39, 5) == "Roll down to 30 gold"
assert said("Save for level 9", 33, 9) == "Roll down to 30 gold"
assert said("Save to 40 gold, then roll", 31, 12) == "Stop rolling"
assert said("Roll down to 30 gold", 46, 20) == "Stop rolling"
assert said("Roll all your gold", 46, 25) == "Roll all your gold"
assert said("Save for level 9", 48, 0, ((4, 6), 8)) == "Save for level 9"
assert said("Roll down to 30 gold", 48, 26, ((4, 6), 8)) == "Save for level 9"
assert said("Roll down to 30 gold", 60, 27, ((5, 1), 8)) == "Roll down to 30 gold"
assert said("Save for level 9", 45, 30, ((5, 1), 8), (("Sett", 2),)) == "Stop rolling"
assert said("Save to 50 gold", 44, 0, ((4, 2), 8)) == "Save to 50 gold"
assert said("Save to 40 gold", 38, 1, ((4, 2), 8)) == "Save to 50 gold"
print("HOLD OK")

# "Level to" is good for any comp: another suggested one doesn't take it back
class Held:
    gold_tip = None
held, level, stay = Held(), {"do": "Level to 8", "why": "you keep 30"}, {"do": "Stay at 50 gold", "why": ""}
T.hold_gold(held, [level], ((5, 2), 7), (), 50, 0, 55, (20, 40), comp="A")
for sec in range(1, 40):
    now_steps = [dict(stay)]
    T.hold_gold(held, now_steps, ((5, 2), 7), (), 50, sec, 55, (20, 40), comp="B")
assert now_steps[0]["do"] == "Level to 8", now_steps
print("LEVEL STAYS OK")
