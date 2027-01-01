"""The strongest board I can play right now with the champions I have.

Pro sheets show finished boards; a real game rarely gets there. So every board
of my champions is weighed by what 12,000 ranked games of 78 pros say (pros.py):
  VALUE  how much a champion with these stars is worth. Follows how much each
         helped the place: stars matter far more than cost, a 2-star 1-cost is
         worth more than a 1-star 4- or 5-cost.
  LIFT   which champions pros play together
Trait steps, a front line and who holds the items count on top. Tuned on half
of the pros, checked on the other half: see pros.py.
"""
from collections import Counter
from itertools import combinations

import numpy as np

import augments

VALUE = {1: (1.0, 3.0, 5.0), 2: (1.9, 4.0, 6.5), 3: (2.3, 4.3, 7.0), 4: (2.6, 5.1, 10), 5: (3.2, 6.5, 10),
         7: (5.1, 7.4, 10)}
# What strong players value a champion or a trait more or less than its cost, stars and steps say: fitted
# on 3,830 of their boards on patch 19.2, tested on matches left out (testing/best-board)
ITEM = 2.2            # for each item somebody wears
LIFT = .1             # weight of champions that belong together: next to the traits it hardly says anything more
TRAIT = 1.0, 1.4, 1.9  # per champion counted in a reached trait step: of 2 or 3, of 4 or 5, of 6 and more
ONE = .7              # a step that a single champion reaches
FRONT = 1.0           # for each of the first tanks that is missing
PAY = True            # buy useful champions also when that costs interest. False: only without losing any
SOON, LATER = .8, 1.6 # so much better a newcomer makes my board, the second when he costs interest. From simulated matches
BREAK = 8             # for a board that ends a trait of the comp I locked in. Our own number
OVER = 2              # for each champion too many for an augment, in a team to grow into. Our own number
AIM, AIMED = .35, 1.8  # for a champion of the comp I'm heading for, and of the one I locked in. Our own numbers
AIMS = {2: .6, 3: .8, 4: AIMED}   # the locked comp's by stage, AIMED from stage 5 on: until then strong players put out whoever is strongest
STAY = .2              # hardly anything: 0 placed .49 better than 1.1 in 400 simulated matches. This much against ties

BENCH = 7             # so many on the bench leave room for one more and a spare copy. Our own number


def stars(copies):
    return 3 if copies >= 9 else 2 if copies >= 3 else 1


def worth(champion, copies):
    return VALUE.get(champion["cost"], VALUE[5])[stars(copies) - 1] + champion.get("plus", 0)     # plus: from an augment


def together(static, a, b):
    m = static.get("pros")
    return m["lift"].get(a + "|" + b if a < b else b + "|" + a, m["blank"]) if m else 0.0


def points(static, trait):
    """What n = 0 to 15 champions of a trait add, with the augments I took."""
    at = static["traits"].get(trait, ())
    top = [max((x for x in at if x <= n), default=0) for n in range(16)]
    out = augments.steps(static, trait, [x * TRAIT[(x > 3) + (x > 5)] if x > 1 or at == [1] else ONE * x for x in top])
    e = static.get("extra", {}).get(trait, 0)       # a worn emblem: one more than the champions themselves
    return [out[0], *(out[min(15, n + e)] for n in range(1, 16))] if e else out


def strength(static, team, have, items, goal=(), now=()):
    ch, shared, bands = static["champions"], static.get("sharedTraits", ()), (static.get("taken") or {}).get("bands", 0)
    count, s, tanks = Counter(), 0.0, 0
    for u in team:
        c = ch[u]
        s += worth(c, have.get(u, 1))
        s += ITEM * len(items.get(u, ())) + (static.get("aim", AIM) if u in goal else 0) + (STAY if u in now else 0)
        tanks += c["role"] == "tank"
        count.update(t for t in c["traits"] if t not in shared)
    for t, n in count.items():
        s += points(static, t)[min(n, 15)]
    if bands and sum(min(static["traits"].get(t, (99,))) <= count[t] for t in augments.BANDS) >= 2:
        s += bands
    if len(team) > 1:
        s += LIFT * 2 / (len(team) - 1) * sum(together(static, a, b) for a, b in combinations(team, 2))
    want = 0 if len(team) < 3 else 1 if len(team) < 5 else 2
    return s - FRONT * max(0, want - tanks)


TABLES = []           # what fast() needs of the champions, for the last few versions of them


def tables(static):
    ch, m = static["champions"], static.get("pros")
    for t in TABLES:
        if t[0] is ch and t[1] is m:
            return t[2:]
    ids, shared = sorted(ch), static.get("sharedTraits", ())
    traits = sorted({t for c in ch.values() for t in c["traits"]} - set(shared))
    has = np.array([[t in ch[u]["traits"] for t in traits] for u in ids], float).reshape(len(ids), -1)
    pair = next((t[4] for t in TABLES if t[1] is m and list(t[2]) == ids), None)
    if pair is None:
        pair = np.array([[together(static, a, b) if a != b else 0.0 for b in ids] for a in ids])
    step = np.zeros((len(traits), 16))           # what n champions of a trait add
    for i, t in enumerate(traits):
        step[i] = points(static, t)
    tank = np.array([ch[u]["role"] == "tank" for u in ids], float)
    out = {u: i for i, u in enumerate(ids)}, has, pair, step, tank
    TABLES[:] = TABLES[-5:] + [(ch, m, *out)]
    return out


def fast(static, pool, have, items, goal=(), now=(), extra=None, core=(), most=()):
    """strength() for many teams at once: a function that takes a table with a
    row per team and a column per champion of the pool, 1 for those in it.
    core: [(trait, how many of it the team has to keep)],
    most: [(trait, how many of it an augment allows)]."""
    ch = static["champions"]
    at, has, pair, step, tank = tables(static)
    i = [at[u] for u in pool]
    keep = [(np.array([t in ch[u]["traits"] for u in pool], float), n) for t, n in core]
    over = [(np.array([t in ch[u]["traits"] for u in pool], float), n) for t, n in most]
    has, pair, tank = has[i], pair[np.ix_(i, i)], tank[i]
    more = (static.get("taken") or {}).get("bands", 0)
    bands = [(np.array([t in ch[u]["traits"] for u in pool], float), min(static["traits"].get(t, (99,)))) for t in augments.BANDS] if more else ()
    each = np.array([worth(ch[u], have.get(u, 1)) + ITEM * len(items.get(u, ())) + (static.get("aim", AIM) if u in goal else 0)
                     + (STAY if u in now else 0) + (extra[u] if extra else 0) for u in pool])
    rows = np.arange(has.shape[1])

    def score(teams, size):
        out = teams @ each + step[rows, (teams @ has).astype(int)].sum(1)
        if size > 1:
            out += LIFT / (size - 1) * ((teams @ pair) * teams).sum(1)
        if more:
            out += more * (sum((teams @ t >= n).astype(int) for t, n in bands) >= 2)
        for t, n in keep:
            out -= BREAK * (teams @ t < n)
        for t, n in over:
            out -= OVER * np.maximum(0, teams @ t - n)
        want = 0 if size < 3 else 1 if size < 5 else 2
        return np.round(out - FRONT * np.maximum(0, want - teams @ tank), 9)
    return score


def best(static, have, size, items, goal=(), now=(), core=()):
    """(team, strength) of the best board of this size. have: {champion: copies}"""
    ch = static["champions"]
    def alone_worth(u):
        near = sorted((together(static, u, v) for v in have if v != u), reverse=True)[:max(1, size - 1)]
        return (worth(ch[u], have[u]) + ITEM * len(items.get(u, ())) + (static.get("aim", AIM) if u in goal else 0) + (1 if u in now else 0)
                + sum(t in ch[u]["traits"] for t, _ in core) + LIFT * 2 * sum(near) / max(1, len(near)))
    # more than four too many: leave out the ones that fit worst
    alone = sorted(have, key=lambda u: (-alone_worth(u), u))[:size + 4]
    if len(alone) <= size:
        return set(alone), strength(static, alone, have, items, goal, now)
    ways = list(combinations(range(len(alone)), size))
    teams = np.zeros((len(ways), len(alone)))
    teams[np.arange(len(ways))[:, None], ways] = 1
    team = [alone[i] for i in ways[int(np.argmax(fast(static, alone, have, items, goal, now, core=core)(teams, size)))]]
    return set(team), strength(static, team, have, items, goal, now)


def finish(static, have, size, items, goal=(), rivals=(), score=False, pull=1.0, late=1.0, keep=None):
    """The team to grow into from the champions I have now, not a fixed list:
    start with my best ones and add or swap whoever makes it stronger. Missing
    champions cost something, contested ones more. rivals: {champion: others}.
    late: how much more a missing champion costs as the game goes on.
    keep: the carry of a comp. Then it stays that comp: only its own champions
    and mine are weighed, and mine stand in for the ones that are missing."""
    ch, rivals = static["champions"], dict(rivals)
    pool = [u for u, c in ch.items() if u in have or (u in goal if keep else not c["unlock"])]
    # everybody counted as 2-star, a 5-cost as he comes
    copies = {u: max(have.get(u, 0), 1 if ch[u]["cost"] >= 5 else 3) for u in pool}
    extra = {u: (0 if u in have else late * {4: -1.8, 5: -2.6}.get(ch[u]["cost"], -1.2)) - .6 * rivals.get(u, 0)
             + (pull if u in goal else 0) for u in pool}

    pool.sort()
    at, score_ = {u: i for i, u in enumerate(pool)}, fast(
        static, pool, copies, items, extra=extra, most=sorted((static.get("taken") or {}).get("most", {}).items()))

    def tried(left):
        """Each champion not on the team added to what is left of it."""
        new = [i for i, u in enumerate(pool) if u not in team]
        teams = np.zeros((len(new), len(pool)))
        teams[:, [at[u] for u in left]] = 1
        teams[range(len(new)), new] = 1
        s = score_(teams, len(left) + 1)
        k = len(s) - 1 - int(np.argmax(s[::-1]))
        return float(s[k]), pool[new[k]]
    if keep:
        size = min(size, len(pool))
        team = sorted(goal, key=lambda u: (u != keep, u not in have, -ch[u]["cost"], u))[:size]
    else:
        team = sorted(best(static, have, min(size, len(have)), items, goal)[0]) if have else []
    while len(team) < size:
        team.append(tried(team)[1])
    teams = np.zeros((1, len(pool)))
    teams[0, [at[u] for u in team]] = 1
    now = float(score_(teams, size)[0])
    for _ in range(size if len(pool) > size else 0):       # swap as long as it helps
        ways = [(*tried(team[:k] + team[k + 1:]), k) for k in range(size) if team[k] != keep]
        value, k, new = max(((v, k, u) for v, u, k in ways), default=(now, 0, None))
        if value < now + .3:
            break
        team[k], now = new, value
    out = sorted(team, key=lambda u: (u not in have, ch[u]["role"] == "tank", -len(items.get(u, ())), -ch[u]["cost"], u))
    # what I have right now counts too: the more of the team stands, and with stars, the better
    return (out, now - sum(pull for u in team if u in goal)
            + sum(worth(ch[u], have[u]) for u in team if u in have)) if score else out


FIT = 4               # a comp's record with pros against what I hold. Best of .8, 2.5 and 4 in simulated games
PULL = 2.5            # how close a team stays to the pro comp it is named after
BOARD = 2           # for every star above 1 and every holder of items among a comp's champions
FAR = 8               # for a comp that is out of reach late. Our own number
NEAR = 4              # a comp I have all champions of, over one I have none of. Times 2 in stage 4, 3 in stage 5. Our own number


def directions(static, have, size, items, comps, rivals=(), stage=2):
    """Every way to go from here, best first. Each is a comp that pros play, in the
    strongest form I can give it: champions I miss are still its goal, unless one I
    own does the job better. A team of my own making is never a goal, because pros'
    results say nothing about it. comps: [(name, units, carry, 0 to 4, is it a reroll,
    points for the augments I took)]."""
    ch, out = static["champions"], []
    no3 = (static.get("taken") or {}).get("no3")
    late = 1 + .25 * max(0, min(3, stage - 2))     # no time left to start over. Our own number, like FIT
    for name, units, carry, value, reroll, *pull in comps:
        team, s = finish(static, have, size, items, units, rivals, True, PULL / late ** 2, late, keep=carry)
        s += FIT * (value - 2) * len(set(units) & set(team)) / len(units)
        s += sum(pull)
        s += NEAR * max(1, stage - 2) * len(set(units) & set(have)) / len(units)
        # what is upgraded or holds items says more about the way to go than a single copy does
        s += BOARD * sum(min(2, stars(have[u]) - 1) + bool(items.get(u)) for u in set(units) & set(have))
        if carry not in have:
            if reroll:
                s -= 2 * late                    # nine copies of somebody I don't have one of
            elif stage >= 4:
                s -= late                        # a carry that hasn't come by now may never
            # From stage 3 on it is late for a comp I have neither the carry nor half my champions for
            if stage >= 3 and len(set(units) & set(have)) * 2 < min(len(have), 8) - 1:
                s -= 2 * late
        # Stand-ins don't make a comp. From stage 4 on it needs its carry or half its own
        # champions, and a reroll its carry at 2 stars. Only worse, not out: something has to be the plan
        own = len(set(units) & set(have))
        if stage >= 4 and (carry not in have and own * 2 < len(units) or own <= 2):
            s -= FAR
        elif stage == 3 and carry not in have and own <= 2:
            s -= FAR
        if stage >= 4 and reroll and have.get(carry, 0) < 3:
            s -= FAR
        if no3 and reroll and have.get(carry, 0) < 9:
            s -= FAR                             # an augment took the 3-stars away
        main = max((u for u in team if u in have and ch[u]["role"] != "tank"),
                   key=lambda u: (len(items.get(u, ())), worth(ch[u], have[u]), u), default=None)
        out.append({"name": name, "comp": name, "team": team, "main": main, "score": round(s, 2)})
    return sorted(out, key=lambda d: (-d["score"], d["name"]))


def steps(static, team):
    """{trait: how many of it count} for a board."""
    shared, has = static.get("sharedTraits", ()), Counter(t for u in team for t in static["champions"][u]["traits"])
    out = {t: max((x for x in static["traits"].get(t, ()) if x <= n), default=0) for t, n in has.items() if t not in shared}
    return {t: n for t, n in out.items() if n > 1 or n and static["traits"][t] == [1]}


def purpose(static, u, team, have, goal, targets):
    """What somebody from outside the comp does on my board: the trait step he makes,
    or whose place he keeps until that one comes."""
    ch = static["champions"]
    full, less = steps(static, team), steps(static, [x for x in team if x != u])
    made = [(n, t) for t, n in full.items() if n > max(1, less.get(t, 0)) and t in ch[u]["traits"]]
    if made:
        return "{} {}".format(*max(made))
    tank = ch[u]["role"] == "tank"
    gone = sorted((x for x in goal if x not in have and (ch[x]["role"] == "tank") == tank), key=lambda x: (x not in targets, -ch[x]["cost"], x))
    return f"{'front line' if tank else 'damage'} until {gone[0]} comes" if gone else "front line" if tank else "damage"


NEARLY = 7              # copies from which the third star is near


def advise(static, field, bench, shop, level, gold, items, goal=(), targets=(), stage=2, losing=False, exact=True, core=(), hold=(), fixed=(), focus=None, three=()):
    """What to play now. field: {champion: copies} on the board, bench: the
    same for the rest. Returns the board to play, who to swap, what is worth
    buying with the reason, who to upgrade and who comes in at the next level.
    core: traits of the locked comp that stay, hold: champions never to sell.
    fixed: champions an augment keeps from being benched or sold."""
    top = (static.get("taken") or {}).get("top", 50)     # gold up to which saving pays, 0 without interest
    locked = static.get("aim") == AIMED
    if locked:
        static = {**static, "aim": AIMS.get(max(2, stage), AIMED)}
    ch, have = static["champions"], {**bench, **field}
    team, base = best(static, have, level, items, goal, field, core)
    # A pair I'm building towards in my comp isn't benched while a single copy from outside it plays
    for u in sorted(u for u in field if u not in team and u in goal and u in targets and have[u] >= 2):
        spare = [w for w in team if w not in goal and have[w] < 2]
        if spare:
            w = min(spare, key=lambda w: (len(items.get(w, ())), ch[w]["cost"], w))
            team = team - {w} | {u}
            base = strength(static, list(team), have, items, goal, field)
    mine = set(team)                             # the best board without buying anybody
    up = sorted((u for u in team if have[u] < 3), key=lambda u: (-have[u], u not in targets, -len(items.get(u, ())),
                                                                 -ch[u]["cost"], u))
    more = best(static, have, level + 1, items, goal, team, core)[0] - team
    out = {"team": sorted(team, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u)),
           "put": sorted(u for u in team if u not in field), "out": sorted(u for u in field if u not in team),
           "buy": [], "up": up[:3], "next": sorted(more, key=lambda u: -ch[u]["cost"])[:1]}
    out["own"] = {k: list(out[k]) for k in ("team", "put", "out")}     # the same, without anybody from the shop
    left, shop = gold if gold is not None else 999, [s for s in shop if s in ch]

    def take(u, why, n=1):
        nonlocal left
        left -= ch[u]["cost"] * n
        out["buy"].append({"id": u, "why": why, "n": n})

    def cheap(u):
        """Worth his price also when that costs a gold of interest: in simulated
        matches it placed 0.4 better than keeping every full 10 gold."""
        return ch[u]["cost"] <= left if PAY else free_of_loss(ch[u]["cost"])

    def free_of_loss(cost):
        """Without losing interest: every full 10 gold gives 1 a round, up to 50.
        While losing, health comes first."""
        return cost <= left and (stage < 2 or losing or left < 10 or left >= top + cost or not top or left % 10 >= cost)

    def calm(cost):
        """The same, also while losing: for what makes no board stronger yet."""
        return cost <= left and (left < 10 or left >= top + cost or not top or left % 10 >= cost)
    ids = list(dict.fromkeys(shop))
    # 1. A star right now is the best thing gold can buy
    for u in sorted(ids, key=lambda u: -ch[u]["cost"]):
        got, n = have.get(u, 0), shop.count(u)
        need = next((k for k in range(1, n + 1) if stars(got + k) > stars(got)), None) if got else None
        if need and ch[u]["cost"] * need <= left and (u in team or u in targets or u in best(
                static, {**have, u: got + need}, level, items, goal, field, core)[0]):
            take(u, f"makes {ch[u]['name']} {stars(got + need)}-star", need)
    # 2. The champions the comp is built around
    taken = {b["id"] for b in out["buy"]}
    for u in ids:
        # A copy that makes no star yet is for the carry, the main tank and whom a reroll comp turns into 3 stars
        other = u in have and focus is not None and u not in focus and u not in three
        if u in have and focus is not None and have[u] >= 3 and u not in three or other and not calm(ch[u]["cost"]):
            continue
        if u in targets and u not in taken and have.get(u, 0) < 9 and cheap(u) and not (ch[u]["cost"] >= 4 and have.get(u, 0) >= 3):
            take(u, f"another {ch[u]['name']} for {stars(have[u]) + 1} stars" if u in have else "a key champion for your comp"
                 + (" and fills your free spot" if len({*have, *(b["id"] for b in out["buy"])}) < level else ""))
    # 3. A second copy of somebody I play
    taken = {b["id"] for b in out["buy"]}
    for u in ids:
        # one copy that makes no star yet of somebody outside the locked comp isn't worth interest
        # with a comp to go for: only its champions and whoever holds items, not everybody who stands there
        if focus is not None and u not in focus and u not in three and not calm(ch[u]["cost"]):
            continue
        if u in team and u not in taken and have[u] < 3 and (not goal or u in goal or u in targets or items.get(u)) and cheap(u):
            take(u, f"another {ch[u]['name']} for 2 stars")
    # One or two copies short of 3 stars: worth it for anybody I play, also outside the comp, when it costs no interest
    for u in ids:
        if u in team and NEARLY <= have.get(u, 0) < 8 and ch[u]["cost"] < 4 and calm(ch[u]["cost"]) and all(b["id"] != u for b in out["buy"]):
            take(u, f"another {ch[u]['name']} for 3 stars")
    # 4. Newcomers: the strongest board counts the shop too, as far as the gold goes.
    # Each has to make the board clearly better, more so when it costs interest
    all_, start = dict(have), base
    for b in out["buy"]:
        all_[b["id"]] = all_.get(b["id"], 0) + b["n"]
    if out["buy"]:
        team, start = best(static, all_, level, items, goal, field, core)
    while exact and len(out["buy"]) < 3:        # without knowing my board, nobody can be stronger
        options, near = [], [u for u in ids if u not in all_ and ch[u]["cost"] <= left]
        ways = [(u,) for u in near]
        if len(out["buy"]) < 2:                 # two that belong together count as one step
            ways += [w for w in combinations(near, 2) if ch[w[0]]["cost"] + ch[w[1]]["cost"] <= left]
        for w in ways:
            new, s = best(static, {**all_, **dict.fromkeys(w, 1)}, level, items, goal, field, core)
            if not set(w) <= new:
                continue
            # Whom he replaces is somebody on my board, not one from the bench I could play instead
            gone = sorted((x for x in field if x not in new), key=lambda x: (x in mine, worth(ch[x], have[x]), x))
            spots, cost = level - len(team), sum(ch[u]["cost"] for u in w)
            free = spots >= len(w)
            need = len(w) * (SOON if free_of_loss(cost) else LATER if PAY else 4.5)
            # Under a lock, from stage 3 on, somebody outside the comp is only for a spot nobody of mine can fill
            filler = locked and stage >= 3 and not set(w) & set(goal) and (not free or len(all_) >= level)
            if not filler and (free or s - start > need):
                sits = sorted(mine - set(field) - new, key=lambda x: (worth(ch[x], have[x]), x))
                if free and len(mine) >= level and sits:     # somebody on the bench could take the spot
                    gone, free = sits, False
                options.append(((s - start) / len(w), w, new, free, gone, s))
        # Two only when they are more worth together than the best of them alone
        alone = max((o[0] for o in options if len(o[1]) == 1), default=0)
        options = [o for o in options if len(o[1]) == 1 or o[0] > alone + .3 or o[3] and o[0] > alone - 1e-9]
        if not options:
            break
        gain, w, team, free, gone, start = max(options, key=lambda o: (o[0], o[1]))
        for i, u in enumerate(w):
            who = gone[min(i, len(gone) - 1)] if gone else None
            job = purpose(static, u, team, {**have, **dict.fromkeys(w, 1)}, goal, targets) if goal and u not in goal and u not in targets else ""
            take(u, "fills your free spot" + (f": {job}" if job else "") if free or not gone else
                 f"{'clearly ' if gain > LATER else ''}stronger than {ch[who]['name']}"
                 + (f" together with {ch[w[1 - i]]['name']}" if len(w) > 1 else "")
                 + (f": {job}" if job else ""))
            all_[u] = 1
    # 5. Whom the locked comp still lacks, when he costs no interest and the bench has room:
    # he makes no board stronger today, but the shop may not show him again
    if locked:
        for u in sorted((u for u in ids if u in goal and u not in all_), key=lambda u: -ch[u]["cost"]):
            if len(out["buy"]) < 3 and calm(ch[u]["cost"]) and len(all_) < level + BENCH:
                take(u, "part of your comp and still missing. It waits on your bench for later")
                all_[u] = 1
    # Nobody is bought to be replaced in the same breath, unless that makes a star
    out["buy"] = [b for b in out["buy"] if b["id"] in team or b["why"].startswith("makes") or b["id"] in targets
                  or b["id"] in goal][:3]
    team = {u for u in team if u in have or any(b["id"] == u for b in out["buy"])}
    # No more of them fill a free spot than there are
    spots = level - len(field)
    for b in out["buy"]:
        if "free spot" in b["why"]:
            spots -= 1
            if spots < 0:
                b["why"] = b["why"].replace(" and fills your free spot", "").replace("fills your free spot", "adds to your board")
    out["team"] = sorted(team, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u))
    out["put"] = sorted(u for u in team if u not in field and u in have)
    out["out"] = sorted(u for u in field if u not in team)
    # A board that needs somebody from the shop comes after buying him: until then only
    # the swap I can make with my own, as long as nobody of it goes out again
    if any(u not in have for u in team):
        put, gone = sorted(mine - set(field)), sorted(set(field) - mine)
        ok = set(put) <= team and not set(gone) & team and (len(gone) <= len(put))
        out["put"], out["out"] = (put, gone) if ok else ([], [])
    # A finished 2-star doesn't make way for a 1-star that costs no more, for a trait or two
    down = [u for u in out["out"] if out["put"] and all(stars(have[p]) < stars(have[u]) and ch[p]["cost"] <= ch[u]["cost"] for p in out["put"])]
    if down and len(field) >= level and all(b["id"] in have for b in out["buy"]):
        kept = all(sum(t in ch[u]["traits"] for u in field) >= n for t, n in core)
        if kept and strength(static, team, have, items, goal, field) - strength(static, field, have, items, goal, field) < LATER:
            out["put"], out["out"], team = [], [], set(field)
            out["team"] = sorted(team, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u))
    strange = {u for u in out["put"] if u not in goal and u not in targets} if goal and stage >= 3 else set()
    if strange and len(field) >= level and all(b["id"] in have for b in out["buy"]):
        kept = all(sum(t in ch[u]["traits"] for u in field) >= n for t, n in core)
        if kept and strength(static, team, have, items, goal, field) - strength(static, field, have, items, goal, field) \
                < SOON:
            out["put"], out["out"], team = [], [], set(field)
            out["team"] = sorted(team, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u))
    # Never two opposite tips about the same champion: buying him and taking him out,
    # or taking him out and playing him again at the next level
    clash = {b["id"] for b in out["buy"]} & set(out["out"])
    if any(u in targets or u in goal for u in clash):
        out["put"], out["out"], team = [], [], set(field)
        out["buy"] = [b for b in out["buy"] if b["id"] in field or b["why"].startswith(("makes", "another", "a key"))]
        out["team"] = sorted(team, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u))
    elif clash:
        left += sum(ch[b["id"]]["cost"] * b["n"] for b in out["buy"] if b["id"] in clash)
        out["buy"] = [b for b in out["buy"] if b["id"] not in clash]
    if fixed and set(out["out"]) & set(fixed):
        out["put"], out["out"], out["team"] = [], [], sorted(field, key=lambda u: (ch[u]["role"] != "tank", ch[u]["cost"], u))
        team = set(field)
        out["buy"] = [b for b in out["buy"] if "stronger than" not in b["why"]]
    out["for"] = {u: purpose(static, u, team, have, goal, targets) for u in out["put"] if goal and u not in goal and u not in targets}
    out["next"] = sorted((u for u in more if u not in field and u not in team), key=lambda u: -ch[u]["cost"])[:1]
    # Selling. A 1-star gives all its gold back. First what I have no use for, then
    # single copies on the way to a star, and those only when that reaches the next interest step
    hold = set(hold) | {b["id"] for b in out["buy"]}
    # nor whom my trait augment or emblem is about, or a high trait step stands or falls with
    t = static.get("taken") or {}
    kin = {x for x, v in t.get("trait", {}).items() if v > 1} | set(t.get("member", ())) | set(t.get("emblem", ()))
    for x, at in static["traits"].items():
        of = [u for u in have if x in ch[u]["traits"]]
        n = len(of) + static.get("extra", {}).get(x, 0)
        if x in kin or n >= 5 and n in at:
            hold |= set(of)
    aim = set(goal) | set(targets) | set(more) | hold
    lots, none = [], []
    for u in have:
        n, cost = have[u], ch[u]["cost"]
        if u in fixed:
            continue
        if u not in team and u not in field and not items.get(u):
            if u not in aim and u not in hold and not (n in (2, 5, 8) and (stage <= 3 or len(have) - len(field) <= 6)) and (n < 3 or len(have) - len(field) > 6):
                # a finished 2-star is worth more than an interest step, unless the bench is full
                none.append((u, n, cost * n - (n >= 3 and cost > 1)))
            elif u not in targets and u not in goal and u not in hold and n < 3 and cost < 4:    # never one of the comp itself, nor one that is hard to find again
                lots.append((u, n, cost * n))
        elif u not in targets and u not in goal and u not in hold and cost < 4 and n % 3 and n > (3 if n > 3 else 1) and n < NEARLY and not items.get(u):
            lots.append((u, n % 3 if n > 3 else n - 1, cost * (n % 3 if n > 3 else n - 1)))   # spare copies of somebody I play
    none.sort(key=lambda x: (x[2], x[0]))
    need = 10 - left % 10 if gold is not None and left < top else 0
    pick, why = none, "clear"
    if need:
        # the least gold that reaches the step, rather from what has no use at all
        for pool_, most in ((none, 10), (none + lots, 4)):
            ways = [w for k in (1, 2, 3) for w in combinations(pool_[:9], k) if sum(x[2] for x in w) >= need]
            if ways and need <= most:
                pick, why = min(ways, key=lambda w: (sum(x in lots for x in w), sum(x[2] for x in w), len(w))), "interest"
                break
    out["sell"] = [{"id": u, "n": n, "all": have[u] == n} for u, n, _ in list(pick)[:3]]
    out["gold"], out["sell_why"], out["left"] = sum(x[2] for x in list(pick)[:3]), why, left if gold is not None else None
    # All I could sell at once, for the list in the window
    out["spare"] = [{"id": u, "n": n, "gold": g} for u, n, g in none]
    # What the new board gains and loses, and what came closest to a better one
    old, new = steps(static, field), steps(static, team)
    out["gain"] = sorted([t, n] for t, n in new.items() if n > old.get(t, 0))
    out["lose"] = sorted([t, n] for t, n in old.items() if n > new.get(t, 0))
    others = [u for u in dict.fromkeys([*have, *shop]) if u not in team]
    out["weighed"], out["near"] = [sum(u in have for u in others), sum(u not in have for u in others)], None
    if others and team == set(field):
        all_ = {**dict.fromkeys(others, 1), **have}
        now_ = strength(static, team, all_, items, goal, field)
        near = max(((strength(static, [*team - {x}, u], all_, items, goal, field) - now_, u, x) for u in others for x in team),
                   default=None)
        out["near"] = near and [near[1], near[2]]
    # Still an empty spot: a second copy adds no trait, but it does fight
    twice = [u for u in team if have.get(u) in (2, 4, 5, 7, 8)]
    if len(field) + len(out["put"]) < level and not any(b["id"] not in have for b in out["buy"]):
        out["twin"] = max(twice, key=lambda u: (ch[u]["cost"], u), default=None)
    return out
