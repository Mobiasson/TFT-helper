"""Which comps an augment suits, and when a comp is far enough ahead to lock it in.

GUIDES  the augments that TFT Academy (Dishsoap and Frodan) lists in its guide for each
        comp, tftacademy.com/tierlist/comps, patch 19.2b
OTHERS  the best augments per comp at bunnymuffins.lol/meta (patch 19.2b), and those that do
        clearly better in one comp at tftanalytics.com (patch 19.1)
All three were read on December 27, 2026. None of them gives a win rate per comp, so nothing here
is one. How many points a match is worth is our own number."""
from collections import Counter

import augments
import pros

GUIDES = """
Qiyana Reroll|High Rolling,Trade Sector,Solo Plate,Renegade Circlet,Renegade Crown,All That Shimmers,Radiant Relics,Heroic Grab Bag
Draven Reroll|All That Shimmers,Shimmerscale Essence,Sword Overflow,Champ Delivery,Focused Fire,Solo Plate,Legion Of Threes,Living Forge
Jax Reroll|Portable Forge,Living Forge,Forged In Strength,Heroic Grab Bag,Submit to the Pit,Boxing Lessons,3/4 Time,Cooking Pot
Swiftstriker Kayle|Lucky Gloves,Band of Thieves,Staffsmith,Ascension,Speedy Double Kill,Shimmerscale Essence,Tactician's Kitchen
Rock Aurora|Promised Protection,Cybernetic Uplink,Glass Cannon,Buried Treasures III,Commerce Core,Wand Overflow,Pandora's Items
Juggernaut Vayne|Gilded Steel,Bodyguard Training,Ascension,Focused Fire,Cybernetic Implants,Espresso,Buried Treasures III,Cheat Code
Jazz Ahri|Glass Cannon,Staffsmith,Caster Apprentice,Cybernetic Uplink,Commerce Core,Wand Overflow,Cry Me A River,Hold the Line
Heartsteel Yone|Big Solo,Bodyguard Training,Tactician's Kitchen,Royalties,Verticality,Slammin',Belt Overflow,FOURcing
Heartsteel Aphelios|Big Solo,Bodyguard Training,Tactician's Kitchen,Royalties,Verticality,Slammin',Belt Overflow,FOURcing
Ashe Reroll|Death by a Thousand Cuts,Trade Sector,Cybernetic Uplink,All That Shimmers,Prismatic Ticket,Solo Plate,Carve a Path,Flowing Tears
Ionic Spark Jinx|Light up the Sky,Verticality,All That Shimmers,Buried Treasures III,Spreading Roots,Spirit Of Redemption,Our Hearts Aligned,Ionic Spark Crown
Gu Feng Xayah|The Immortal Journey,All That Shimmers,Bodyguard Training,Epic Rolldown,Augmented Power,Booster Pack,Sword Overflow,Carve a Path,Promised Protection,Advanced Loan
Classical Jhin|Swordsmith,Sword Overflow,Classical Circlet,Epic Rolldown,Deadlier Blades,Focused Fire
Malzahar Reroll|Staffsmith,Cooking Pot,Deadlier Caps,Wand Overflow,Chalice of Power,Solo Plate,Heroic Grab Bag
Viego Slayer Reroll|Focused Fire,Heroic Grab Bag,Group Hug,Infinity Protection,Comeback Story,Swordsmith,Sword Overflow,Cybernetic Implants
Hyperpop Reroll|reroll.exe,Caster Apprentice,Prismatic Ticket,Staffsmith,Solo Plate,Early Learnings,NO SCOUT NO PIVOT
K/DA Reroll|Deadlier Caps,Prismatic Ticket,Pandora's Bench,Star Power,Chalice of Power,Staffsmith,NO SCOUT NO PIVOT
Senna Reroll|Pain into Passion,Heroic Grab Bag,Swordsmith,Legion Of Threes,Focused Fire,Glass Cannon,Carve a Path,True Damage Crown
Zeri Mundo|Carve a Path,Luxury Subscription,Birthday Reunion,Birthday Present,Late Game Specialist,Late Game Scaling,Duo Queue,Level Up!
Bard Reroll|Legion Of Threes,Dig on This,Jazz Circlet,Solo Plate,Fighter Apprentice,Heroic Grab Bag,Prismatic Ticket,Champ Delivery
Encore Ezreal Reroll|Carve a Path,Deadlier Blades,Prismatic Ticket,Keeping Tempo,All That Shimmers,Swordsmith,Sword Overflow,Small Squad
"""
OTHERS = """
Qiyana Reroll|High Rolling,All That Shimmers,Cloning
Swiftstriker Kayle|Death by a Thousand Cuts,Epic Rolldown
Draven Reroll|Sword Overflow,Cloning,Construct a Companion
Draven Viego Reroll|Sword Overflow
Rock Aurora|Promised Protection
Juggernaut Vayne|Royalties
Ashe Reroll|All That Shimmers,Death by a Thousand Cuts
Jazz Jinx|Bodyguard Training,Trait Ladder
Zeri Mundo|Level Up!,Upward Mobility,Invested
Vladimir Zeri|Level Up!,Upward Mobility,Invested
Gu Feng Xayah|Promised Protection
Viego Slayer Reroll|All That Shimmers,Cloning
Classical Jhin|Bodyguard Training,Spirit Of Redemption
Hyperpop Reroll|reroll.exe,Cloning,Prismatic Ticket
Ionic Spark Jinx|Ionic Spark Prismatic Tour
Bard Reroll|Dig on This
K/DA Reroll|Star Power,Prismatic Ticket,Construct a Companion,Cloning
Malzahar Reroll|Cloning
"""


def family(name):
    """"Swordsmith II" and "Champ Delivery++" are the same augment in a bigger size."""
    n = name.rstrip("+")
    for end in (" III", " II"):
        if n.endswith(end):
            return n[:-len(end)]
    return n


SUITS = {}                 # augment: {comp: how many of the sources name it}
for _text in (GUIDES, OTHERS):
    for _line in _text.strip().splitlines():
        _comp, _names = _line.split("|")
        for _n in dict.fromkeys(family(x) for x in _names.split(",")):
            SUITS.setdefault(_n, Counter())[_comp] += 1

PULL = 4.0                 # points in lineup.directions for a comp that my first augment suits: what one tier is worth there
LATER = .5                 # as much of that for the second and third augment
WIDE = 3                   # an augment that suits more comps than this says less about each
LEAST = 2.0                # a weak comp with an augment that at least two sources want for it, and for few others:
#                            pros' results with it are mostly from matches without that augment. As for augments.apply


def made(took):
    """The comp of the augment that made a champion the carry, or None. It isn't one direction
    among others: the augment does nothing anywhere else."""
    return next((augments.HEROES[augments.base(n)][0] for n in took if augments.base(n) in augments.HEROES), None)


def about_trait(static, name):
    """The traits an augment is about: its emblem, or whom it makes stronger."""
    e = augments.effect(name)
    out = {*e.get("trait", ()), *e.get("member", ()), *(e["emblem"] if isinstance(e.get("emblem"), list) else ())}
    return out or {t for t in (static["augments"].get(name) or {}).get("traits", ()) if t in name}


def suits(static, name):
    """{comp: sources} for one augment. Empty: it favours no comp in particular."""
    hero = augments.HEROES.get(augments.base(name))
    if hero:                                     # it makes a cheap champion the carry of a comp of its own
        return {hero[0]: 2}
    out = Counter(SUITS.get(family(name), ()))
    # An emblem, or an augment about one trait, suits the comps that are built on it
    about, built = about_trait(static, name), {}
    for m in static["meta"]:
        n = Counter(t for u in m["units"] for t in static["champions"][u]["traits"])
        built[m["name"]] = max((n[t] for t in about), default=0)
    most = max(built.values(), default=0)
    for c, n in built.items():                   # three of them is a side trait, unless no comp has more
        if n >= 4 or n == 3 == most and not out:
            out[c] += 1
    names = {m["name"] for m in static["meta"]}
    return {c: k for c, k in out.items() if c in names}


def pull(static, took, tier=4.0):
    """{comp: points} for the augments I took, in the order I took them. tier: points of one tier."""
    up, out, value = set(), {}, {m["name"]: 2.0 if m.get("changed") else pros.value(static["pros"], m["name"], m["value"])[0] for m in static["meta"]}
    for i, name in enumerate(took):
        fit = suits(static, name)
        for c in fit:
            out[c] = out.get(c, 0) + PULL * (LATER if i else 1) * min(1, WIDE / len(fit))
            if fit[c] > 1 and len(fit) <= WIDE:  # once, however many augments say so
                raised = tier * max(0, LEAST - value[c])
                out[c] += raised if c not in up else 0
                up.add(c)
    return out


def kind(static, name):
    """"some": it suits certain comps. "none": it is about a trait that no pro comp is built
    on. "any": no source names a comp for it, so it isn't what decides the comp."""
    return "some" if suits(static, name) else "none" if about_trait(static, name) else "any"


def shown(static, name, comps, most=3):
    """The comps to show with an offered augment: those it suits, the ones that fit what I
    have first. comps: rank_comps, whose score already counts champions, items and rivals."""
    fit, at = suits(static, name), {c["name"]: c for c in comps}
    hero = augments.HEROES.get(augments.base(name))
    if hero:                                     # its comp only comes in once the augment is mine
        return [{"name": hero[0], "carry": hero[3].split(",")[0]}]
    row = sorted((c for c in fit if c in at), key=lambda c: (-(at[c]["score"] + fit[c]), c))
    return [{"name": c, "carry": at[c]["carry"]} for c in row[:most]]
