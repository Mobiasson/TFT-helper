"""How an augment fits the board, the items and the comp I have now, beside its general tier.

What each augment does comes from Riot's own text. Nobody publishes how much better one does
in one situation than in another, so every number of points here is our own: 1 point is
one augment grade."""
import re
from collections import Counter

import suits

# The champions on my board become others, or go. items: my items change too
SWAPS = {"Supercombobulator": "items", "Recombobulator": "", "Dummify": ""}
# Components it gives, now or within a few rounds
PARTS = {
    "Sword Overflow": "BBBB", "Belt Overflow": "GGGG", "Wand Overflow": "RRRR",
    "Carve a Path": "BBB", "Backup Bows": "WWW", "Flowing Tears": "TTT", "Extra Buckles": "GGG",
    "Marksman Apprentice": "WB", "Caster Apprentice": "TR", "Fighter Apprentice": "LV", "Tank Apprentice": "GN",
    "Espresso": "W", "Cry Me A River": "T", "Cybernetic Implants": "B", "Cybernetic Uplink": "T"}
SMITHS = {"Swordsmith": "B", "Beltsmith": "G", "Staffsmith": "R"}     # a random finished item with that component
ITEMS = {"Deadlier Blades": "BB", "Deadlier Caps": "RR", "Seraphim's Staff": "RT", "Armed and Generous": "BR",
         "Promised Protection": "TV", "Solo Plate": "VN", "Spirit Of Redemption": "TG", "Heart of Steel": "VL",
         "Speedy Double Kill": "WR", "The Immortal Journey": "BT"}
REROLL = {"Trade Sector", "Prismatic Ticket", "Commerce Core", "Rolling For Days", "Patience Is A Virtue", "Heroic Grab Bag",
          "Team Building", "Weight The Worth", "Keeping Tempo", "Cloning"}
LEVELS = {"Silver Spoon", "Knowledge Download", "Level Up!", "Upward Mobility", "Patient Study", "Late Game Specialist",
          "Late Game Scaling", "Epic Rolldown", "Max Build", "Time Skip", "Birthday Reunion", "Clear Mind"}
UNTIL = {"Epic Rolldown": 8, "Late Game Specialist": 9, "Max Build": 9, "Birthday Reunion": 9, "Caretaker's Favor": 8}   # pays on reaching it
LATER = {"The Golden Egg": 11, "World Tour": 7, "Latent Forge": 8, "Champion Airdrop": 5, "Future Focused": 5, "Champ Delivery": 6}   # rounds until it pays
GOLD = {"Hedge Fund", "Money Hungry", "Money Monsoon", "Invested", "Investment Strategy", "Hustler", "Trade Sector",
        "Calculated Loss", "Capital Gains", "Royalties", "Kingslayer"}
HURTS = {"Future Focused": "It costs 20 health", "Cursed Crown": "Lost fights cost you double health",
         "Three Steps Ahead": "It only pays when you lose", "Calculated Loss": "It only pays when you lose"}
ONES = {"Early Learnings", "Construct a Companion", "Forge A Friend", "Build A Bud", "Missed Connections", "Cluttered Mind",
        "Worth the Wait", "Frontline Foundation", "Star of the Show"}   # 1-cost champions
# Whom it makes stronger, by the job of the carry
CARRY = {
    "Glass Cannon": (("adc", "adcaster", "apcaster"), "starts in the back row"),
    "Hold the Line": (("adc", "adcaster", "apcaster"), "starts in the back row"),
    "Fighter Flight": (("adfighter", "apfighter"), "is a fighter"),
    "Submit to the Pit": (("adfighter", "apfighter"), "fights in front"),
    "Focused Fire": (("adc", "adcaster", "adfighter"), "deals attack damage"),
    "Jeweled Lotus": (("adcaster", "apcaster", "apfighter"), "deals damage with an ability"),
    "Cybernetic Implants": (("adc", "adcaster", "adfighter"), "deals attack damage"),
    "Cybernetic Uplink": (("adcaster", "apcaster", "apfighter"), "needs mana"),
    "Cry Me A River": (("adcaster", "apcaster", "apfighter"), "needs mana"),
    "Espresso": (("adc", "adfighter"), "attacks a lot")}
SOON = 35                       # health from which only what helps now counts


HOLDERS = 3     # carry, main tank and second carry. The comps list items for up to five, and no board gets all of those


def need(static, goal, board, hand):
    """[(component, item, champion)] for the items the comp still builds, less the components I hold."""
    worn, out = {b["id"]: list(b["items"]) for b in board}, []
    for u, ks in list(goal["builds"].items())[:HOLDERS]:
        ks, wears = ks[:3], worn.get(u, [])
        left = [k for k in ks if k not in wears][:max(0, 3 - len(wears))]
        out += [(c, k, u) for k in left for c in k if len(k) == 2]
    for c, n in Counter(hand or {}).items():
        for _ in range(n):
            i = next((i for i, x in enumerate(out) if x[0] == c), None)
            if i is not None:
                out.pop(i)
    return out


def under_way(goal, board):
    """How much of the comp stands already, in points: its champions, 2-stars and items."""
    units = {u["id"] for u in goal["units"]}
    mine = [b for b in board if b["id"] in units]
    return .25 * len(mine) + .25 * sum(b.get("count", 1) >= 3 for b in board) + .15 * sum(len(b["items"]) for b in board)


def fit(static, name, goal, board, rnd=None, level=None, health=None, hand=None):
    """[(points, reason)], the one that weighs most first. A reason below 0 says what is wrong with it."""
    n, out = suits.family(name), []
    say = lambda points, why: out.append((points, why))
    called = lambda u: static["champions"][u].get("name", u)
    stage = rnd[0] if rnd else 2
    plan = goal and static["plans"].get(goal["name"], {}).get("style", "")
    going = goal and goal["have"] >= 3           # before that there is no comp to fit
    if n in SWAPS:
        lost = (under_way(goal, board) if goal else 0) + (.75 if stage > 2 else 0)     # after stage 2 less time is left to start over
        if lost >= .75:
            say(-min(3, .5 + lost), f"It would swap out your {goal['name'] + ' ' if going else ''}board" + (" and change your items" if SWAPS[n] else ""))
        elif board:
            say(.3, "Your board is still weak, so you lose little")
    if n == "Solo Leveling" and (stage > 2 or going):
        say(-1.2, "Only one champion could fight for five rounds")
    if n == "NO SCOUT NO PIVOT" and goal and sum(b["id"] in {u["id"] for u in goal["units"]} for b in board) < len(board):
        say(-.8, "You couldn't replace the champions that don't belong to your comp")
    if going:
        carry = goal["carry"]
        wants = need(static, goal, board, hand)
        if n in PARTS or n in SMITHS:
            given = Counter(PARTS.get(n) or SMITHS[n])
            of = Counter(c for c, _, _ in wants)
            used, total = sum(min(k, of[c]) for c, k in given.items()), sum(given.values())
            c = max(given, key=lambda c: (min(given[c], of[c]), given[c]))
            item = next(((k, u) for x, k, u in wants if x == c), None)
            weight = {1: .3, 2: .5}.get(total, .8)
            called_c = static["components"][c]["name"] if "components" in static else c
            if used * 2 > total or total == 1 and used:
                say(weight * used / total, f"{called(item[1])} needs {called_c} for {static['items'][item[0]]['name']}")
            elif used * 2 < total:
                say(-weight * (1 - used / total), f"Your comp needs {'no' if not of[c] else 'only ' + str(of[c])} {called_c}")
        if n in ITEMS:
            k = ITEMS[n]
            u = next((u for u, ks in goal["builds"].items() if k in ks[:3]), None)
            if u and not any(b["id"] == u and k in b["items"] for b in board):
                say(.5, f"{called(u)} wants {static['items'][k]['name']}")
            elif not u:
                say(-.4, f"Nobody in your comp builds {static['items'][k]['name']}")
        if n in CARRY and n not in PARTS or n in CARRY and not out:
            jobs, because = CARRY[n]
            if static["champions"][carry]["role"] in jobs:
                say(.3, f"{called(carry)} {because}")
            else:
                say(-.6, f"It does little for {called(carry)}")
        reroll = plan.startswith("reroll")
        if n in REROLL and reroll:
            say(.4, f"Your comp rolls for 3-stars, {called(carry)} first")
        if n in LEVELS:
            say(-.6, "Your comp stays low to roll for 3-stars") if reroll else say(.4, f"Your comp wants level {plan[-1]}")
        if n in ONES and stage >= 3 and static["champions"][carry]["cost"] > 1:
            say(-.7, "Your comp isn't built on 1-costs")
        if n in ("Time Skip", "Expedition") and reroll:
            say(-1, "Your comp needs the shop and the bench for 3-stars")
        # champions it hands me
        units = [u["id"] for u in goal["units"]]
        gives = [u for u in units if n not in SWAPS and re.search(rf"\bGain\b[^.]*\b{re.escape(called(u))}\b", static["augments"][name]["desc"] or "")]
        if gives:
            say(.2 * min(2, len(gives)), f"It gives you {called(gives[0])}" + (f" and {called(gives[1])}" if len(gives) > 1 else "") + " for your comp")
    if level and UNTIL.get(n, 99) <= level:
        say(-1.5, f"You are level {level} already, so it gives little")
    if health is not None:
        if health <= SOON and (n in GOLD or n in LATER):
            say(-.8, f"With {health} health it pays off too late")
        elif health <= 55 and n in HURTS:
            say(-1.2, f"{HURTS[n]} and you have {health}" if "costs 20" in HURTS[n] else f"{HURTS[n]}, and you have {health} health")
        if n == "Comeback Story" and health <= 55:
            say(.4, f"You miss {100 - health} health, which makes your team stronger")
    if n in LATER and stage >= 4 and LATER[n] >= 7 and not any("too late" in w for _, w in out):
        say(-.6, f"It pays only after {LATER[n]} rounds")
    return sorted(out, key=lambda r: -abs(r[0]))
