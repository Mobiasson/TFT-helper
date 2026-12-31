"""A buy tip for the comp suggested before doesn't stay after the suggestion changes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tft_helper as T
static = {"champions": {"A": {"cost": 2}, "B": {"cost": 2}}}


class G:
    board_shown = board_next = board_gap = None
    board_flips, seats_try, face_gone, passed = [], (None, 0), (), ()
    def stale(self, now): return False
    def has_place(self, now): return False


def new(comp, buy, shop):
    return {"team": ["A"], "put": [], "out": [], "buy": buy, "field": ["A"], "mine": ["A"], "rest": [], "purse": 9, "dark": 1, "held": True,
            "exact": False, "given": [comp, False, 0, []]}


g, tip = G(), [{"id": "B", "n": 1, "why": "a key champion for your comp"}]
shop = (("B", None, None, None, None), 5, (3, 3))
T.steady_board(g, new("first", tip, shop), 100, shop, static)
assert T.steady_board(g, new("first", [], shop), 101, shop, static)["buy"] == tip, "same comp: the tip stays"
got = T.steady_board(g, new("second", [], shop), 102, shop, static)["buy"]
assert got == [], got
print("comp switch ok")
