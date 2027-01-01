"""Current play: what to do this round.

The thinking is what strong players agree on, not one player's moves:
  Play the strongest board you have now; the final comp comes later.
      (tft.ninja's stage guide, Robinsongz' handbook, Setsuko's profile on esports.gg)
  Losing in a row costs more health every stage. A weak board in stage 3 rolls for
      2-stars instead of collecting interest. (TFT Academy: level 6 and roll for
      2-stars; BunnyMuffins: level 6 on 3-2 and roll to stabilize)
  Interest only while the board survives. Saving is right when health is fine and
      nobody else is rolling. (elbroc's scouting guide)
Timings per comp:
  TFT Academy (Dishsoap, twice world champion, and Frodan)  the plan per stage
  Many players' games         which level a comp rerolls on or pushes to (meta.TIMING)
  VoidS1n (listed as top 10 Challenger every set)  level 4 on 2-1 only with two of
      three: strong augment, 2-star, slammable item; level 6 on 3-1 on a 5-win streak;
      level in stage 3 with 30 gold; level 8 and roll with over 35 gold left; go on 4-1
      if two others want your units; no level 9 with a weak board at 75 health or less
My own numbers, not a pro's: how many losses left make a losing streak urgent and how much gold to
keep then (LOSING, KEEP), and "low health", which is plain arithmetic."""
import math
import re
from collections import Counter
LOSING = 3            # losses in a row worth naming in a tip
HEALTHY = 50          # above this the planned roll of a reroll comp keeps more gold
STEADY = 70           # above this a reroll comp in stage 4 still keeps 50 gold
RACE = 20             # gold left after a level that is taken early because somebody else wants my carry
KEEP = 30             # gold left after that roll; 20 at 50 health or less
NEAR = 2              # gold a level that is due may leave too little of,
                      # or as much as brings the same interest: a round on a weaker board costs more
DANGER = 40           # from stage 4 on, losing with less health than this: pros on level 8 end such rounds with 10 gold
HOARD = 40            # gold that is too much to sit on while losing
SLIDING = 60          # up to this health three losses in a row in stage 4 mean: level now. Our own number
RESCUE = 30           # gold left when a weak board on level 7 can't wait for level 8. 0: never
AUGMENT_ROUNDS = [(2, 1), (3, 2), (4, 2)]
CURVES = {
    "reroll1": [((3, 1), 4), ((3, 2), 5), ((4, 2), 6), ((4, 5), 7), ((5, 2), 8)],
    "reroll2": [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((4, 5), 7), ((5, 2), 8)],
    "reroll3": [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((5, 2), 8)],
    "fast8": [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 5), 9)],
    "fast9": [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 1), 9)],
}
ROLL_LEVEL = {"reroll1": 5, "reroll2": 6, "reroll3": 7, "fast8": 8, "fast9": 9}
# the one roll-down a reroll comp does for its 2-stars: this round or the next
STABILIZE = {"reroll2": (3, 2), "reroll3": (4, 1)}
# health a lost fight costs on average: 3,700 fights of top players
LOSS = {3: 10, 4: 12, 5: 14, 6: 17, 7: 20}
HARD = 1.25                          # a hard loss costs that much more: with less health left the next one can be the last
ENV = __import__("os").environ.get
POOR = float(ENV("POOR", ".35"))     # with less chance than this to find anybody, gold does more elsewhere. Our own number
CREEPS, EARLY = ENV("CREEPS", "1") == "1", ENV("EARLY", "1") == "1"
SLOW = ENV("SLOW", "1") == "1"
XP_NEEDED = {2: 2, 3: 6, 4: 10, 5: 20, 6: 36, 7: 60, 8: 68}

# Set 19 shop odds in percent: level -> chance per champion cost
ODDS = {1: (100, 0, 0, 0, 0), 2: (100, 0, 0, 0, 0), 3: (75, 25, 0, 0, 0), 4: (55, 30, 15, 0, 0),
        5: (45, 33, 20, 2, 0), 6: (30, 40, 25, 5, 0), 7: (16, 30, 43, 10, 1),
        8: (15, 20, 32, 30, 3), 9: (10, 17, 25, 33, 15), 10: (5, 10, 20, 40, 25)}
COPIES = {1: 30, 2: 25, 3: 18, 4: 10, 5: 9}      # of each champion in the pool all eight share


def chance(champions, level, gold, wants, owned, gone=None):
    """How likely it is to find what I roll for: ({champion: chance}, chance of at least one).
    wants: {champion: copies I still need}. gone: copies others are known to have. A
    champion to unlock isn't in the shop before, so he only counts once I own one."""
    out, none = {}, 1.0
    pool = Counter(c["cost"] for u, c in champions.items() if not c.get("unlock") or owned.get(u))
    for u, k in wants.items():
        cost = champions[u]["cost"]
        if k < 1 or cost not in COPIES or champions[u].get("unlock") and not owned.get(u):
            continue
        cards = 5 * max(0, int((gold - cost * k) // 2))
        left = COPIES[cost] - owned.get(u, 0) - (gone or {}).get(u, 0)
        if left < k:
            out[u] = 0.0
            continue
        p = ODDS[min(max(level, 1), 10)][cost - 1] / 100 * left / (COPIES[cost] * max(1, pool[cost]))
        miss = sum(math.comb(cards, i) * p ** i * (1 - p) ** (cards - i) for i in range(min(k, cards + 1)))
        out[u] = 1 - miss
        none *= miss
    return out, 1 - none


def names(ids, limit=3):
    ids = list(ids)[:limit]
    if not ids:
        return "your carry"
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def after(rnd):
    s, r = rnd
    return (s, r + 1) if r < (4 if s == 1 else 7) else (s + 1, 1)


def show(rnd):
    return f"{rnd[0]}-{rnd[1]}"


def next_units(champions, comp, boards, level, field, owned, shop):
    """Who to play next at this level, best first: the pro board for the level
    (or the next one up), champions I already have before ones to find."""
    team = [u["id"] for u in comp["units"]]
    if boards:
        at = min((lv for lv in boards if lv >= level), default=max(boards))
        near = max(boards[at], key=lambda b: sum(u in owned for u in b))
        if sum(u in field for u in near) * 2 >= len(field):    # else stick to the final comp
            team = near
    active = {t for u in field for t in champions[u]["traits"]}
    bench = [u for u in owned if u not in field]
    missing = [u for u in team if u not in field]
    rest = [u for u in bench if u not in missing and active & set(champions[u]["traits"])]
    top = 9 if level >= 9 else 5 if level >= 7 else 4 if level >= 5 else 3        # what the shop can offer at all
    find = [u for u in missing if u not in bench and champions[u]["cost"] <= top]
    return ([u for u in missing if u in bench] + rest,
            sorted(find, key=lambda u: (u not in shop, champions[u]["cost"])))


def from_bench(ready):
    """Whom to put on the free spot, and why: by name whenever I know one."""
    if ready.get("who") or not ready.get("again"):
        return f"Put {ready.get('who') or 'somebody from your bench'} on the board", "You have a free spot, and anybody beats an empty one"
    return f"Put your spare {ready['again']} on the board", "It adds no trait, but any champion beats an empty spot"


def sitting(champions, ready, owned):
    """Who of mine could take a free spot without a swap: whom the best board puts in, whom I
    know on the bench, and else the strongest of those who don't play. None: nobody."""
    own = ready.get("own") or {}
    if own.get("put") and not own.get("out"):
        return own["put"][0]
    return ready.get("who") or max(ready.get("rest") or (), key=lambda u: (champions[u]["cost"] * 1.8 ** min(2, owned.get(u, 1) // 3), u), default=None)


def coach(champions, comp, plan, owned, board, shop, rnd, level, xp, gold, health,
          ready=None, field=None, boards=None, augment=None, take=None, craft=(), halves=(), move=None, tools=(), scout="", streak=None, loose=0, rivals=None, taken=None, rolling=False, held=None, other=None, locked=True):
    """Returns the round, the steps to take now and what is coming up. rolling: I told him to roll this round
    already. locked: he chose the comp himself. Else nobody of it is named before he owns him."""
    steps, ahead = [], []
    sell = None
    top, taken = (taken or {}).get("top", 50), taken or {}      # gold up to which saving pays
    wanted = rivals or {}                        # champion -> how many others have it
    gone = held or {}                            # champion -> copies others have at least
    style, targets = plan["style"], plan["roll"]
    mine_ = lambda u: locked or owned.get(u)
    short = [u for u in targets if owned.get(u, 0) < 9 and mine_(u)]       # nobody is rolled for who is 3-star already
    own = plan.get("curve") or []
    curve = [e for e in CURVES[style] if not own or e[1] < own[0][1] and e[0] < own[0][0]] + own if own else CURVES[style]
    reroll, roll_at = style.startswith("reroll"), plan.get("roll_level") or ROLL_LEVEL[style]
    units = [u["id"] for u in comp["units"]]

    def add(do, why=""):
        steps.append({"do": do, "why": why})

    def within(ids):
        """Those of ids that 40 gold may well find at this level: a roll isn't for the others."""
        found, _ = chance(champions, level, 40, {u: 3 - owned.get(u, 0) if owned.get(u, 0) < 3 else 1 for u in ids if u in champions}, owned, gone)
        return [u for u in ids if found.get(u, 0) >= .1] or list(ids)

    def reason(ids):
        """Why these come in: part of the comp, or what an outsider does there for now."""
        for_ = (ready or {}).get("for") or {}
        own = [u for u in ids if u not in for_ and u in units]
        said = [f"{names(own)} {'is' if len(own) == 1 else 'are'} part of your comp"] if own else []
        same = {}
        for u in ids:
            if u in for_:
                same.setdefault(for_[u], []).append(u)
        return ". ".join(said + [f"{names(us)}: {w}" for w, us in same.items()]) or "That board is stronger right now"

    carousel = None
    if rnd and take and rnd[1] in (3, 4) and rnd[0] >= 2:
        # This late the carousel has finished items
        do, why = take["component"] or take["item"], take.get("why") or (
            f"For {take['item']} on {take['unit']}" if take["component"] else f"A finished item for {take['unit']}")
        # The second choice stands in the first line: a long reason is cut off, and by then the first may be gone
        other = take.get("else") or []
        if other:
            do += f", else {other[0]}"
        if other[1:]:
            why += f". Both gone: {other[1]}"
        carousel = (f"Take {do}" if rnd[1] == 4 else f"Next carousel: {do}", why)
        if rnd[1] == 4:                          # happening now, so it goes first
            add(*carousel)
    if augment:
        # One pick, and nothing else: the cards cover the shop and the gold
        steps, why = [], augment[0]["why"]
        add(f"Pick {augment[0]['name']}", why[0].upper() + why[1:])
        if augment[0].get("from") == "anvil" and len(augment) > 1 and augment[0]["score"] - augment[1]["score"] < .4 and augment[1]["score"] > 1:
            steps[0]["why"] += f". {augment[1]['name']} is as good"
        return {"round": show(rnd) if rnd else "", "gold": None, "level": level, "health": health,
                "steps": steps, "ahead": [], "pro": "", "source": ""}

    # -- shop: comp champions first, early on also upgrades for the board
    left, buy, offered = gold if gold is not None else 999, [], shop
    if level and boards:                         # also what the pro board plays at this level
        # - but only when I'm already playing most of it. An early board that has
        # little to do with mine would mean starting over.
        mine = field if field is not None else set(board)
        at = min((lv for lv in boards if lv >= level), default=max(boards))
        near = max(boards[at], key=lambda b: sum(x in mine for x in b))
        if sum(x in mine for x in near) * 2 >= len(mine) > 0:
            units = units + [u for u in near if u not in units]
    empty = False                                # a spot nobody can fill right now
    if ready:
        spots, put, out = taken.get("room", level) - len(ready["field"]), ready["put"], ready["out"]
        if rnd and rnd[0] >= 2 and ready["exact"]:
            if put and spots > 0 and not out:
                add(f"Put {names(put)} on the board", "You have a free spot")
            elif put:
                add(f"Swap in {names(put)}", f"Take out {names(out)}. {reason(put)}")
            elif spots > 0 and ready.get("quiet") == "bench" and not any("free spot" in b["why"] for b in ready["buy"]):
                add(*from_bench(ready))
            elif spots > 0 and not ready.get("quiet") and not any("free spot" in b["why"] for b in ready["buy"]):
                sits = sitting(champions, ready, owned)
                empty = not sits
                if sits:
                    add(f"Put {sits} on the board", "You have a free spot, and anybody beats an empty one")
                elif ready.get("twin"):
                    add(f"Put your spare {ready['twin']} on the board", "It adds no trait, but any champion beats an empty spot")
                else:
                    add("Fill your free spot", "Buy the cheapest champion you can. Any beats an empty spot")
        elif rnd and rnd[0] >= 2 and ready.get("dark") == 1 and put and out:
            add(f"Swap in {names(put)}", f"Take out {names(out)}. {reason(put)}")
        elif rnd and rnd[0] >= 2 and ready.get("open") and not any("free spot" in b["why"] for b in ready["buy"]):
            if ready.get("sits"):
                add(*from_bench(ready))
            elif ready.get("twin"):
                add(f"Put your spare {ready['twin']} on the board", "It adds no trait, but any champion beats an empty spot")
            else:
                empty = True
                add("Fill your free spot", "Buy the cheapest champion you can. Any beats an empty spot")
        for x in ready["buy"]:
            left -= champions[x["id"]]["cost"] * x["n"]
        if ready["buy"]:
            pair = [re.fullmatch(r"(?:clearly )?stronger than (.+) together with (.+?)(?:: (.+))?", b["why"]) for b in ready["buy"]]
            if len(pair) == 2 and all(pair) and all(m[2] == b["id"] for m, b in zip(pair, reversed(ready["buy"]))):
                gives = list(dict.fromkeys(m[3] for m in pair if m[3]))
                why = [f"together stronger than {names(dict.fromkeys(m[1] for m in pair))}" + (f": {' and '.join(gives)}" if gives else "")]
            else:
                why = [f"{b['id']}: {b['why']}" if len(ready["buy"]) > 1 else b["why"] for b in ready["buy"]]
            if gold is not None and rnd and rnd[0] >= 2:
                less = min(5, gold // 10) - min(5, max(0, left) // 10)
                if less > 0:                     # so that it doesn't look like a mistake
                    only = all(b["why"].startswith(("another", "part of")) for b in ready["buy"])
                    why.append(f"costs {less} interest, but " + ("brings the next star closer" if only else "a stronger board is worth it"))
            later = bool(ready.get("team")) and not any(b["id"] in ready["team"] for b in ready["buy"])     # none of them plays now
            add(f"Buy {names([b['id'] for b in ready['buy']])}" + (" for later" if later else ""), ". ".join(w[0].upper() + w[1:] for w in why))
            buy = [b["id"] for b in ready["buy"]]
        offered, shop = shop, []                 # said all there is to say about it
        # Sell when the gold does something now: more interest, or the bench is full
        if ready.get("sell") and rnd and rnd[0] >= 2 and ready["exact"]:
            extra, rest = ready["gold"], ready["left"]
            spare_ = next((m[1] for s in steps if (m := re.match(r"Put your spare (.+) on the board", s["do"]))), None)
            extra -= sum(champions[x["id"]]["cost"] * x["n"] for x in ready["sell"] if x["id"] == spare_)
            ready = {**ready, "gold": extra, "sell": [x for x in ready["sell"] if x["id"] != spare_]}     # not both play him and sell him
        if ready.get("sell") and rnd and rnd[0] >= 2 and ready["exact"]:
            who = names([(f"{x['n']} " if x["n"] > 1 else "") + ("" if x["all"] else "spare ") + x["id"] for x in ready["sell"]])
            if ready["sell_why"] == "interest" and top:
                sell = f"Sell {who}", (f"{rest} + {extra} gold is {rest + extra}, so interest goes up to {min(top // 10, (rest + extra) // 10)} gold a round. "
                                       "Your best board doesn't need " + ("them" if len(ready["sell"]) > 1 or ready["sell"][0]["n"] > 1 else "it"))
            elif rnd[0] >= 4 or sum(owned[u] for u in owned if u not in ready["field"]) >= 6:
                sell = f"Sell {who}", f"Not on your best board and not needed for your comp. Gives {extra} gold"
    elif field is not None and level and rnd and rnd[0] >= 2 and len(field) < level:
        have, find = next_units(champions, comp, boards, level, field, owned, shop)
        if have:
            add(f"Put {names(have[:level - len(field)])} on the board", "You have a free spot")
        elif find and find[0] in shop and champions[find[0]]["cost"] <= left:
            left -= champions[find[0]]["cost"]
            add(f"Buy {find[0]} and play it", "You have a free spot")
            shop = [s for s in shop if s != find[0]]
        elif find:
            empty = True
            add("Fill your free spot", "Buy the cheapest champion you can. Anyone beats an empty spot")
        else:
            add("Fill your free spot", "Your comp is complete, so add the strongest champion you find")
    want = [s for s in shop if s in units]
    if rnd and rnd[0] <= 3:
        want += [s for s in shop if s in (field if field is not None else board) and s not in units]
    for s in want:
        if champions[s]["cost"] <= left and owned.get(s, 0) < 9:
            left -= champions[s]["cost"]
            buy.append(s)
    if buy and not ready:
        unique = list(dict.fromkeys(buy))
        new = [b for b in unique if b not in owned and b in units]
        ups = [b for b in unique if b in owned]
        why = ([f"{names(new)} {'is' if len(new) == 1 else 'are'} missing from your comp"] if new else [])
        why += [f"{names(ups)} for more stars"] if ups else []
        add(f"Buy {names(unique, 5)}", ". ".join(why))
    money = left if gold is not None else None

    # Both pro sources: four rerolls before the first carousel unlock Seraphine
    if (rnd and (2, 1) <= rnd <= (2, 3) and "Seraphine" in units and "Seraphine" not in owned
            and "Seraphine" not in shop and money is not None and money >= 2):
        add("Reroll 4 times in total before 2-4", "Unlocks Seraphine. Skip it if you already have")

    def then():
        """Who takes the new spot after leveling. Only somebody I own."""
        if ready:
            return f". Then play {ready['next'][0]}" if ready["next"] else ""
        have, _ = next_units(champions, comp, boards, level + 1, field if field is not None else set(board),
                                owned, offered)
        return f". Then play {have[0]}" if have else ""

    # -- level, roll or save
    danger = bool(rnd and level) and rnd >= (4, 1) and level >= 8 and health is not None and health < DANGER and (streak or 0) <= 0
    if rnd and rnd[0] == 1:
        if not buy:
            add("Keep your gold", "No XP or rerolls in stage 1. Buy good champions when they show up")
    elif rnd and level:
        due = max((lv for r, lv in curve if r <= rnd), default=3)
        loss = LOSS.get(min(rnd[0], 7), 0)
        lost = -min(streak or 0, 0)
        # Two losses from the end, or bleeding in stage 4 when each costs more
        # A losing streak alone is no reason to spend the interest: only when three more losses end the match,
        # or when five in a row say that the board won't turn it around
        close = health is not None and (health <= 3 * loss or lost >= 5 and health <= HEALTHY)
        low = close and (health <= 2 * loss or rnd[0] >= 4 and lost >= 2)
        bleeding = rnd[0] == 3 and level >= 5 and health is not None and lost >= 2 and close
        upgrade = names((ready or {}).get("up") or board[:2] or targets, 2)
        done = sum(owned.get(t, 0) >= 3 for t in targets[:2]) == len(targets[:2])
        same = comp.get("rivals", 0)
        # With a weak board and 75 health or less, 9 is too greedy: play for 8
        settle = (health is not None and health <= 75 and owned.get(comp["carry"], 0) < 3)
        if settle and style == "fast9":
            curve, roll_at = CURVES["fast8"], 8
            due = max((lv for r, lv in curve if r <= rnd), default=3)
        if not reroll and same >= 2 and rnd == (4, 1):
            due = max(due, 8)                    # get there before the others do
        # Somebody else is after the same 4-cost carry: whoever reaches level 8 first finds him.
        # Not in stage 3: tested in simulated matches, a level 8 without gold to roll placed worse
        carry = comp["carry"]
        others = max(same, wanted.get(carry, 0)) if owned.get(carry, 0) < 3 else 0
        rush = f"{others} other{'s play' if others > 1 else ' plays'} {carry if wanted.get(carry) else 'your comp'} too" if others else ""
        race = (others and not reroll and champions[carry]["cost"] == 4 and (3, 3) <= rnd <= (4, 7)
                and 6 <= level < 8 and (health is None or health > 3 * loss))
        if taken.get("goal", 0) >= 9 and not reroll and level == 8 and rnd >= (4, 5) and (health is None or health > 50):
            due = 9                              # an augment pays for getting there
        if race:
            due = max(due, 8 if rnd >= (4, 1) else 7)
        # The 3-star it rolls for is there: levels are the only thing left to buy
        ripe = reroll and rnd[0] >= 3 and level < 9 and all(owned.get(t, 0) >= 9 for t in targets[:1])
        if ripe:
            due = max(due, min(9, level + 1))
        cur, need = xp or (None, XP_NEEDED.get(level))
        missing = max(0, need - (cur or 0)) if need else None
        cost = -(-missing // 4) * 4 if missing is not None else None
        exact = xp is not None
        # gold that has to be left after leveling
        if rnd[0] == 2:
            floor = 0
        elif level < 6:
            floor = max(0, 30 - (cost or 0))     # have 30 gold, then level
        elif level == 6:
            floor = 30 if rnd < (4, 1) else 20
        elif level == 7 and rnd >= (5, 1) and not reroll:
            floor = 20 if health is None or health > HEALTHY else 10      # stage 5 on level 7 is late: no more waiting for a full purse
        else:
            floor = 35
        if race:
            floor = min(floor, RACE)
        # Losing fight after fight in stage 4 with health running out: the level now, not a full purse later
        sliding = rnd[0] >= 4 and (streak or 0) <= -3 and health is not None and health <= SLIDING
        if sliding:
            floor = min(floor, 10)
        if ripe:
            floor = min(floor, 10 if level < 8 else 20)
        # Early levels are only worth it with a board that wins
        strong = any(n >= 3 for n in owned.values()) or (rnd >= (2, 3) and (health or 0) >= 92)
        weak = ((rnd < (2, 3) and level == 3) or ((2, 5) <= rnd < (2, 7) and level == 4)) and not strong

        def save(why):
            if rolling and top and money is not None and money < top and rnd[1] != 7:
                return add("Stop rolling", f"{money} gold left: that was the roll for this round. {why}".replace("Then roll", "Next roll"))
            if not top:                          # an augment ended the interest
                if level < 9 and cost is not None and money is not None and money >= 4 and not empty and not (reroll and level >= roll_at):
                    add("Buy XP down to 10 gold" if money >= 14 else "Buy XP", f"You get no interest, so gold you keep earns nothing. {why}".strip())
                elif money is not None and money >= 12 and level >= roll_at:
                    add("Roll down to 10 gold", f"You get no interest, so gold you keep earns nothing. Look for {upgrade}")
                else:
                    add("Keep your gold for upgrades", f"You get no interest, so there is nothing to save up to. {why}")
            elif money is None:
                add("Save your gold", why)
            elif money >= top + 4 and level < 9 and not empty:
                add(f"Buy XP down to {top} gold", f"Gold above {top} earns nothing. Don't roll yet")
            elif money >= top:
                add(f"Stay at {top} gold", ("That is the most interest, 5 gold a round. " if top == 50 else "Your augment pays up to there. ") + why)
            else:
                goal = (money // 10 + 1) * 10
                add(f"Save to {goal} gold", f"{goal - money} more and interest is {goal // 10} gold a round. {why}")

        def slow_roll():
            # Strong players stop at about 40 gold in stage 3 and 30 in stage 4 with these comps. The interest
            # stays while there is health to pay for it, so only from half the health on
            if not short:
                return save("Don't roll. Your reroll champions are 3-star" if all(owned.get(u, 0) >= 9 for u in targets) else
                            "Don't roll yet: you have none of the champions this comp rolls for")
            stop = 50 if not SLOW or rnd[0] < 3 or health is None or health > (STEADY if rnd[0] == 4 else HEALTHY) else {3: 40, 4: 30}.get(rnd[0], 20)
            if not top and money is not None and money >= 12:
                add("Roll down to 10 gold", f"You get no interest, so roll for {names(short)}")
            elif money is not None and money > stop + (1 if stop == 50 or rolling else 7):
                add(f"Roll down to {stop} gold", f"Slow roll for {names(short)}. Already 3-star? Then level up" if stop == 50 else
                    f"{health} health left, so go below 50 for {names(short)}")
            elif not top or money is None:
                save(f"Then roll only what is above {stop}, for {names(short)}")
            elif money < min(stop, top):
                # One number, and when the rolling starts
                add(f"Save to {min(stop, top)} gold, then roll", f"Don't roll yet. Once you have it, roll only what is above it, for {names(short)}")
            else:
                add(f"Stay at {min(stop, top)} gold", f"Roll only what goes above it, for {names(short)}")

        def survive():
            stop = 0 if health <= HARD * loss else 10 if health <= 2 * loss or danger else 20
            who, last = upgrade, 1 if health <= HARD * loss else -(-health // loss)
            if money is None or money >= stop + (2 if stop == 0 or rolling else 6):       # the last fight: even one reroll counts
                add("Roll all your gold" if stop == 0 else f"Roll down to {stop} gold",
                    (f"{lost} losses in a row. " if lost >= LOSING else "")
                    + ("One more loss" if last <= 1 else f"{ {2: 'Two', 3: 'Three', 4: 'Four'}.get(last, last)} more")
                    + f" can knock you out at {health} health, and saving earns 5 gold a round at most. Upgrade {who}")
            elif stop == 0:
                add("Spend everything now", f"{health} health: the next fight may be your last. Buy or sell for the strongest board you can")
            else:
                add("Roll next round", f"{health} health is low, but {money} gold is too little to roll now")

        # What a planned roll leaves
        calm = (50 if (streak or 0) >= 3 else KEEP) if (health or 0) > HEALTHY else 10 if (health or 0) <= 2 * loss or danger else 20
        first = STABILIZE.get(style)
        keep = KEEP if (health or 0) > 50 else 20
        if not top:
            calm, keep, floor = 10, 10, min(floor, 10)
        if bleeding and money is not None and money - keep >= 8 and not (level < due and level < 6):
            add(f"Roll down to {keep} gold", f"{lost} losses in a row. 2-stars save more health now than "
                f"interest is worth. Look for {upgrade}")
        elif low and reroll and level >= roll_at and not (ripe and money is not None and cost is not None and money >= cost):
            survive()                            # upgrades now, not another level
        elif level == 8 and due >= 9 and settle and not reroll and not low:
            if money is not None and money >= calm + (10 if calm < 50 else 2):
                add(f"Roll down to {calm} gold", f"Stay on 8 until {comp['carry']} is 2-star. {health} health is too low to go 9 without")
                steps[-1]["stay"] = True
            else:
                save(f"Stay on 8 and roll for 2-star {names(within([comp['carry'], *(t for t in targets if t != comp['carry'])]))}")
        elif reroll and level >= roll_at and level < due and not all(
                owned.get(t, 0) >= 9 for t in targets[:1]):
            slow_roll()                          # 3-stars first, then levels
        elif level < due and level < 7 and empty:
            if low and level >= 5:
                survive()
            else:
                save("Fill the spot you have before you level again")
        elif level < due and cost is not None and weak:
            goal = "10" if rnd < (2, 5) else "20"
            if money is not None and money - cost >= int(goal) + 10:
                add(f"Level to {level + 1}", f"Costs {cost} gold and you still keep {money - cost}" + then())
            else:
                add("Don't level yet", f"Save to {goal} gold, unless you have two of these: a strong augment, a 2-star, an item to build")
        elif level < due and cost is not None:
            # A round or more behind the plan and losing: he has to hear that, or the tip looks like any other
            was = next((r for r, lv in curve if lv > level), None)
            due_ = was is not None and after(was) <= rnd and rnd >= (2, 5)
            late = due_ and (streak or 0) <= 0
            # Only behind when the gold was there: with less, the tip itself said to save
            behind = "" if not late else f"You are behind: level {level + 1} was due on {show(was)}. " if (
                money is None or money - cost >= floor + 15) else f"Level {level + 1} was planned for {show(was)}, and now you have the gold. "
            free = money is not None and min(5, money // 10) == min(5, max(0, money - cost) // 10)
            if missing <= 2 and exact and not (due_ and free and money - cost >= floor):
                add("Don't buy XP", f"You reach level {level + 1} by yourself next round")
            elif money is None:
                add(f"Level to {level + 1}", f"The plan is level {due} by {show(rnd)}" + then())
            elif money - cost >= floor or rnd >= (3, 1) and (money - cost >= floor - NEAR or floor >= 10 and (money - cost) // 10 == floor // 10):
                add(f"Level to {level + 1}", behind + (f"{rush}, so get to level 8 first. " if race else "")
                    + f"Costs {'' if exact else 'about '}{cost} gold, you keep {money - cost}" + then())
            elif low:
                survive()
            elif (RESCUE and money >= RESCUE + (10 if rnd[0] == 4 else 6) and (rnd[0] == 4 and level == 7 and not reroll and health is not None
                  and health <= HEALTHY and (streak or 0) < 2 and owned.get(comp["carry"], 0) < 3
                  or rnd[0] >= 5 and close)):      # stage 5, three losses from the end, and the level is out of reach
                # Level 8 is rounds away and the health isn't there to wait for it
                add(f"Roll down to {RESCUE} gold", f"{health} health won't last until level 8 with this board. Upgrade {upgrade}")
            elif money >= top + 4 and (top or money >= floor + 4):
                save("")                         # XP with what earns no interest
            else:
                add(f"Save for level {level + 1}", f"Don't roll. Level {level + 1} costs {cost} gold now, and you want {floor} left after")
        elif low and level >= 5:
            survive()
        elif (reroll and level == roll_at and first and first <= rnd <= after(first) and not done
              and (health is None or health <= 70)):
            # Healthy players keep their interest and roll only above 50. My own line, like KEEP
            stop = min(calm, KEEP)
            if money is not None and money >= stop + 6:
                weak = [t for t in targets if owned.get(t, 0) < 3] or targets
                add(f"Roll down to {stop} gold", f"Stop as soon as {names(weak, 2)} {'is' if len(weak) == 1 else 'are'} 2-star. Then slow roll above 50")
            else:
                slow_roll()
        elif reroll and level == roll_at:
            slow_roll()
        elif not reroll and level >= roll_at and (rnd < curve[-1][0] or level < 10 and roll_at == 9):
            # Healthy: keep part of the interest. On a win streak the board is good enough already
            stop = calm
            if money is not None and money >= stop + (10 if stop < 50 and not rolling else 2):
                add(f"Roll down to {stop} gold", (f"{rush}, so roll before they do. " if others else "")
                    + f"This is the roll your plan saves for, not because of losses. Stop once your carry and tank are 2-star. Look for {names(short or targets)}")
            else:
                save(f"Then roll for 2-star {names(within(targets))}")
        elif level > roll_at or level >= 9:
            # A reroll comp past its roll level with copies still missing and health going: 50 gold saves nobody
            stop = 30 if SLOW and reroll and short and rnd >= (4, 2) and health is not None and health <= HEALTHY else 50
            if money is not None and money > stop + 1:
                add(f"Roll down to {stop} gold", f"Upgrade {comp['carry']} and your front line" if stop == 50 else
                    f"{health} health left, so go below 50 for {names(short)}")
            elif stop < 50 and money is not None:
                add(f"Stay at {stop} gold", f"Roll only what goes above it, for {names(short)}")
            else:
                save("Then roll for upgrades")
        else:
            nxt = next(((r, lv) for r, lv in curve if lv > level), None)
            save(f"Don't roll. Next: level {nxt[1]} on {show(nxt[0])}" if nxt else "Don't roll")
    elif gold is not None and not buy:
        add("Hold your gold", "I can't read the round or your level right now")

    # Every roll says whom it is for and how likely that is, and gives way to something better
    for s in [s for s in steps if s["do"].startswith("Roll") and "next round" not in s["do"]] if rnd and level and money is not None else ():
        stop = 0 if "all" in s["do"] else int(re.search(r"\d+", s["do"])[0])
        spend, last = money - stop, health is not None and health <= HARD * LOSS.get(min(rnd[0], 7), 0)
        on = [u for u in dict.fromkeys([*board, *((ready or {}).get("up") or ())]) if u in champions]
        aims = {}
        for u in dict.fromkeys([*(t for t in targets if reroll), *on, *targets, comp["carry"]]):
            have = owned.get(u, 0)
            goal = 9 if reroll and u in targets and have >= 3 and level >= roll_at else 3
            if have < goal and mine_(u) and (have or u in targets or u == comp["carry"]):
                aims[u] = goal - have if have and goal == 3 else 1     # on the way to 3 stars every copy is progress
        each, any_ = chance(champions, level, spend, aims, owned, gone)
        # Named are those with the best chance, and among equals the ones who carry the board
        best = sorted((u for u in each if each[u] >= .05), key=lambda u: (-round(each[u] * champions[u]["cost"], 1), list(aims).index(u)))[:3]
        whole = 1 - math.prod(1 - each[u] for u in best)
        do, why = None, ""
        if CREEPS and rnd[1] == 7 and rnd[0] >= 3:
            do, why = f"Save, then roll on {rnd[0] + 1}-1", "Creeps cost no health, and next round brings gold and interest first"
            if money >= 54 and level < 9 and not empty and not (reroll and level == roll_at):
                do, why = "Buy XP down to 50 gold", f"Roll on {rnd[0] + 1}-1 instead: creeps cost no health, and next round brings gold and interest first"
        elif s.get("stay") and best:
            pass                                 # the plan says to stay on this level
        elif not last and level < 9 and not (rolling and best and not reroll) and (not best if reroll and level > roll_at else not reroll and (EARLY and level < 8 or whole < POOR)):
            # What the plan waits for: the dearest champion I still want, now and a level later
            key = max(each, key=lambda u: (champions[u]["cost"], u == comp["carry"]), default=None)
            up = chance(champions, level + 1, spend, {key: aims[key]}, owned, gone)[0][key] if key else 0
            slim = (f"Rolling {spend} gold finds {key} with only {round(100 * each[key])}% at level {level}, and with {round(100 * up)}% at level {level + 1}"
                    if key and up > each[key] and up >= .05 else
                    f"{key} hardly shows up at level {level}, and more often from level {level + 1} on" if key and up > each[key] else f"At level {level} the shop hardly has {key}" if key else f"Nobody is left to roll for at level {level}")
            cost_ = -(-max(0, XP_NEEDED.get(level, 99) - ((xp or (0,))[0] or 0)) // 4) * 4
            if money >= cost_ + 10 and not empty:
                do, why = f"Level to {level + 1}", f"{slim}. The level costs {cost_} gold"
            elif money < 60 and not danger and (health is None or health > 2 * LOSS.get(min(rnd[0], 7), 0)):      # saved gold is no use to whom two losses knock out
                do, why = f"Save for level {level + 1}", f"{slim}. Level {level + 1} costs {cost_} gold now"
        if do and rolling and do.startswith("Save for level") and not reroll:
            why = f"Enough rolling for this round: {spend} more gold would hardly find anybody. Level {level + 1} costs {cost_} gold now"
        if do:
            s.update(do=do, why=why)
        elif best:
            # Those are the ones it is for: no second list of names from the reason behind it
            rest = re.sub(r"(^|\. )(Upgrade|Look for) [^?]*$", "", s["why"])
            rest = re.sub(r"(Slow roll for|: go below 50 for|, so go below 50 for) .*?(\. (?=Already)|$)", lambda m: "" if m[2] else ", so go below 50" if "below" in m[1] else "", rest)
            s["why"] = f"For {names(best)}: {min(99, round(100 * whole))}% to find {'at least one' if len(best) > 1 else 'one'} with {spend} gold" + f". {rest}" * bool(rest)
            s["aims"] = {u: min(.99, round(each[u], 2)) for u in best}
    kinds = [s["do"].split()[0] + s["do"].split()[-1] for s in steps]
    steps[:] = [s for i, s in enumerate(steps) if not s["do"].startswith(("Level to", "Save")) or kinds[i] not in kinds[:i]]

    if taken.get("closed"):                      # no shop for now, and XP comes by itself
        steps[:] = [s for s in steps if not s["do"].startswith(("Roll", "Buy", "Level", "Save for level", "Fill"))
                    or s["do"].startswith("Put ")]
        if not steps:
            add("Save your gold", "Your shop is closed for now, and 32 XP come after that")

    if sell:
        # Pointless right before spending it all; then selling only pays for that
        if not (ready["sell_why"] == "interest" and any(s["do"].startswith(("Roll", "Level")) for s in steps)):
            at = next((i for i, s in enumerate(steps) if s["do"].startswith(("Save", "Stay"))), len(steps))
            steps.insert(at, {"do": sell[0], "why": sell[1]})
            if ready["sell_why"] == "interest" and at + 1 < len(steps):
                del steps[at + 1]                # it says how to get to the same step, but now
    # Copies others hold can't come to my shop. A Buy tip also names whom the new one replaces: that one doesn't count
    for s in steps:
        if s["do"].startswith(("Roll", "Buy ")) and "XP" not in s["do"] and "so roll before they do" not in s["why"]:
            hard = [(wanted[u], u) for u in wanted if wanted[u] and re.search(rf"\b{re.escape(u)}(?!\w)", s["do"] if s["do"].startswith("Buy ") else s["do"] + " " + s["why"])]
            if hard:
                n, u = max(hard)
                cost = champions[u]["cost"]
                left = COPIES.get(cost, 0) - owned.get(u, 0) - gone.get(u, 0)
                s["why"] += f". Contested: {n} other{'s have' if n > 1 else ' has'} {u}" + (
                    f", at most {max(0, left)} left" if gone.get(u, 0) >= 3 and cost in COPIES else "")
    # Buy, then roll, then move champions: the board can still change
    if any(s["do"].startswith("Roll") for s in steps):
        steps.sort(key=lambda s: s["do"].startswith(("Swap", "Put")))
    if craft:                                    # nothing on somebody I just told him to take out or sell
        text = " ".join(re.split(r"(?<!\bDr)\. ", s["why"])[0] if s["do"].startswith("Swap in") else s["do"]
                        for s in steps if s["do"].startswith(("Swap in", "Sell")))
        craft = [c for c in craft if not re.search(rf"(?<!spare ){re.escape(c['unit'])}(?!\w)", text)]
    if move and rnd and not augment:
        many = len(move["items"]) > 1
        add(f"Move {', '.join(move['items'][:-1]) + ' and ' * many + move['items'][-1]} from {move['from']} to {move['to']}",
            f"{move['to']} is your end-game carry and wears {'them' if many else 'it'} from now on. Use {'Item Removers' if many else 'an Item Remover'}, or sell {move['from']}")
    if craft:
        now = craft[:2 if loose >= 4 else 1]
        do = "Build " + " and ".join(f"{c['item']} on {c['unit']}" for c in now)
        # Loose components win no fights, so with a pile of them this comes first
        lie, often = f"{loose} components lie unused. " if loose >= 3 else "", "Pros often put " + ("them" if len(now) > 1 else "it") + " there"
        # Why on him: the job he has, or whom he holds it for. Nobody gets an item without one
        jobs = list(dict.fromkeys(f"{c['unit']} {c['job']}" for c in now if c.get("job") and not c.get("for")))
        step = {"do": do, "why": lie + ". ".join(([" and ".join(jobs)] if jobs else []) + ([often] if all(c.get("pro") for c in now) or not jobs else []))}
        held = [c for c in now if c.get("for")]
        if held:                                 # he gives it back when he is sold or with an Item Remover
            who, own = held[0], len(held) < len(now)
            same = [c for c in held if (c["unit"], c["for"]) == (who["unit"], who["for"])]
            it = "them" if len(same) > 1 else "it"
            step["why"] = lie + (
                f"{'That on ' + who['unit'] + ' is for' if own or len(same) < len(held) else 'For'} {who['for']}"
                f"{', your end-game carry' if who.get('end') else ' later'}. {who['unit']} holds {it} until then: you get {it} back with an Item Remover{'' if who.get('stays') else ' or by selling ' + who['unit']}")
        # Only a champion that makes a star or belongs to the core of the comp comes before it: he is gone with the next shop
        at = 1 if rnd and rnd[1] == 4 and carousel else 0
        at += len(steps) > at and steps[at]["do"].startswith("Buy ") and bool(ready and ready["buy"] and ready["buy"][0]["why"].startswith(("makes", "a key", "another")))
        steps.insert(at if loose >= 3 else len(steps), step)
    elif halves and rnd and not augment:
        # Nothing to build: then what the halves wait for, so they don't lie there without a word
        have = list(dict.fromkeys(k["have"] for k in halves))
        add("Keep the " + " and ".join(have), ". ".join(f"{'With' if i else 'Take'} {k['take']}{' it is' if i else ' next: that makes'} {k['item']} for {k['unit']}" for i, k in enumerate(halves)))
    stars = [t for t in tools if t[1].startswith("That makes a")]      # first of all, below: easy to miss at the end
    for tip in tools if rnd and not augment else ():
        if tip not in stars:
            add(*tip)
    # Sitting on gold while the health goes: that tip stands out and says what waiting costs.
    # In a real match he kept 40 to 85 gold for ten rounds while "Level to 6" stood there like any other tip
    if rnd and rnd >= (3, 1) and gold is not None and gold >= HOARD and health is not None and ((streak or 0) < 0 or health <= HEALTHY):
        s = next((s for s in steps if re.match(r"Level to|Roll (all|down to [1-4]0)", s["do"])), None)
        if s:
            s["urgent"] = True
            # Whom a roll is for comes first, and what the tip says about his health already isn't said twice
            why = s["why"].replace("This is the roll your plan saves for, not because of losses. ", "")
            who, rest = re.match(r"(For .*? with \d+ gold(?:\. |$))?(.*)", why, re.S).groups()
            cost_ = "" if " can knock you out" in rest else f"Every lost fight costs about {LOSS[min(rnd[0], 7)]} health, and you have {health} left. "
            s["why"] = f"{who or ''}{'' if not who or who.endswith(' ') else '. '}{cost_}{rest}".strip().rstrip(".")
            steps.remove(s)                      # only buying comes before it: a roll takes the shop away
            steps.sort(key=lambda x: not x["do"].startswith("Buy "))
            steps.insert(sum(x["do"].startswith("Buy ") for x in steps), s)
    if carousel and rnd[1] == 3:
        add(*carousel)
    # Too many copies of my carry are with others: say so while there is time to change
    carry = comp["carry"]
    cost = champions[carry]["cost"]
    if rnd and rnd >= (2, 5) and cost in COPIES and gone.get(carry, 0):
        have = owned.get(carry, 0)
        need = max(0, (9 if style.startswith("reroll") else 3) - have)
        left = max(0, COPIES[cost] - have - gone[carry])
        if need and left < need + 2:
            steps.insert(min(1, len(steps)), {"do": f"{'Change carry' if left < need else 'Careful'}: {left} {carry} left at most",
                                              "why": f"Others have at least {gone[carry]} of the {COPIES[cost]}, and you need {need} more"
                                                     + (f". {other[1]} with {other[0]} is freer" if other else "")})
    for do, why in reversed(stars if rnd and not augment else []):
        steps.insert(0, {"do": do, "why": why})
    if scout and not steps:
        add(f"Scout {scout}", "To see if your comp is still free")
    elif scout and rnd and rnd >= (3, 1):
        s = next((s for s in steps if s["do"].startswith("Roll") and "next round" not in s["do"]), None)
        if s:
            s["why"] += f". Look at {scout}'s board first"

    pro = ""
    if rnd:
        pro = plan["stages"][min(max(rnd[0], 2), 4) - 2] if plan["stages"] else ""
        events = {}

        def far(r, lv):
            """Not enough gold for that level by then, going by what a round brings."""
            if gold is None or not level or any(x not in XP_NEEDED for x in range(level, lv)):
                return False
            n, at = 0, rnd
            while at < r and n < 20:
                n, at = n + 1, after(at)
            need = sum(XP_NEEDED[x] for x in range(level, lv)) - (xp[0] or 0 if xp else 0) - 2 * n
            return need > gold + (6 + min(5, gold // 10)) * n
        for r, lv in curve:
            if r > rnd and lv > (level or 0):
                events.setdefault(r, []).append(f"Level {lv}" + (" if you have the gold" if far(r, lv) else "") + (
                    f", roll for {names(short)}" if lv == roll_at and short else ""))
        for r in AUGMENT_ROUNDS:
            if r > rnd:
                events.setdefault(r, []).append("Augment")
        r = rnd
        for _ in range(9):
            r = after(r)
            if r[1] == 4 and r[0] >= 2:
                events.setdefault(r, []).append("Carousel")
        ahead = [{"round": show(r), "do": ". ".join(events[r])} for r in sorted(events)][:5]
    return {"round": show(rnd) if rnd else "", "gold": gold, "level": level, "health": health,
            "steps": steps[:4], "ahead": ahead, "pro": pro, "source": plan.get("source", "")}
