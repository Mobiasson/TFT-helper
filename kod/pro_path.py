"""Which comp did strong players end up in from a position like this one? 591 pro boards, naive Bayes.
logp((3, 2), owned, board, parts, items) -> {comp name: log probability, summing to 1}
  owned  {champion name: copies, a 2-star counts 3}
  board  names of the champions on the board
  parts  Counter of component letters as in COMPONENTS, loose and worn
  items  finished item keys as in ITEMS, worn or loose
Uses the latest measured round not after `at` (2-1 before that)."""
import json, math, os
with open(os.path.join(os.path.dirname(__file__), "pro_path.json"), encoding="utf-8") as fh:
    DATA = json.load(fh)
AT = sorted(tuple(map(int, k.split("-"))) for k in DATA)


def logp(at, owned, board=(), parts=(), items=()):
    d = DATA["%d-%d" % max((a for a in AT if a <= tuple(at)), default=AT[0])]
    n, c = d["n"], d["c"]
    parts = dict(parts)
    x = ({"u:" + u for u, k in owned.items() if k} | {"2:" + u for u, k in owned.items() if k >= 3}
         | {"b:" + u for u in board} | {"i:" + p for p, k in parts.items() if k}
         | {"i2:" + p for p, k in parts.items() if k >= 2} | {"d:" + i for i in items})
    total = sum(n.values())
    base = {f: sum(c[k].get(f, 0) for k in n) / total for f in x}
    s = {k: math.log((n[k] + .5) / (total + .5 * len(n)))
         + sum(math.log((c[k].get(f, 0) + 4 * base[f]) / (n[k] + 4)) for f in x if base[f]) for k in n}
    top = max(s.values())
    z = top + math.log(sum(math.exp(v - top) for v in s.values()))
    return {k: v - z for k, v in s.items()}
