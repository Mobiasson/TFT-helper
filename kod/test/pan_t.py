"""The Frying Pan: which emblem to make, from a component nobody needs, and who gets it."""
import os, sys
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collections import Counter
import tft_helper as T

S = T.load_static()
ch = S["champions"]
assert all(v in S["traits"] for v in T.PAN.values()), [v for v in T.PAN.values() if v not in S["traits"]]
parts = {c["name"]: k for k, c in S["components"].items()}
assert set(T.PAN) == set(parts), set(T.PAN) ^ set(parts)
guards = [k for k, c in ch.items() if "Bodyguard" in c["traits"]]
others = [k for k, c in ch.items() if not set(c["traits"]) & set(T.PAN.values())][:3]
assert guards and others
step = next(x for x in S["traits"]["Bodyguard"] if x > 1)
body = lambda u, carry=False, items=(): {"id": u, "count": 1, "carry": carry, "tank": False, "items": list(items)}
board = [body(u) for u in guards[:step - 1]] + [body(others[0], carry=True), body(others[1])]
vest = Counter({parts["Chain Vest"]: 1})
tip = lambda b=board, goal=None, spare=vest: T.tool_tips(S, ["xFrying Pan"], b, goal, spare, False)
got = tip()
assert got and got[0][0] == f"Build Bodyguard Emblem on {ch[others[1]]['name']}", got          # not on the carry
assert "Chain Vest" in got[0][1] and str(step) in got[0][1], got
assert not tip(spare=Counter()), "a component somebody needs is not used"
assert not tip(board[1:]), "no step finished, no tip"
assert not tip([dict(b, items=["BB"] * 3) if b["id"] == others[1] else b for b in board]), "three items are the most"
assert not tip(goal={"units": [{"id": u} for u in guards]}), "only on somebody of the comp"
print("PAN OK", got)
