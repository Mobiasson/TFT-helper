"""Which comps an augment suits, and when a comp is far enough ahead to lock it in.

SEEN  the augments that players of each comp took most, from MetaBot's comp pages (metabot.gg, many
      players' games recorded by MetaBot Desktop), read December 31, 2026. A line: our comp, the comp
      it was read from and how many recorded games stand behind it, core picks, common ones. A core
      pick counts 2, a common one 1. One listed for more than GENERIC comps says nothing about a comp.
      This shows what goes together, not a win rate. How many points a match is worth is our own number."""
from collections import Counter

import augments
import pros

def family(name):
    """"Swordsmith II" and "Champ Delivery++" are the same augment in a bigger size."""
    n = name.rstrip("+")
    for end in (" III", " II"):
        if n.endswith(end):
            return n[:-len(end)]
    return n


SEEN = """
Draven Reroll|Trickshot Braum, 320|Big Grab Bag,Portable Forge,All That Shimmers|Pandora's Items,Speedy Double Kill,Legion Of Threes,Pandora's Items II,All That Shimmers+,Solo Plate,Baron's Lair,Espresso,Exclusive Customization,It's Me; Baby,Illbeats Circlet,Call To Chaos,Commerce Core,Nesting Anvils+,Pandora's Items II++,The Drop II,U.R.F
Jax Reroll|Bodyguard Jax, 427|Portable Forge,Spirit Of Redemption,Heroic Grab Bag++|Pandora's Items,He's Electric,Pandora's Bench,Solo Plate,Prismatic Ticket,Big Grab Bag,Team Building,Exclusive Customization,Pandora's Items II+,Ascension,Invested++,Commerce Core,Mad Science,Baron's Lair,Pandora's Items II++,Gain 21 Gold,It's Me; Baby
Ionic Spark Jinx|Ionic Spark Gwen, 239|Light up the Sky,Forever Burning Brighter|Tibbers! I Can't See the Stage,Our Hearts Aligned,Portable Forge
Qiyana Reroll|Renegade Evelynn, 357|High Rolling,Portable Forge|Pandora's Items,Big Grab Bag,Heroic Grab Bag++,Exclusive Customization
Heartsteel Aphelios Yone|Heartsteel Aphelios, 184|Big Solo,Punch Line|Exclusive Customization,Heartsteel Prismatic Tour+
Classical Jhin|Classical Vladimir, 419|Immortalized in Theater,Big Grab Bag,All That Shimmers|Call To Chaos,Good FOURtune,Invested++,Replication,Solo Plate,Booster Pack+,Epic Rolldown,All That Shimmers+,Baron's Lair,Invested+,Booster Pack++,Spirit Of Redemption,Exclusive Customization,Radiant Relics,Cybernetic Implants,Mad Science,Portable Forge
Pentakill Mordekaiser|Pentakill Mordekaiser, 139|Portable Forge,Big Grab Bag,Jeweled Lotus|Gathering Storm,Late Game Scaling,All That Shimmers,Patient Study,Radiant Relics,Solo Plate,Booster Pack+,Epoch+,Gain 21 Gold,Invested+,Call To Chaos,Invested++,Good FOURtune,Ascension,Gilded Steel
Pentakill Mordekaiser|Rock Mordekaiser, 321|Gathering Storm,Portable Forge,Big Grab Bag|Speedy Double Kill,All That Shimmers,Pentakill Prismatic Tour,Pandora's Items,Pentakill Circlet,Epic Rolldown,Ascension,Pandora's Bench,U.R.F,Royalties,Call To Chaos,Exclusive Customization,Good FOURtune,Jeweled Lotus
Swiftstriker Kayle|Swiftstriker Zeri, 112|Portable Forge,The Drop II,Invested++|Patient Study,Espresso,Young and Wild and Free,Solo Leveling,Solo Plate,Spirit Of Redemption,Baron's Lair,Invested+,Rolling For Days,Heroic Grab Bag++,Big Grab Bag,It's Me; Baby,Max Build
Ashe Reroll|Juggernaut Annie, 223|Solo Plate,Portable Forge,Big Grab Bag|Pandora's Items II,All That Shimmers,Exclusive Customization,Invested++,Cybernetic Uplink,Radiant Relics,Team Building,Baron's Lair,Heroic Grab Bag++,Pandora's Bench,Seraphim's Staff,All That Shimmers+,Mad Science,Pandora's Items,Prismatic Ticket,Small Grab Bag,World Tour
Ashe Reroll|Beach Pop Graves, 133|Lifeguard on Duty,Exclusive Customization,Good FOURtune|Pandora's Items II,Trade Sector,Pandora's Bench,Portable Forge,Beach Pop Circlet,4/4 Time,Replication,Spirit Of Redemption,Call To Chaos,Baron's Lair,Big Grab Bag,Construct a Companion,Pandora's Items
Hyperpop Reroll|Hyperpop Seraphine, 224|reroll.exe,Exclusive Customization|Heroic Grab Bag,Prismatic Ticket,Big Grab Bag,Portable Forge,Staffsmith II
Juggernaut Vayne|Juggernaut Pyke, 133|All That Shimmers,Portable Forge,Baron's Lair|Cheat Code,Speedy Double Kill,Backup Bows,Espresso,All That Shimmers+,Exclusive Customization,Arcane Viktor-y,Focused Fire,Booster Pack++,Call To Chaos,Nesting Anvils+,Pandora's Items II++,The Drop II
Jazz Ahri|K/DA Ahri, 89|Booster Pack++,Radiant Relics,Wand Overflow|Cheat Code II,Big Grab Bag,Exclusive Customization,Invested++,Portable Forge,Pandora's Items II+,Promised Protection,The Tower,Time Skip,Ascension,Management Track+,Booster Pack,Good FOURtune,Latent Forge,Lucky Gloves+,Nesting Anvils,Feeling Lucky
Gu Feng Xayah|Gu Feng Janna, 56|The Immortal Journey,Booster Pack+|Cluttered Mind,Replication,All That Shimmers,Pandora's Items II,Promised Protection,Baron's Lair,Call To Chaos,Max Build,Management Track+,Beltsmith II,Exclusive Customization
Malzahar Reroll|Prodigy Amumu, 289|Portable Forge,It's Me; Baby,Max Build|Cry Me A River,Bonus Gifts,Replication,Backline Blueprint,Pandora's Items,Ascension,Knowledge Download II,Team Building,Armed and Generous,Booster Pack++,Heroic Grab Bag++,Wand Overflow,Big Grab Bag,Invested++,Staffsmith II,Cybernetic Uplink,Pandora's Items II++
Viego Slayer Reroll|Slayer Amumu, 249|Big Grab Bag,All That Shimmers+,Fighter Flight II|Pandora's Items,All That Shimmers,Carve a Path,Solo Plate,Backline Blueprint,Pandora's Bench,Radiant Relics,Small Grab Bag,Celestial Blessing II,Cybernetic Implants,Pandora's Items II++,Sword Overflow,Portable Forge,Baron's Lair,Commerce Core,Heroic Grab Bag++,Call To Chaos
Jazz Jinx|Ionic Spark Jinx, 170|The Drop II,Spirit Of Redemption,Espresso|All That Shimmers,Solo Plate,Pandora's Items,All That Shimmers+,Cybernetic Implants,Epic Rolldown,Invested+,Invested++,Good FOURtune,Nesting Anvils+,Portable Forge,Big Grab Bag,Commerce Core,Exclusive Customization,Jeweled Lotus II,Baron's Lair,Mad Science
Senna Reroll|True Damage Amumu, 21|Pain into Passion,Portable Forge,Radiant Relics|Pandora's Bench,Trade Sector,Augmented Power,Exclusive Customization,Prismatic Destiny+,Rolling For Days,True Damage Prismatic Tour,Commerce Core,Invested++
Beach Pop Taliyah|Beach Pop Taliyah, 75|Portable Forge,Lifeguard on Duty,Beach Pop Crown|Baron's Lair,4/4 Time,Pandora's Items II++,U.R.F,Beach Pop Circlet,Golden Gamble++,Good FOURtune,Pandora's Items,Pandora's Items II,Pandora's Items II+,Arcane Viktor-y,Bonus Gifts,Branching Out+,Duo Queue,It's Me; Baby,Max Build,Royalties
Rock Aurora|R&B Pyke, 80|Promised Protection|
Rock 7|Rock Pyke, 171|Rock All Nite,Deathbringer|Portable Forge,Big Grab Bag
"""

GENERIC = 4
SUITS = {}                 # augment: {comp: 2 core pick, 1 common}
for _line in SEEN.strip().splitlines():
    _comp, _from, _core, _common = _line.split("|")
    for _weight, _names in ((2, _core), (1, _common)):
        for _n in filter(None, _names.split(",")):
            _k = SUITS.setdefault(family(_n.replace(";", ",")), Counter())
            _k[_comp] = max(_k[_comp], _weight)
SUITS = {n: c for n, c in SUITS.items() if len(c) <= GENERIC}

PULL = 4.0                 # points in lineup.directions for a comp that my first augment suits: what one tier is worth there
LATER = .5                 # as much of that for the second and third augment
WIDE = 3                   # an augment that suits more comps than this says less about each
LEAST = 2.0                # a weak comp with an augment that its players take as a core pick, and for few others:
#                            pros' results with it are mostly from matches without that augment. As for augments.apply


def made(took):
    """The comp of the augment that made a champion the carry, or None. It isn't one direction
    among others: the augment does nothing anywhere else."""
    return next((augments.HEROES[augments.base(n)][0] for n in took if augments.base(n) in augments.HEROES), None)


def lead(static, took):
    """{comp: how many of my augments} for augments about a trait: these comps go first, as such an
    augment does nothing in a comp without the trait."""
    out = Counter()
    for name in took:
        if augments.base(name) in augments.HEROES:
            continue
        about, fit = about_trait(static, name), suits(static, name)
        count = {m["name"]: max((sum(t in static["champions"][u]["traits"] for u in m["units"]) for t in about), default=0)
                 for m in static["meta"]}
        need = min(3, max(2, max(count.values(), default=0)))     # no comp has three: with the emblem, two are three
        for m in static["meta"]:
            n = count[m["name"]]
            if n >= need or n and m["name"] in fit:
                out[m["name"]] += 1
    return out


def about_trait(static, name):
    """The traits an augment is about: its emblem, or whom it makes stronger."""
    e = augments.effect(name)
    out = {*e.get("trait", ()), *e.get("member", ()), *(e["emblem"] if isinstance(e.get("emblem"), list) else ())}
    return out or {t for t in (static["augments"].get(name) or {}).get("traits", ()) if t in name}


def suits(static, name):
    """{comp: 2 core pick, 1 common or built on the trait} for one augment. Empty: it favours no comp in particular."""
    hero = augments.HEROES.get(augments.base(name))
    if hero:                                     # it makes a cheap champion the carry of a comp of its own
        return {hero[0]: 2}
    names = {m["name"] for m in static["meta"]}
    out = Counter({c: k for c, k in SUITS.get(family(name), {}).items() if c in names})
    # An emblem, or an augment about one trait, suits the comps that are built on it
    about, built = about_trait(static, name), {}
    for m in static["meta"]:
        n = Counter(t for u in m["units"] for t in static["champions"][u]["traits"])
        built[m["name"]] = max((n[t] for t in about), default=0)
    added = {m["name"] for m in static["meta"] if m.get("changed")}
    most, named = max((n for c, n in built.items() if c not in added), default=0), bool(out)
    for c, n in built.items():                   # three of them is a side trait, unless no comp has more
        if n >= 4 or n == 3 == most and not named:
            out[c] += 1
    return dict(out)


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
