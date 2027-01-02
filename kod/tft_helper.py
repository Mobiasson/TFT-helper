#!/usr/bin/env python3
"""TFT Item Helper - live companion window. Run start.bat (needs Python 3.10+).

"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from collections import Counter
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Before numpy is loaded: its helper threads wait for work by turning in circles, one for each processor
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import fit as fit_
import pro_path
import suits
import augments as augments_
import lineup
import meta
import mtft
import pros
import set19
from coach import ROLL_LEVEL, coach
import coach as coach_

VERSION = "39"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "riot_data.json")
DDRAGON = "https://ddragon.leagueoflegends.com"
CACHE_HOURS = 12

COMPONENTS = {
    "B": ("TFT_Item_BFSword", "B.F. Sword"),
    "W": ("TFT_Item_RecurveBow", "Recurve Bow"),
    "R": ("TFT_Item_NeedlesslyLargeRod", "Needlessly Large Rod"),
    "T": ("TFT_Item_TearOfTheGoddess", "Tear of the Goddess"),
    "V": ("TFT_Item_ChainVest", "Chain Vest"),
    "N": ("TFT_Item_NegatronCloak", "Negatron Cloak"),
    "G": ("TFT_Item_GiantsBelt", "Giant's Belt"),
    "L": ("TFT_Item_SparringGloves", "Sparring Gloves"),
}
ORDER = "BWRTVNGL"

ROLES = ["adc", "adcaster", "apcaster", "adfighter", "apfighter", "tank"]

# pair: (fallback name, value 0-10 for each role in ROLES order, tags)
ITEMS = {
    "BB": ("Deathblade",          (8, 8, 0, 5, 0, 0), ""),
    "BW": ("Giant Slayer",        (8, 7, 5, 4, 3, 0), "antitank"),
    "BR": ("Hextech Gunblade",    (3, 4, 6, 5, 8, 0), "sustain"),
    "BT": ("Spear of Shojin",     (4, 9, 8, 4, 5, 0), ""),
    "BV": ("Edge of Night",       (4, 3, 1, 8, 4, 2), "armor"),
    "BN": ("Bloodthirster",       (4, 3, 0, 10, 2, 1), "mr sustain"),
    "BG": ("Sterak's Gage",       (1, 1, 0, 9, 2, 2), "hp"),
    "BL": ("Infinity Edge",       (9, 10, 0, 6, 0, 0), ""),
    "WW": ("Red Buff",            (7, 4, 5, 4, 4, 0), "antiheal"),
    "WR": ("Guinsoo's Rageblade", (10, 3, 6, 5, 6, 0), "scaling"),
    "WT": ("Void Staff",          (2, 1, 7, 1, 5, 0), "shred"),
    "WV": ("Titan's Resolve",     (3, 2, 1, 9, 8, 3), "armor"),
    "WN": ("Kraken's Fury",       (9, 3, 0, 5, 0, 0), ""),
    "WG": ("Nashor's Tooth",      (3, 2, 8, 2, 7, 0), ""),
    "WL": ("Last Whisper",        (8, 8, 0, 6, 0, 0), "sunder"),
    "RR": ("Rabadon's Deathcap",  (0, 0, 8, 0, 6, 0), ""),
    "RT": ("Archangel's Staff",   (1, 1, 8, 0, 6, 0), "scaling"),
    "RV": ("Crownguard",          (0, 0, 4, 1, 7, 6), "armor"),
    "RN": ("Ionic Spark",         (0, 0, 0, 1, 5, 7), "mr shred"),
    "RG": ("Morellonomicon",      (0, 0, 7, 0, 5, 1), "antiheal"),
    "RL": ("Jeweled Gauntlet",    (0, 0, 10, 0, 7, 0), ""),
    "TT": ("Blue Buff",           (2, 8, 10, 1, 4, 0), ""),
    "TV": ("Protector's Vow",     (0, 0, 1, 1, 2, 7), "armor"),
    "TN": ("Adaptive Helm",       (1, 4, 6, 2, 5, 6), "mr"),
    "TG": ("Spirit Visage",       (0, 0, 0, 2, 3, 8), "mr sustain"),
    "TL": ("Hand of Justice",     (5, 7, 7, 7, 8, 0), "sustain"),
    "VV": ("Bramble Vest",        (0, 0, 0, 1, 1, 8), "armor"),
    "VN": ("Gargoyle Stoneplate", (0, 0, 0, 1, 1, 10), "armor mr"),
    "VG": ("Sunfire Cape",        (0, 0, 0, 1, 1, 8), "armor antiheal"),
    "VL": ("Steadfast Heart",     (0, 0, 0, 2, 1, 8), "armor"),
    "NN": ("Dragon's Claw",       (0, 0, 0, 1, 1, 8), "mr"),
    "NG": ("Evenshroud",          (0, 0, 0, 1, 1, 7), "mr sunder"),
    "NL": ("Quicksilver",         (6, 4, 4, 6, 6, 0), "mr"),
    "GG": ("Warmog's Armor",      (0, 0, 0, 1, 1, 9), "hp"),
    "GL": ("Striker's Flail",     (5, 6, 6, 5, 5, 0), ""),
    "LL": ("Thief's Gloves",      (5, 5, 5, 5, 5, 4), ""),
}


# What lies on the item bench and is no item: up to which cost a duplicator copies a champion.
# Tiny: I found no text for it, so only 1-costs, which it surely copies
TOOLS = {"Reforger": 0, "Frying Pan": 0, "Tiny Champion Duplicator": 1, "Lesser Champion Duplicator": 3, "Champion Duplicator": 9}
# What a Frying Pan makes with each component: read from its own window in match 2026-12-27 1627, set 19
PAN = {"Needlessly Large Rod": "Arcanist", "Recurve Bow": "Swiftstriker", "B.F. Sword": "Hitmaker", "Sparring Gloves": "Renegade",
       "Tear of the Goddess": "Prodigy", "Giant's Belt": "Frontman", "Chain Vest": "Bodyguard", "Negatron Cloak": "Slayer"}


def pair_key(a, b):
    return "".join(sorted((a, b), key=ORDER.index))


# ------------------------------------------------------------- static data

def http_json(url, headers=None, timeout=60, data=None):
    req = urllib.request.Request(
        url, data=data, headers={"User-Agent": "tft-item-helper", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def role_of(text):
    kind, job = text.split()
    ap = kind == "Magic"
    if job == "Tank":
        return "tank"
    if job in ("Fighter", "Assassin"):
        return "apfighter" if ap else "adfighter"
    if ap:
        return "apcaster"
    return "adcaster" if job == "Caster" else "adc"


def fetch_riot():
    """Icons and augment texts from Riot's Data Dragon."""
    version = http_json(DDRAGON + "/api/versions.json", timeout=20)[0]
    root = f"{DDRAGON}/cdn/{version}"
    out = {"img": {}, "augments": {}}
    for kind in ("champion", "item"):
        for e in http_json(f"{root}/data/en_US/tft-{kind}.json", timeout=40)["data"].values():
            image = (e.get("image") or {})
            pic = image.get("icon") or image.get("full")
            if e.get("name") and pic:
                out["img"].setdefault(e["name"], f"{root}/img/tft-{kind}/{pic}")
    for e in http_json(f"{root}/data/en_US/tft-augments.json", timeout=40)["data"].values():
        if e.get("name"):
            out["augments"][e["name"]] = e.get("description") or ""
    return out


def load_static():
    riot = None
    if os.path.exists(CACHE):
        try:
            with open(CACHE, encoding="utf-8") as f:
                riot = json.load(f)
        except (OSError, ValueError):
            pass
    if riot is None or time.time() - os.path.getmtime(CACHE) > CACHE_HOURS * 3600:
        try:
            riot = fetch_riot()
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump(riot, f)
        except Exception as e:
            print(f"Could not download icons and augments ({e}). "
                  + ("Using saved ones." if riot else "Continuing without them."))
    riot = riot or {"img": {}, "augments": {}}
    # Riot's spelling varies: "Tear Of The Goddess", "Tear of the Goddess"
    pics = {meta.plain(n): u for n, u in reversed(riot["img"].items())}

    def img(n):
        return pics.get(meta.plain(n), "")
    champions, traits = {}, {}
    for line in set19.CHAMPIONS.strip().splitlines():
        name, cost, tr, role, *lock = line.split("|")
        champions[name] = {
            "id": name, "name": name, "cost": int(cost), "traits": tr.split(","),
            "role": role_of(role), "heal": False, "unlock": bool(lock),
            "icon": img(name) or img(name.split(" (")[0])}
        for t in tr.split(","):
            traits[t] = set19.BREAKPOINTS.get(t, [1])
    comps, best = meta.parse(champions, ITEMS)
    learned = pros.builtin(champions, {k: n for k, (n, *_) in ITEMS.items()})
    augments = {}
    for name, desc in riot["augments"].items():
        desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|@[^@]*@", " ", desc)).strip()
        text = f"{name} {desc}"                  # case matters: "Rock" is not "rock"
        augments[name] = {"desc": desc, "traits": sorted(
            t for t in traits if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", text))}
    specials = {}
    for kind, tiers in meta.SPECIALS.items():
        for tier, listed in tiers.items():
            for n in listed.split("|"):
                full = {"radiant": f"Radiant {n}", "emblem": f"{n} Emblem"}.get(kind, n)
                specials[full] = {"name": full, "kind": kind, "tier": tier, "of": n, "icon": img(full),
                                  "users": [u for u in meta.ARTIFACT_USERS.get(n, "").split(",") if u] if kind == "artifact" else [],
                                  "for": meta.ARTIFACT_KIND.get(n) if kind == "artifact" else None}
    out = {"pros": learned, "specials": specials, "boards": meta.boards(champions),
            "version": VERSION, "meta": comps, "best": best, "plans": meta.plans(champions), "metaDate": meta.UPDATED, "set": set19.NUMBER, "setName": set19.NAME, "champions": champions,
            "traits": traits, "augments": augments, "itemValues": {k: dict(zip(ROLES, v)) for k, (_, v, _t) in ITEMS.items()},
            "starTraits": set19.STAR_TRAITS, "collabs": [sorted(c) for c in set19.COLLABS],
            "renamed": set19.RENAMED, "sharedTraits": set19.SHARED_TRAITS,
            "items": {k: {"id": k, "name": n, "icon": img(n), "tags": t.split()}
                      for k, (n, _, t) in ITEMS.items()},
            "tools": {n: img(n) for n in TOOLS if img(n)},
            "components": {k: {"id": k, "name": n, "icon": img(n)}
                           for k, (_, n) in COMPONENTS.items()}}
    mtft.load(out)                               # champions with too few pro games get MetaTFT's builds
    return out


# ----------------------------------------------------------- comp analysis

def traits_info(static, traits):
    """Estimate a board from its trait counts alone: average over the
    champions that carry each trait."""
    ids = []
    traits = {t: n for t, n in traits.items() if t not in static.get("sharedTraits", ())}
    for name, n in traits.items():
        ids += [(c, n) for c in static["champions"].values() if name in c["traits"]]
    group = Counter(t for c, _ in ids for t in c["traits"] if t in traits)
    dmg, tank, heal, total = {"ad": 0.0, "ap": 0.0}, 0.0, 0.0, 0.0
    for c, n in ids:
        w = n / max(1, group[next(t for t in c["traits"] if t in traits)])
        # champions sharing several of the shown traits are far more likely
        w *= sum(t in traits for t in c["traits"]) ** 2
        total += w
        if c["role"] == "tank":
            tank += w
        else:
            dmg["ap" if c["role"].startswith("ap") else "ad"] += w
        heal += w if c["heal"] else 0
    hit = dmg["ad"] + dmg["ap"]
    return {"ap": dmg["ap"] / hit if hit else 0.5, "tank": tank / total if total else 0.0,
            "heal": heal / total if total else 0.0, "size": len(ids)}


def lobby_threat(static, opponents):
    """What you face on average. An opponent marked as next counts four times."""
    tot = ap = tank = heal = 0.0
    for o in opponents:
        if o.get("dead") or not o.get("traits"):
            continue
        info = traits_info(static, o["traits"])
        if not info["size"]:
            continue
        w = 4.0 if o.get("next") else 1.0
        tot += w
        ap += w * info["ap"]
        tank += w * info["tank"]
        heal += w * info["heal"]
    if not tot:
        return {"known": False, "ap": 0.5, "tank": 0.35, "heal": 0.3}
    return {"known": True, "ap": ap / tot, "tank": tank / tot, "heal": heal / tot}


# -------------------------------------------------------- item suggestions

def score_item(key, unit, threat, team_ap):
    """Return (score, reasons) for an item on one unit."""
    base = ITEMS[key][1][ROLES.index(unit["role"])]
    if base <= 0:
        return 0.0, []
    tags = ITEMS[key][2].split()
    s, why = float(base), []
    if threat["known"]:
        lean = (threat["ap"] - 0.5) * 2          # -1 all AD .. +1 all AP
        weight = 3.0 if unit["role"] == "tank" else 1.0
        if "mr" in tags and "armor" not in tags:
            s += weight * lean
            if lean > 0.2:
                why.append(f"lobby is {threat['ap']:.0%} magic damage")
        if "armor" in tags and "mr" not in tags:
            s -= weight * lean
            if lean < -0.2:
                why.append(f"lobby is {1 - threat['ap']:.0%} physical damage")
        beef = max(0.0, threat["tank"] - 0.3) * 5
        if beef > 0.3 and ("antitank" in tags or "shred" in tags or "sunder" in tags):
            s += beef
            why.append("opponents are tank-heavy")
        if threat["heal"] > 0.4 and "antiheal" in tags:
            s += 1.5
            why.append("cuts opponents' healing")
    if "shred" in tags:
        s += (team_ap - 0.5) * 2
    if "sunder" in tags:
        s -= (team_ap - 0.5) * 2
    s *= 1 + 0.04 * unit["cost"]
    if unit.get("carry"):
        s *= 1.35
        why.insert(0, "your main carry")
    return max(s, 0.0), why


TEAM_TAGS = ("antiheal", "shred", "sunder")


def holders(static, board, builds, goal):
    """Who carries the items for a pro item holder I don't have yet: my main
    carry or tank, if it deals the same damage and has no pro items itself."""
    ch, have, out = static["champions"], {b["id"] for b in board}, {}
    for b in board:
        role = b.get("role") or ch[b["id"]]["role"]
        if b["id"] in builds or not (b["carry"] or b["tank"]):
            continue
        for u in goal["builds"]:
            want = ch[u]["role"]
            same = (role == "tank") == (want == "tank") and role[:2] == want[:2]
            if u not in have and same and len(goal["builds"][u]) >= 2:
                out[b["id"]] = u
                break
    return out


FITS = 2               # so many champions of a role wear an item in pro builds before it goes on another


def proven(static):
    """{role: the items pros really put on that kind of champion}. Dragon's Claw looks as good
    as Crownguard on paper, but no pro build has the first and every third tank wears the second."""
    kept = static["pros"].get("proven")
    if kept is None:
        worn = {}
        for builds in (static["pros"]["builds"], *(m["builds"] for m in static["meta"])):
            for u, ks in builds.items():
                if len(ks) > 1:
                    worn.setdefault(static["champions"][u]["role"], Counter()).update(ks)
        kept = static["pros"]["proven"] = {r: {k for k, n in c.items() if n >= FITS and ITEMS[k][1][ROLES.index(r)] >= 5} for r, c in worn.items()}
    return kept


OFTEN = .15                       # worn by about one in seven pros who put items on him: then it may go on him. Our own number


def likes(static, u, role=None):
    """{item: share of pros who put it on this champion}, best first. With few games it leans on
    what others with the same job wear. role: the job he does in this game."""
    worn, role = static["pros"].get("worn") or {}, role or static["champions"][u]["role"]
    kept = static["pros"].setdefault("likes", {})
    if (u, role) not in kept and role == static["champions"][u]["role"] and u not in meta.PRO and static.get("mtft", {}).get(u, {}).get("build"):
        kept[u, role] = mtft.likes(static["mtft"][u])
    if (u, role) not in kept:
        at, mine = ROLES.index(role), worn.get(u) or {"": 0}
        same = [worn[x] for x in worn if x in static["champions"] and static["champions"][x]["role"] == role]
        total = sum(w[""] for w in same) or 1
        out = {}
        for k, (_, values, _) in ITEMS.items():
            n, own = mine[""], mine.get(k, 0)
            # Some tanks are played as a carry now and then: that only counts when it is common
            if k == "LL" or values[at] < (5 if role == "tank" else 3) and not (n >= 100 and own >= .25 * n):
                continue
            out[k] = (own + 25 * sum(w.get(k, 0) for w in same) / total) / (n + 25)
        kept[u, role] = dict(sorted(out.items(), key=lambda x: -x[1]))
    return kept[u, role]


def without(static, banned):
    """The same data without these items in anybody's build."""
    if not banned:
        return static
    kept = static.setdefault("without", {})
    if banned not in kept or kept[banned]["learned"] is not static["pros"]:
        cut = lambda table: {u: [k for k in ks if k not in banned] for u, ks in table.items()}
        best, table = cut(static["best"]), static.get("mtft", {})
        # A banned item leaves its place to the next best one
        spare = lambda u: [k for k, _, gain in table[u]["items"] if gain >= 0 and k not in banned] if u in table else []
        builds = {u: list(dict.fromkeys([*ks, *spare(u)]))[:len(static["pros"]["builds"][u])]
                  for u, ks in cut(static["pros"]["builds"]).items()}
        kept[banned] = {**static, "banned": banned, "learned": static["pros"], "best": best, "pros": {**static["pros"], "builds": builds}}
    return kept[banned]


def shredders(static, goal, chosen):
    """Evenshroud lowers armor and Ionic Spark magic resist: worth nothing without a carry who
    does that damage. So the ones that no carry of the comp I locked in has a use for."""
    does = {static["champions"][u]["role"][:2] for u in {goal["carry"], *goal["builds"]}
            if static["champions"][u]["role"] != "tank"} if chosen else set()
    return frozenset(k for k, kind in (("NG", "ad"), ("RN", "ap")) if kind not in does)


def okay_items(static, board, goal, hold, second, early, late):
    """What may be built now although it isn't the perfect item: {champion: items}. Only on
    somebody with a job: my carry and tank, the second ones and the comp's item holders if they
    are in the comp, and who stands in for them. late: also the rest of the comp, who stay to
    the end. Whoever else happens to stand there gets nothing. And only what pros often put on
    them."""
    ch, mine, out = static["champions"], {u["id"] for u in goal["units"]}, {}
    for b in board:
        u = b["id"]
        if not (u in hold or b["tank"] or b.get("chosen") or b["carry"] and early
                or u in mine and (late or u in goal["builds"] or u in second.values())):
            continue
        for_ = hold.get(u, u)                    # a stand-in builds for the one he stands in for
        role = ch[for_]["role"] if for_ != u else b["role"] or ch[u]["role"]
        out[u] = {k for k, x in likes(static, for_, role).items() if x >= OFTEN and k not in static.get("banned", ())} | {
            *(goal["builds"].get(for_) or static["pros"]["builds"].get(for_, ()))}
    return out


def wanted_later(static, board, goal, hold=()):
    """What the late-game board still needs, best first: [(item, champion)] for
    the comp's item holders I don't have yet. Items already held for them don't
    count again. hold: who has a stand-in already, he gets his items there."""
    mine, have = {u["id"] for u in goal["units"]}, {b["id"] for b in board}
    held = Counter(k for b in board if b["id"] not in mine for k in b["items"])
    out = []
    for u in sorted(goal["builds"], key=lambda u: u != goal["carry"]):
        for k in goal["builds"][u] if u not in have and u not in hold else ():
            if held[k]:
                held[k] -= 1
            else:
                out.append((k, u))
    return out


STANDIN = .8           # an item on a stand-in counts this much of one on the comp's own. Our own number
LAST = 20              # health from which only this fight counts: no planning for who isn't here. Our own number
PILE = 6               # from so many loose components on none waits for its other half. Our own number
HOLDS_WELL = 4         # value in ITEMS from which an item still helps whoever only holds it. Our own number


def later_item(static, board, comps, goal, field, skip, loose=False, want=None):
    """An item for a champion of the comp I don't have yet, on somebody who has no items of
    his own to wait for. He gives it back when he is sold or with an Item Remover. field: who
    fights now, or None. loose: also on somebody it doesn't help now. want: what is wanted, [(item, champion)] best first."""
    ch, mine = static["champions"], {*goal["builds"], *(b["id"] for b in board if b["tank"])}
    who = [b for b in board if b["id"] not in mine and b["id"] not in skip and len(b["items"]) < 3
           and "LL" not in b["items"] and (field is None or b["id"] in field)]
    best = None
    for n, (key, u) in enumerate(wanted_later(static, board, goal) if want is None else want):
        need = Counter(key)
        if key == "LL" or any(comps.get(c, 0) < x for c, x in need.items()):
            continue
        for b in who:
            job = b["role"] or ch[b["id"]]["role"]
            fits = ITEMS[key][1][ROLES.index(job)]
            # A tank item on a tank and a damage item on somebody who deals damage, always
            if key in b["items"] or (job == "tank") != (ch[u]["role"] == "tank") or fits < HOLDS_WELL and not loose:
                continue
            # The missing champions' order first, then who holds for him already, then who uses it best until then
            row = (-n, sum(likes(static, u).get(k, 0) >= OFTEN for k in b["items"]), fits + (2 if b["count"] >= 3 else 0) + len(b["items"]), b["id"])
            if best is None or row > best[0]:
                best = row, {"item": key, "unit": b["id"], "score": 0.0, "for": u, "why": [f"for {ch[u]['name']} later"]}
    return [best[1]] if best else []


def beyond(comps, planned):
    """The components that no planned item waits for: of each one that lacks a half, the
    half I have is set aside."""
    left = Counter(comps)
    for k in planned:
        have = next((c for c in k if left[c]), None)
        if not Counter(k) - left:
            left -= Counter(k)
        elif have:
            left[have] -= 1
    return {c: n for c, n in left.items() if n}


def storing(static, board, goal, shown):
    """{champion: who his items are for}: somebody outside the comp who wears what
    an item holder of the comp still lacks."""
    mine, wears = {u["id"] for u in goal["units"]}, {b["id"]: b["items"] for b in board}
    out = {}
    for b in board:
        if b["items"] and b["id"] not in mine and b["id"] not in shown:
            for u in sorted(goal["builds"], key=lambda u: u != goal["carry"]):
                if len(wears.get(u, ())) < 3 and set(b["items"]) & (set(goal["builds"][u]) - set(wears.get(u, ()))):
                    out[b["id"]] = u
                    break
    return out


def pan_tip(static, board, goal, spare):
    """[(what, why)]: the emblem that finishes a trait step on my board, and in the comp if I have
    one, from a component nobody needs. On somebody who stays, not on the carry: his places are for items."""
    ch, best = static["champions"], None
    ids, stay = [b["id"] for b in board], [u["id"] for u in goal["units"]] if goal else []
    many = lambda t, team: sum(t in ch[u]["traits"] for u in team)
    for c in sorted(spare):
        name = static["components"][c]["name"]
        t = PAN.get(name)
        if not spare[c] or t not in static["traits"]:
            continue
        steps = lineup.points(static, t)
        n = many(t, ids)
        now, later = (steps[min(15, k + 1)] - steps[min(15, k)] for k in (n, many(t, stay)))
        who = [b for b in board if t not in ch[b["id"]]["traits"] and len(b["items"]) < 3 and not b["carry"] and (not stay or b["id"] in stay)]
        if now <= .6 or not who:                 # a step only one champion reaches is no reason
            continue
        b = max(who, key=lambda b: (b["count"] >= 3, ch[b["id"]]["cost"], -len(b["items"]), b["id"]))
        if best is None or now + later > best[0]:
            best = now + later, (f"Build {t} Emblem on {ch[b['id']]['name']}", f"Frying Pan and {name}. That makes {n + 1} {t} on your board")
    return [best[1]] if best else []


def wanted_now(static, board, builds, comps):
    """The items my carry and main tank can get from the loose components today: those are no spare parts."""
    left, out = Counter(comps), []
    for b in sorted(board, key=lambda b: (not b["carry"], not b["tank"])):
        if (b["carry"] or b["tank"]) and "LL" not in b["items"]:
            often = [k for k, x in likes(static, b["id"], b["role"]).items() if x >= OFTEN]
            for k in dict.fromkeys([*(builds.get(b["id"]) or ()), *often]):
                if len(b["items"]) + sum(u == b["id"] for u, _ in out) < 3 and k not in b["items"] and k not in static.get("banned", ()) and not Counter(k) - left:
                    left -= Counter(k)
                    out.append((b["id"], k))
    return [k for _, k in out]


def tool_tips(static, lying, board, goal, spare, idle):
    """[(what to do, why)] for the Reforger and duplicators on my item bench. A duplicator is
    for the copy that makes a star, on somebody who stays. idle: nothing can be built."""
    ch, have, out = static["champions"], Counter(k[1:] for k in lying if k and k[0] == "x"), []
    stay = {u["id"] for u in goal["units"]} if goal else set()
    for n in sorted(have, key=TOOLS.get):
        if n == "Reforger":
            if idle and spare:
                c = max(spare, key=lambda c: (spare[c], c))
                name = static["components"][c]["name"]
                one = f"one {name}" if spare[c] > 1 else f"the {name}"
                out.append((f"Use the Reforger on {one}", f"Your carry's items don't need it. It turns into another component"))
            continue
        if n == "Frying Pan":
            out += pan_tip(static, board, goal, spare)
            continue
        # Saved for the last missing copy of an upgrade that matters: the 3-star of the carry or the main
        # tank, or a 4-cost carry's 2-star in a comp that doesn't reroll
        who = [b for b in board if ch[b["id"]]["cost"] <= TOOLS[n]
               and (b["carry"] or b["tank"] or goal and b["id"] == goal["carry"])
               and (b["count"] < 9 <= b["count"] + have[n]
                    or ch[b["id"]]["cost"] == 4 and b["carry"] and not (goal and goal.get("roll")) and b["count"] < 3 <= b["count"] + have[n])]
        if who:
            b = max(who, key=lambda b: (b["id"] == goal["carry"] if goal else b["carry"], b["count"] >= 6, ch[b["id"]]["cost"], b["id"]))
            out.append((f"Use the {n} on {ch[b['id']]['name']}", f"That makes a {3 if b['count'] >= 6 else 2}-star {ch[b['id']]['name']}"))
    return out


def item_rows(static, board, goal, second, hold, stores, fights, picks={}):
    """Whose items to show: {"carry": [...], "tank": [...]}. Who fights and wears most comes first,
    everybody with items is in, and who is only planned comes last, marked later. goal: the comp
    I still plan for, or None. for: whose items he holds."""
    ch, out = static["champions"], {"carry": [], "tank": []}
    here = {b["id"] for b in board}
    for b in sorted(board, key=lambda b: (b["id"] not in picks.values(), bool(fights) and b["id"] not in fights, -len(b["items"]), not (b["carry"] or b["tank"]),
                                          b["id"] not in second.values(), -ch[b["id"]]["cost"], b["id"])):
        job = "tank" if (b["role"] or ch[b["id"]]["role"]) == "tank" else "carry"
        if b["items"] or b["carry"] or b["tank"] or b["id"] in second.values() or b["id"] in picks.values():
            out[job].append({"id": b["id"], "later": False, "for": stores.get(b["id"]) or (hold.get(b["id"]) if job == "carry" else None)})
    for u in sorted(goal["builds"], key=lambda u: u != goal["carry"]) if goal else ():
        job = "tank" if ch[u]["role"] == "tank" else "carry"
        if u not in here and not any(x["later"] for x in out[job]) and (u == goal["carry"] or job == "tank" and not any(len(b["items"]) > 1 and b["id"] in {x["id"] for x in out[job]} for b in board)):
            out[job].append({"id": u, "later": True, "for": None})
    for job, u in picks.items():                 # my own choice shows also before he is here
        if u not in here:
            out[job] = [x for x in out[job] if not x["later"]] + [{"id": u, "later": True, "for": None}]
    return out


def second_ones(static, game, board, goal, hold):
    """My second carry and second tank: {"carry": champion, "tank": champion}.
    From the champions I have. Items already on him, a place in the comp, stars
    and cost decide, and he stays unless another is clearly better."""
    ch, mine, out = static["champions"], {u["id"] for u in goal["units"]}, {}
    pros = static["pros"]["builds"]

    def worth(b):
        u = b["id"]
        listed = len(goal["builds"].get(u, ()))
        return (3 * len(b["items"]) + (3 if u in mine else 0) + min(listed, 2)
                + ch[u]["cost"] * (1.6 if b["count"] >= 9 else 1.3 if b["count"] >= 3 else 1)
                + (1.5 if game.second.get(job) == u else 0))
    for job in ("carry", "tank"):
        rows = [b for b in board if not b["carry"] and not b["tank"] and b["id"] not in hold
                and ((b["role"] or ch[b["id"]]["role"]) == "tank") == (job == "tank")
                and (len(pros.get(b["id"], ())) > 1 or len(static["best"].get(b["id"], ())) > 1)]
        # Not somebody I'm about to replace, as long as there is one of the comp
        rows = [b for b in rows if b["id"] in mine or b["items"]] or rows
        # Where pros really fill a second one, it is that champion and nobody else, also while
        # they aren't here: wearing an item doesn't make anybody else the second carry
        real = {u for u in meta.FULL.get(goal["name"], {}) if (ch[u]["role"] == "tank") == (job == "tank")
                and u != goal["carry"] and not any(b["id"] == u and (b["carry"] or b["tank"]) for b in board)}
        if real:
            rows = [b for b in rows if b["id"] in real]
        if rows:
            out[job] = max(rows, key=lambda b: (worth(b), b["id"]))["id"]
    game.second = out
    return out


FEW = 40               # pro games with him below which his items say little. Our own number


def lookup(static):
    """{champion: his best three items, what else is good on him, and where that comes from}, for the search.
    The same builds the tips use. From few games there is no alternative to name, and a champion nobody has
    enough games with says so instead of guessing."""
    out, builds, table = {}, static["pros"]["builds"], static.get("mtft") or {}
    for u in static["champions"]:
        t = table.get(u) or {}
        wide = u not in meta.PRO and bool(t.get("build"))      # MetaTFT's ranked games stand in for too few pro games
        games = (static["pros"].get("worn", {}).get(u) or {}).get("", 0)
        enough = wide or games >= FEW
        bad = {k for k, _, gain in t.get("items", ()) if gain <= -.1}
        often = [k for k, n in likes(static, u).items() if k not in bad and n >= .1]
        best = list(dict.fromkeys([*(builds.get(u) or static["best"].get(u) or ()), *often]))[:3]
        out[u] = {"best": best if enough else [], "games": games, "from": "mtft" if wide else "pros",
                  "more": [k for k in often if k not in best][:5] if enough else []}
    return out


def full_build(static, goal, u):
    """Three items for a second carry or tank: the comp's own first, then what
    pros put on him most."""
    rows = [*goal["builds"].get(u, ()), *static["pros"]["builds"].get(u, ()), *static["best"].get(u, ())]
    return list(dict.fromkeys(rows))[:3]


def suggest(static, board, comps, opponents, builds=None, width=250, strict=False, only=None, standins=()):
    """Beam search for the best full set of items from the held components.
    strict: only items that are in the pro builds. only: {champion: items that
    may go on him}, and nobody else gets any."""
    threat = lobby_threat(static, opponents)
    units = []
    for b in board:
        ch = static["champions"].get(b.get("id"))
        if not ch:
            continue
        role = b.get("role") if b.get("role") in ROLES else ch["role"]
        units.append({**ch, "role": role, "carry": bool(b.get("carry")),
                      "tank": bool(b.get("tank")),
                      "items": [i for i in b.get("items") or [] if i in ITEMS][:3]})
    dealers = [u for u in units if u["role"] != "tank"]
    dw = sum(u["cost"] * (2 if u["carry"] else 1) for u in dealers)
    team_ap = (sum(u["cost"] * (2 if u["carry"] else 1) for u in dealers
                   if u["role"].startswith("ap")) / dw) if dw else 0.5
    hand = []
    for c in ORDER:
        try:
            hand += [c] * max(0, min(12, int(comps.get(c, 0))))
        except (TypeError, ValueError):
            pass
    hand = hand[:12]

    table = {}
    for key in static["items"]:
        for i, u in enumerate(units):
            s, why = score_item(key, u, threat, team_ap)
            if strict and key not in (builds or {}).get(u["id"], ()):
                continue
            if only is not None and key not in only.get(u["id"], ()):
                continue
            if key in u["items"]:                # he has it: a second one is in no build I know
                continue
            if key in (builds or {}).get(u["id"], ()):
                s, why = max(s, 6) + 4, ["pro item"] + why
            if not (u["carry"] or u["tank"]):    # carry and main tank come first
                s *= 0.6
            elif u["id"] in standins:            # whoever stays in the comp comes before who only holds items
                s *= STANDIN
            if s > 0:
                table[key, i] = (s, why)

    def marginal(key, i, held, team):
        s = table[key, i][0]
        if key == "LL":                          # takes the whole unit
            if held:
                return 0.0
        elif "LL" in held:
            return 0.0
        for t in static["items"][key]["tags"]:
            if t in TEAM_TAGS:
                s += 1.5 if team.get(t, 0) == 0 else -2.0 * team[t]
        return s

    start_items = tuple(tuple(u["items"]) for u in units)
    start_team = Counter(t for u in units for k in u["items"]
                         for t in ITEMS[k][2].split() if t in TEAM_TAGS)
    beam = [(0.0, tuple(hand), start_items, ())]
    best = beam[0]
    while beam and units:
        nxt = {}
        for total, left, held, made in beam:
            if len(left) < 2:
                continue
            team = start_team + Counter(t for k, _ in made for t in ITEMS[k][2].split()
                                        if t in TEAM_TAGS)
            seen = set()
            for a in range(len(left)):
                for b in range(a + 1, len(left)):
                    key = pair_key(left[a], left[b])
                    if key in seen or key not in static["items"]:
                        continue
                    seen.add(key)
                    rest = left[:a] + left[a + 1:b] + left[b + 1:]
                    for i in range(len(units)):
                        if len(held[i]) >= 3 or (key, i) not in table or key in held[i]:
                            continue
                        gain = marginal(key, i, held[i], team)
                        if gain <= 1.5:
                            continue
                        h = list(held)
                        h[i] = tuple(sorted(held[i] + (key,)))
                        state = (rest, tuple(h))
                        cand = (total + gain, rest, tuple(h), made + ((key, i),))
                        if state not in nxt or nxt[state][0] < cand[0]:
                            nxt[state] = cand
        beam = sorted(nxt.values(), key=lambda x: -x[0])[:width]
        if beam and beam[0][0] > best[0]:
            best = beam[0]

    def out(key, i):
        s, why = table[key, i]
        return {"item": key, "unit": units[i]["id"], "score": round(s, 1),
                "why": why or [f"strong on {units[i]['role']}"]}

    plan = sorted((out(k, i) for k, i in best[3]), key=lambda x: -x["score"])

    # The best items for every unit, whatever components are held
    per_unit, used, team = {}, Counter(k for u in units for k in u["items"]), start_team.copy()
    for i, u in sorted(enumerate(units), key=lambda x: (not x[1]["carry"], not x[1]["tank"],
                                                        -x[1]["cost"])):
        held, picks = list(u["items"]), []
        for k in (builds or {}).get(u["id"], ()):    # proven items first
            if len(held) < 3 and k not in held and (k, i) in table:
                held.append(k)
                picks.append(out(k, i))
                used[k] += 1
                team.update(t for t in static["items"][k]["tags"] if t in TEAM_TAGS)
        while len(held) < 3:
            opts = [(marginal(k, i, held, team) * 0.85 ** used[k], k) for k in static["items"]
                    if (k, i) in table and k not in held and k != "LL"]
            if not opts or max(opts)[0] <= 1.5:
                break
            k = max(opts)[1]
            held.append(k)
            picks.append(out(k, i))
            used[k] += 1
            team.update(t for t in static["items"][k]["tags"] if t in TEAM_TAGS)
        per_unit[u["id"]] = picks

    # Which component to take next (carousel)
    wants = []
    if units:
        for c in COMPONENTS:
            gains = []
            for other in set(best[1]) | {None}:
                keys = [pair_key(c, other)] if other else [
                    # never ask for the half I hold while the other is missing
                    pair_key(c, x) for x in COMPONENTS if x == c or c not in hand or x in hand]
                for key in keys:
                    if key not in static["items"]:
                        continue
                    for i in range(len(units)):
                        if (key, i) in table and len(best[2][i]) < 3:
                            g = marginal(key, i, best[2][i], start_team)
                            gains.append((g * (1 if other else 0.7), key, i))
            if gains:
                g, key, i = max(gains)
                if g > 0:
                    wants.append({"component": c, "item": key, "unit": units[i]["id"],
                                  "score": round(g, 1)})
    wants.sort(key=lambda x: -x["score"])

    return {"threat": threat, "plan": plan, "wants": wants[:3], "units": per_unit}


# ------------------------------------------------------- open comp, augments

def main_traits(static, traits):
    """The traits a board is really built around."""
    out, stars = {}, static.get("starTraits", ())
    traits = {t: (n + 1) // 2 if t in stars else n for t, n in traits.items()
              if t not in static.get("sharedTraits", ())}
    for name, n in traits.items():
        steps = [x for x in static["traits"].get(name, []) if x <= n]
        if steps and n >= 3:
            out[name] = n
    if not out:
        out = {n: c for n, c in traits.items() if c >= 2}
    top = max(out.values(), default=0)
    return {n for n, c in out.items() if c >= top - 1}


TIER_SCORE = {"S": 2.2, "A": 1.5, "B": 0.8, "C": 0.2, "D": -0.4}


def item_fit(static, comp, items):
    """How well the finished damage items I already have suit a comp: pros pick
    the comp by its carry's items, and items can't be taken back."""
    ch, s = static["champions"], 0.0
    dealers = [set(b) for u, b in comp_builds(static, comp).items() if ch[u]["role"] != "tank"]
    for k in items:
        rank = next((n for n, b in enumerate(dealers) if k in b), None)
        s += -.7 if rank is None else 1.3 if rank == 0 else .7
    return s




def comp_builds(static, m):
    """The comp's item holders with the items pros use most on them now. A
    lone item is there for its effect on the team, so that one stays."""
    now = static["pros"]["builds"]
    return {u: now.get(u, b) if len(b) > 1 else b for u, b in m["builds"].items()}


# Which comp strong players ended with from a board and components like mine (pro_path.py, 591 boards). In
# picking the comp a player ended with it beat my own points by 4 to 7 per cent of cases. In 200
# simulated matches it placed .22 worse (within chance), so it gets the lightest weight that helps
PATH = 1


def pro_way(game, rnd, owned):
    """{comp: log probability, the least likely held at -8}"""
    with game.lock:
        on = sorted(u for u in (game.team or ()) if u in owned)
        worn = [k for u in game.units.values() for k in u["items"]]
        parts = Counter({k: v for k, v in (game.components or {}).items()})
    for k in worn:
        parts.update(k if len(k) == 2 else ())
    lp = pro_path.logp(rnd or (2, 1), owned, on, parts, worn)
    return {n: round(max(-8, v), 1) for n, v in lp.items()}


def taken_copies(opponents, upgrades, faced=None):
    """({champion: players who have it}, {champion: copies they have at least}). A champion
    on a board is one copy; a 2-star (the game's note, or seen in a fight) three, a 3-star nine."""
    players, copies = Counter(), Counter()
    for o in opponents:
        if o["dead"]:                            # his champions went back to the shop
            continue
        theirs = {u: 1 for u in o["units"]}
        for seen in (upgrades, faced or {}):
            for u, n in seen.get(o["name"], {}).items():
                theirs[u] = max(theirs.get(u, 0), 3 ** (n - 1))
        players.update(theirs.keys())
        copies.update(theirs)
    return players, dict(copies)


def whom_to_scout(opponents, comp, upgrades, now):
    """The player whose board matters most to look at now, or "": first those who play what
    I play and weren't seen for two minutes, then those not seen, then old readings."""
    core = {u["id"] for u in comp["units"]} if comp else set()
    def rank(o):
        age = now - o["seen"] if o["seen"] else None
        mine = o["name"] in (comp or {}).get("clash", ()) or comp and comp["carry"] in upgrades.get(o["name"], {}) \
            or len(core & set(upgrades.get(o["name"], {}))) >= 2
        if mine and (age is None or age > 120):
            return 0, -(age or 1e9)
        if age is None:
            return 1, 0
        return (2, -age) if age > 240 else None
    due = sorted((rank(o), i, o["name"]) for i, o in enumerate(opponents) if not o["dead"] and rank(o))
    return due[0][2] if due else ""


def rank_comps(static, owned, opponents, stage=2, bench=(), traits=None, items=(), pull=None, path=None):
    """The pro sheet's comps ordered for this game: high tier, close to what
    I already have, and not being played by the people I scouted. What I have
    weighs more every stage, because switching late costs too much. Champions
    on the bench say less than the ones I play and the traits they give me.
    pull: suits.pull, for the augments I took."""
    traits, shared_traits = traits or {}, set(static.get("sharedTraits", ()))
    commit = {3: 1.2}.get(stage, .6 if stage < 3 else 2.0)
    out = []
    rivals = [o for o in opponents if o["traits"] and not o["dead"]]
    for m in static["meta"]:
        counts = Counter(t for u in m["units"] for t in static["champions"][u]["traits"])
        top = max(counts.values())               # small side traits don't make a clash
        core = {t for t, n in counts.items() if n >= max(3, top - 1)}
        rows = [r for r in active_traits(static, counts) if r["tier"] and r["count"] > 1]
        have = [u for u in m["units"] if u in owned]
        worth, place = pros.value(static["pros"], m["name"], m["value"])
        if m.get("changed"):                     # rebuilt for an augment: pros' results are for another board
            worth, place = 2.0, None
        score = 1.2 * worth - 1.2                 # what pros get with it, then what their lists say
        score += commit * (sum((0.8 + 0.25 * min(owned[u] - 1, 5)) * (.35 if u in bench else 1) for u in have)
                           + (1.5 if m["carry"] in owned else 0) * (.35 if m["carry"] in bench else 1)
                           + .5 * sum(min(n, counts[t]) - 1 for t, n in traits.items()
                                      if n >= 2 and counts[t] >= 2 and t not in shared_traits))
        score += item_fit(static, m, items)
        score += PATH * (path or {}).get(m["name"], 0)
        score += 1.2 / lineup.FIT * (pull or {}).get(m["name"], 0)     # as much against a tier as in lineup.directions
        if stage >= 4 and len(have) < 2:
            score -= 2                           # too late to start from nothing
        if stage >= 3 and m["carry"] not in owned and static["plans"][m["name"]]["style"].startswith("reroll"):
            score -= 1.5 * (stage - 2)           # needs nine copies of a champion I don't have one of, later every stage
        # One rival is normal and rarely worth leaving a comp for. From two on
        # the copies run out, most of all for comps that need 3-stars.
        clash, same, met, theirs = [], 0, Counter(), set()     # met, theirs: why they are in my way
        for o in rivals:
            shared = set(o["units"]) & set(m["units"])
            if m["carry"] in o["units"] or len(shared) >= 4:
                clash.append(o["name"])
                same += 1
                theirs |= (shared if len(shared) >= 4 else set()) | ({m["carry"]} & set(o["units"]))
            elif core & main_traits(static, o["traits"]):
                met.update(core & main_traits(static, o["traits"]))
                clash.append(o["name"])
                score -= 0.6
        score -= (min(same, 1) * 0.6 + max(0, same - 1) * 1.8) * (
            1.3 if static["plans"][m["name"]]["style"].startswith("reroll") else 1)
        style = static["plans"][m["name"]]["style"]
        rollfor = [u for u in static["plans"][m["name"]]["roll"] if owned.get(u, 0) < 9] if style.startswith("reroll") else []
        out.append({"name": m["name"], "roll": static["plans"][m["name"]].get("roll_level") or ROLL_LEVEL[style] if rollfor else None,
                    "rollfor": rollfor, "tier": m["tier"], "place": place, **({"games": 0, "win": None, "top4": None, "changed": True} if m.get("changed") else pros.rates(static["pros"], m["name"])), "rivals": same, "carry": m["carry"], "core": m["units"],
                    "traits": rows[:4], "clash": clash, "met": dict(met), "theirs": sorted(theirs), "score": round(score, 2),
                    "builds": comp_builds(static, m), "have": len(have),
                    "units": [{"id": u, "owned": u in owned} for u in m["units"]]})
    out.sort(key=lambda c: -c["score"])
    return out


def own_plan(static, comp):
    return {"style": "fast8", "stages": [],
            "roll": [u["id"] for u in comp["units"] if u["owned"]][:3]}


def looks_like(static, units):
    """Name the meta comp an opponent seems to be heading for."""
    best = max(static["meta"], key=lambda m: (len(set(units) & set(m["units"]))
                                              + (m["carry"] in units), TIER_SCORE[m["tier"]]))
    shared = len(set(units) & set(best["units"]))
    return best["name"] if shared >= 3 and shared * 2 >= len(units) else ""


def still_needs(static, goal, board, builds, hold, loose=(), here_only=False):
    """What my item holders still need, most urgent first: [(worth, item, champion, is he on my
    board)]. The first carry comes first, then the first tank, then the rest of the comp, whom I
    may not have yet. loose: finished items that wait on my item bench. The worths are our own."""
    plan, on = {u["id"] for u in goal["units"]}, {b["id"]: b for b in board}
    spare, out = Counter(loose), []
    lead = lambda u: 1.0 if on[u]["carry"] else .9 if on[u]["tank"] else .7
    who = [(lead(u), u, True) for u in on if u in builds and (u in plan or u in hold or on[u]["carry"] or on[u]["tank"])]
    # Somebody for whom a stand-in already holds the items needs nothing twice
    if not here_only:                            # late, or in a comp nobody chose, nobody is planned for who isn't here
        who += [(.75 if u == goal["carry"] else .5, u, False) for u in goal["builds"] if u not in on and u not in hold.values()]
    for w, u, here in sorted(who, key=lambda x: -x[0]):
        worn = on[u]["items"] if here else []
        if "LL" in worn:                         # Thief's Gloves take all three places
            continue
        left = [k for k in builds.get(u) or goal["builds"].get(u) or () if k not in worn and (k != "LL" or not worn)]
        for n, k in enumerate(left[:3 - len(worn)]):
            if spare[k]:
                spare[k] -= 1
            else:
                out.append((w * (1 - .12 * n), k, u, here))
    return sorted(out, key=lambda x: -x[0])


def rate_items(static, offered, goal, board, builds, hold, hand, loose=(), others=(), fights=None, here_only=False):
    """What an anvil offers (components, finished items, artifacts, radiants, emblems), best
    first: what finishes an item that somebody in my comp still needs, with who will wear it.
    hand: my loose components. others: further comps I could still go for. fights: who stands on
    my board, or None when I can't tell."""
    ch, name_of = static["champions"], lambda k: static["items"][k]["name"]
    needs, banned = still_needs(static, goal, board, builds, hold, loose, here_only), static.get("banned", ())
    plan = Counter(t for u in goal["units"] for t in ch[u["id"]]["traits"])
    by_name = {i["name"]: k for k, i in static["items"].items()}
    parts = {c["name"]: k for k, c in static["components"].items()}
    # Items I can already build are as good as made: what they take isn't there for another
    rest, made = Counter(hand), set()
    for _, k, u, _here in needs:
        if not Counter(k) - rest:
            rest -= Counter(k)
            made.add((k, u))
    free = {b["id"]: b for b in board if len(b["items"]) < 3 and "LL" not in b["items"]}
    fights = {b["id"] for b in board if b["carry"] or b["tank"]} | set(fights or free)
    holders_ = [u for u in dict.fromkeys(u for _, _k, u, _h in needs) if u in free or u not in {b["id"] for b in board}]
    # Who else could wear something: the carry and tank first, then the rest of my comp, then whoever fights
    lead = lambda u: 0 if free[u]["carry"] else 1 if free[u]["tank"] or u in hold else 2 if u in plan_ else 3
    plan_, good = {u["id"] for u in goal["units"]}, proven(static)
    rank = sorted((u for u in free if ch[u]["cost"] and u in fights), key=lambda u: (lead(u), -free[u]["count"], -ch[u]["cost"]))
    later = lambda u, here: ch[u]["name"] + ("" if here else " later")
    also = lambda ks: .1 * sum(any(k in c["builds"].get(c["carry"], ()) for k in ks) for c in others)

    def strong(k):
        """(worth, champion) of an item that suits somebody although it isn't in his own build."""
        for u in rank:
            role = ch[hold.get(u, u)]["role"]
            if k in good.get(role, ()) and k not in free[u]["items"] and (k != "LL" or not free[u]["items"]):
                return (.52, .47, .3, .15)[lead(u)] + .01 * ITEMS[k][1][ROLES.index(role)], u
        return 0, None

    def component(c):
        found = []
        for w, k, u, here in needs:
            if (k, u) in made or c not in k:
                continue
            o = k.replace(c, "", 1)
            if rest[o]:
                found.append((w, f"Finishes {name_of(k)} for {later(u, here)}, with your {static['components'][o]['name']}", k))
            elif not rest[c]:
                found.append((w * .45, f"Half of {name_of(k)} for {later(u, here)}", k))
        if not found:
            for o in rest:
                w, u = strong(pair_key(c, o)) if rest[o] else (0, None)
                if u:
                    found.append((w * .8, f"Finishes {name_of(pair_key(c, o))} for {ch[u]['name']}, with your {static['components'][o]['name']}", pair_key(c, o)))
        if not found:
            return 0, "Nobody in your comp needs it now"
        found.sort(key=lambda x: -x[0])
        # Useful for several items: still good when the first one changes
        return found[0][0] + .1 * sum(w for w, *_ in found[1:3]) + also({k for *_, k in found}), found[0][1]

    def whole(k):
        if k in banned:
            return -.1, "Your comp has no carry with that damage"
        hit = next((x for x in needs if x[1] == k), None)
        if hit:
            w, _, u, here = hit
            own = (k, u) in made                 # then rather one I can't make myself
            return w - .15 * own + also({k}), f"For {later(u, here)}" + (", and it saves your components" if own else "")
        if k in loose:                           # a second one of what I haven't put on yet is rarely the pick
            return 0, "One lies on your item bench already"
        w, u = strong(k)
        return (w, f"Good on {ch[u]['name']} now") if u else (0, "Nobody in your comp needs it now")

    def rate(name):
        x = static["specials"].get(name)
        if name in parts:
            return component(parts[name])
        if not x or x["kind"] not in ("artifact", "emblem"):
            k = by_name.get(x["of"] if x else name)
            w, why = whole(k)
            first = goal["carry"]
            if x and w < .6 and k in goal["builds"].get(first, ()):      # somebody wears the normal one already
                w, why = .6, f"The strongest version of an item {ch[first]['name']} needs"
            return w + (.03 * TIERS[x["tier"]] if x else 0), why
        s, why = .1 * TIERS[x["tier"]], f"{x['tier']} tier at TFT Academy"
        if x["kind"] == "emblem":
            n, wearer = plan[x["of"]], next((u for u in holders_ if x["of"] not in ch[u]["traits"]), None)
            on_whom = f", on {ch[wearer]['name']}" if wearer else ""
            s += .5 * (n >= 3 and n == max(plan.values()))      # what the comp is built round
            if n + 1 in static["traits"].get(x["of"], ()) and n:
                return s + 1, f"Takes your comp to {n + 1} {x['of']}{on_whom}"
            return (s + .6, f"One more {x['of']} for your comp{on_whom}") if n >= 2 else (s - 1, f"Your comp doesn't play {x['of']}")
        who = next((u for u in holders_ if ch[u]["name"] in x["users"] or u in x["users"]), None)
        if who:
            return s + 1 - .1 * holders_.index(who), f"Pros put it on {later(who, who in free)}"
        # Nobody of mine is on the pros' list: then the kind of champion they put it on
        kinds = Counter(ch[u]["role"] for u in x["users"] if u in ch)
        kind = kinds.most_common(1)[0][0] if kinds else x["for"]
        them = list(dict.fromkeys([*holders_, *rank]))
        who = next((u for u in them if kind and ch[hold.get(u, u)]["role"].startswith(kind)), None)
        if not who:
            return s - (.2 if kind else 0), why
        said = f"Pros put it on champions like {later(who, who in free)}" if kinds else f"Suits {later(who, who in free)}. {why}"
        return s + .4 - .05 * them.index(who), said
    rows = [{"name": n, "score": round(6 * r[0], 1), "desc": "", "why": r[1], "from": "anvil"} for n in offered for r in [rate(n)]]
    return sorted(rows, key=lambda r: -r["score"])


TIERS = {"S": 4, "A": 3, "B": 2, "C": 1}


STAYS = .4                      # so much better another augment has to be before the pick changes. Our own number


def rate_augments(static, offered, my_traits, comps, board, taken, level, owned=(), first=False, rnd=None, health=None, hand=None, before=None):
    """Offered augments, best first: its grade from many players' games (meta.AUGMENTS), and how each one fits the board, the
    items and the comp I have now (fit.py). Trait augments I can't use go last.
    first: the choice on 2-1, where each one comes with the comps it suits.
    hand: my loose components. before: the one I was told to pick, which stays unless another is clearly better."""
    plan = {r["name"] for r in comps[0]["traits"]} if comps else set()
    rows, bad = [], {}
    for name in offered:
        a = static["augments"][name]
        tier = meta.AUGMENT_TIER.get(meta.plain(name))
        s = {"S": 4, "A": 3, "B": 2, "C": 1, "D": 0}.get(tier, 1.5)
        why = f"{tier} grade in players' games" if tier else "too few games for a grade"
        if a["traits"]:
            mine = [t for t in a["traits"] if my_traits.get(t, 0) >= 2]
            planned = [t for t in a["traits"] if t in plan]
            if mine or planned:
                s += 0.5
                why += f", for your {(mine or planned)[0]}"
            else:
                s -= 2.5
                why += f", but you don't play {a['traits'][0]}"
        # One that multiplies a trait is worth more with every further step I have of it: with five
        # Heartsteel more than a general one a tier higher. The .4 is our own number
        for t, x in augments_.effect(name).get("trait", {}).items():
            n = my_traits.get(t, 0)
            further = sum(at <= n for at in static["traits"].get(t, ())) - 1
            if x > 1 and further > 0 and n <= augments_.effect(name).get("most", {}).get(t, 99):
                s += .4 * further
                why += f" and you already have {n}"
        # What it would do to the comp I'm building
        e, goal = augments_.effect(name), comps[0] if comps else None
        for t, most in e.get("most", {}).items():
            n = sum(t in static["champions"][u["id"]]["traits"] for u in goal["units"]) if goal else 0
            if n > most and my_traits.get(t, 0) >= most:
                s -= 1.5
                why = f"{tier or 'no'} grade in players' games, but it only counts up to {most} {t} and your comp has {n}"
        if e.get("no3") and goal and static["plans"][goal["name"]]["style"].startswith("reroll"):
            s -= 2
            why += ", but your comp needs 3-stars and this ends them"
        elif not a["traits"] and goal and goal["have"] >= 2 and goal["name"] in suits.suits(static, name):
            s += .5
            why += f", and it suits {goal['name']}"
        if any(u in owned for u in e.get("unit", ())):
            s += .5
            why += f", and you have {next(u for u in e['unit'] if u in owned)}"
        fits = fit_.fit(static, name, goal, board, rnd, level, health, hand)
        s += sum(p for p, _ in fits)
        if fits:                                 # what speaks for or against it here comes before the general tier
            good = [w for p, w in fits if (p > 0) == (fits[0][0] > 0)][:2]
            why = ". ".join([*good, why[0].upper() + why[1:]])
        bad[name] = fits[0][1] if fits and fits[0][0] <= -.5 else None
        rows.append({"name": name, "score": round(s, 2), "desc": a["desc"], "why": why,
                     **({"comps": suits.shown(static, name, comps), "suits": suits.kind(static, name)} if first else {})})
    rows.sort(key=lambda r: -(r["score"] + (STAYS if r["name"] == before else 0)))
    # A pick that has nothing but its tier says so: what is wrong with the other one, or that they are equal
    top, rest = rows[0], rows[1:]
    if rest and re.fullmatch(r"[SABCD] grade in players' games", top["why"]):
        worse = next((r for r in rest if bad[r["name"]]), None)
        if worse:
            top["why"] += f". {worse['name']}: {bad[worse['name']][0].lower()}{bad[worse['name']][1:]}"
        elif top["score"] - rest[0]["score"] < .4:
            top["why"] += f". {rest[0]['name']} is about as good"
    return rows


# ------------------------------------------------------------------ server

def active_traits(static, traits):
    """Trait list, reached breakpoints first."""
    rows = []
    for name, n in traits.items():
        reached = [x for x in static["traits"].get(name, []) if x <= n]
        rows.append({"name": name, "count": n, "tier": len(reached)})
    return sorted(rows, key=lambda r: (-(r["tier"] > 0), -r["count"], r["name"]))


def steady_build(game, plan, board, comps, scene, may):
    """The items to build stay the same while my components, the round and my comp do,
    as long as they can be built. One he leaves for three rounds isn't asked for again."""
    old, wears = game.build_shown, {b["id"]: b["items"] for b in board}
    if old and old[0] == scene and old[1]:
        left, keep = Counter(comps), []
        for p in old[1]:
            need = Counter(p["item"])
            if may(p) and p["unit"] in wears and len(wears[p["unit"]]) < 3 and p["item"] not in wears[p["unit"]] \
                    and not need - left and p["unit"] not in game.leaving:
                left -= need
                keep.append(p)
        plan = keep or plan
    elif old and old[1] and old[0][0] == scene[0] and old[0][2:] == scene[2:]:
        # Only the round is new: the same item stays on the same champion, unless the main carry can have it now
        was = {p["item"]: p for p in old[1] if may(p) and len(wears.get(p["unit"], "xxx")) < 3
               and p["item"] not in wears[p["unit"]] and p["unit"] not in game.leaving}
        lead = {b["id"] for b in board if b.get("carry")}
        plan = [was[p["item"]] if p["item"] in was and p["unit"] not in lead else p for p in plan]
    game.build_shown = scene, plan
    if scene[1]:
        at = rounds(scene[1])
        for p in plan[:2]:
            game.build_since.setdefault((p["unit"], p["item"]), at)
    return plan


def steady_picks(game, board, units):
    """Keep the shown items in place. They change only when the champion gets
    another role, an item is built or the comp to aim for changes."""
    with game.lock:
        shown = {}
        for b in board:
            why = (game.goal, b["carry"], b["tank"], tuple(b["items"]), b["role"], b["id"] in game.main.values())
            old = game.picks.get(b["id"])
            shown[b["id"]] = old if old and old[0] == why else (why, units.get(b["id"], []))
            units[b["id"]] = shown[b["id"]][1]
        game.picks = shown


def with_collab(static, collab):
    """The rules of this game: who has the trait Collab changes every time."""
    if not collab:
        return static
    champions = {k: {**c, "traits": [*c["traits"], "Collab"]} if k in collab and "Collab" not in c["traits"] else c
                 for k, c in static["champions"].items()}
    return {**static, "champions": champions, "sharedTraits": []}


def make_ways(static):
    """lineup.directions, remembered."""
    meta_ = {m["name"]: m for m in static["meta"]}

    @lru_cache(maxsize=64)
    def ways(key):
        owned, size, items, near, rivals, collab, stage, pull, _ = json.loads(key)
        return lineup.directions(with_collab(static, collab), dict(owned), size, dict(items), [
            (n, meta_[n]["units"], meta_[n]["carry"], 2.0 if meta_[n].get("changed") else pros.value(static["pros"], n, meta_[n]["value"])[0],
             static["plans"][n]["style"].startswith("reroll"), pull.get(n, 0)) for n in near if n in meta_], dict(rivals), stage)
    return ways


# How much better another way has to be: for a while, or right away. In 218 matches of strong players
# 4 instead of 1.2 meant 2.6 changes of comp a match instead of 3.3, and the first one was as often the comp
# they ended with
LEAD = (4.0, 6.0)
# When a comp is sure enough to lock in: this far ahead of the next, for so many rounds, a reroll from 3-2 on
# with so many copies of its carry, any other from 4-1 on. Measured on the same matches
SURE, HELD, COPIES = 4.0, 2, 3
# And with so many of its own champions: with 5 or more they ended with that comp in 82% of 207 cases, with 3 in 4 of 21
OWNED = 5


def rounds(rnd):
    """A round as one number, so that two can be compared."""
    return rnd[0] * 7 + rnd[1] if rnd else 0


def steady_way(game, ways, rnd, owned=(), took=0, have=None):
    """The best way to go, without jumping between some that are nearly as good.
    A better one has to be clearly better and stay so, and one change a round is
    enough unless a star or an item changes everything. An augment I just took may
    change it at once, as it sets the tone. took: how many I have.
    have: how many of its own champions I have, per comp. From 2-2 on it takes two of them."""
    now, w = time.time(), game.way
    if took != w.setdefault("took", took):
        w.update(took=took, fresh=rnd)
    top = next((d for d in ways if (have or {}).get(d["name"], 2) >= 2), ways[0]) if rnd and rnd >= (2, 2) else ways[0]
    old = next((d for d in ways if d["name"] == w["name"]), None)
    if old is None and w["name"] and w["last"] and sum(u in owned for u in w["last"]["team"]) >= 2:
        old = w["last"]                          # not among the best now: give it a moment
        lead = LEAD[0]
    else:
        lead = top["score"] - old["score"] if old else 0
    if old is None or top["name"] == old["name"]:
        w["wait"] = None
        pick = top
    else:
        if not w["wait"] or w["wait"][0] != top["name"]:
            w["wait"] = (top["name"], now)
        again = w["round"] == rnd                # already changed this round
        # so is going back to one I just left
        back = top["name"] == w["before"] and rounds(rnd) - rounds(w["round"]) < 6
        told = w.get("lock") == w["name"]        # I said to lock it in, so only something much better changes that
        need = LEAD[1] if told else 0 if w.get("fresh") and w["fresh"] == rnd else LEAD[1] if again or back else LEAD[0]
        pick = top if lead >= need and now - w["wait"][1] > (8 if lead >= LEAD[1] else 15) else old     # while I roll, a board lasts a few seconds
    # From stage 3 on, a comp I have one champion of makes way for one I have two or more of
    if pick is not top and rnd and rnd >= (3, 1) and (have or {}).get(pick["name"], 2) < 2 <= (have or {}).get(top["name"], 0):
        pick = top
    if pick["name"] != w["name"]:
        w.update(before=w["name"], since=now, round=rnd, name=pick["name"], wait=None, fresh=None)
    w["last"] = pick
    return pick


def choice(static, game, comps, rnd, owned, took, items, loose, components, scouted):
    """The one comp to go for until one is locked in, why, and one to fall back on.
    lock: it is time. early: still before the first augment, so it can well change."""
    c, w = comps[0], game.way
    if not c["have"] and not c.get("pull"):
        w["lock"] = None
        return None                              # nothing of mine says anything yet
    # The backup stays the same too, unless another one is clearly better
    rest = [x for x in comps[1:] if x["have"] or x.get("pull")]
    scale = "fit" if rest and "fit" in rest[0] else "score"
    rest = [x for x in rest if scale in x]
    back, kept = rest[0] if rest else None, next((x for x in rest if x["name"] == w.get("backup")), None)
    if kept and back[scale] - kept[scale] < (LEAD[0] if scale == "fit" else 1):
        back = kept
    w["backup"] = back["name"] if back else None
    # Time to lock it in
    # What an augment adds is our own number, so it doesn't count towards being sure
    lead = c["fit"] - c.get("pull", 0) - max((x["fit"] for x in rest if "fit" in x), default=-99) if "fit" in c else 0
    reroll = static["plans"][c["name"]]["style"].startswith("reroll")
    ripe = rnd and (rnd >= (4, 1) or rnd >= (3, 2) and reroll and owned.get(c["carry"], 0) >= COPIES) and sum(u in owned for u in c["core"]) >= OWNED
    sure = ripe and w["name"] == c["name"] and lead >= SURE and rounds(rnd) - rounds(w["round"]) >= HELD
    sure = sure or c["name"] == suits.made(took)     # a carry augment decides it at once
    if sure or w.get("lock") != c["name"]:       # once said it stays as long as the comp does
        w["lock"] = c["name"] if sure else None
    why, n = [], c["rivals"]
    fits = [a for a in took if c["name"] in suits.suits(static, a)]
    if fits:
        why.append({"kind": "augment", "ids": fits, "n": len(fits), "text": f"{' and '.join(fits)} {'suits' if len(fits) == 1 else 'suit'} it"})
    has = [u for u in c["core"] if u in owned]
    if has:
        why.append({"kind": "owned", "ids": has, "n": len(has), "text": f"You own {len(has)} of its {len(c['core'])} champions"})
    first, wanted = c["builds"].get(c["carry"], ()), {k for b in c["builds"].values() for k in b}
    done = [k for k in dict.fromkeys([*items, *loose]) if k in wanted]
    left = [k for k in first if k not in done]
    parts = [k for k, m in (Counter(x for i in left for x in i) & Counter(components)).items() for _ in range(m)]
    if done:
        why.append({"kind": "items", "ids": done[:3], "n": len(done), "text": f"You have {len(done)} of its items"})
    elif len(parts) >= 2:
        why.append({"kind": "items", "ids": parts[:3], "n": len(parts), "text": f"Your components go into {c['carry']}'s items"})
    if n:
        why.insert(0 if n > 1 else 3, {"kind": "rivals", "ids": [c["carry"]], "n": n, "text": f"{n} {'other plays' if n == 1 else 'others play'} it"})
    elif scouted >= 3:
        why.append({"kind": "rivals", "ids": [c["carry"]], "n": 0, "text": f"None of the {scouted} players you scouted plays it"})
    return {"name": c["name"], "carry": c["carry"], "backup": back and back["name"], "backupCarry": back and back["carry"],
            "why": why[:3], "lock": w["lock"] == c["name"], "early": not took and (not rnd or rnd < (2, 2))}


def fits_better(game, comps, locked, owned, rnd):
    """Another comp worth leaving the locked one for: I have its carry or half its
    champions, it is far ahead, stays so, and I didn't come from it. Not from
    stage 5 on, when there is no time left to change. Our own numbers."""
    now, b = time.time(), game.other
    if b["locked"] != locked:                    # he changed: the old one isn't offered again
        b.update(left={**b["left"], b["locked"]: rounds(rnd)} if b["locked"] else b["left"], locked=locked, name=None, shown=False)
    fit = {c["name"]: c["fit"] for c in comps if "fit" in c}
    top = max((c for c in comps if c["name"] != locked and "fit" in c), key=lambda c: c["fit"], default=None)
    kept = next((c for c in comps if b["shown"] and c["name"] == b["name"] and "fit" in c), None)
    if kept and top and top["fit"] < kept["fit"] + 2:
        top = kept
    good = top and rnd and rnd[0] < 5 and rounds(rnd) - b["left"].get(top["name"], -99) > 10
    if good:
        has = [u in owned for u in top["core"]]
        good = (top["carry"] in owned or sum(has) * 2 >= len(has)) and sum(has) >= 3
        good = good and (locked not in fit or top["fit"] > fit[locked] + (2 if top is kept else 5))
    if not good:
        b.update(name=None, shown=False)
        return None
    if b["name"] != top["name"]:
        b.update(name=top["name"], since=now, shown=False)
    b["shown"] = b["shown"] or now - b["since"] > 15
    return b["name"] if b["shown"] else None


def core_traits(static, field, comp):
    """The traits of the comp that my board has now: [(trait, how many it takes)]."""
    ch, out = static["champions"], []
    has = Counter(t for u in field for t in ch[u]["traits"])
    goal = Counter(t for u in comp["units"] for t in ch[u["id"]]["traits"])
    for t, steps in static["traits"].items():
        n = max((x for x in steps if x <= min(has[t], goal[t])), default=0)
        if n > 1:
            out.append((t, n))
    return sorted(out)


def way_comp(d, listed, owned):
    """A direction in the form of a comp: its name, roles and plan, with the
    champions it has in my hands."""
    core = {u["id"] for u in listed[d["comp"]]["units"]}
    units = [{"id": u, "owned": u in owned, "standin": u not in core} for u in d["team"]]
    # "how many of this comp do I have": a stand-in isn't one of it
    return {**listed[d["comp"]], "units": units, "have": sum(u["owned"] and not u["standin"] for u in units), "fit": d["score"]}


LOW_STOOD = 3         # seconds the gold has to stay down before a roll is over
GOLD_STOOD = 5        # seconds a "don't roll" has to stand before the round keeps it


COMP_STOOD = 10       # seconds another suggested comp has to stand before the gold tip follows it


def hold_gold(game, steps, key, stars, gold, now, health=None, xp=None, comp=None):
    """One roll or save decision a round: a roll once begun keeps its number and ends
    in "Stop rolling", and "don't roll" doesn't turn into a roll as cards come and go.
    A new star ends a roll that has nothing left to do. A level or a threat to his life is
    news enough to decide again. "Level to" stays too, for as long as the gold is there.
    comp: the one the tips are for. Once a round its change is news as well, if it stands. A level
    is good for any comp, so that one stays."""
    at_comp = getattr(game, "gold_comp", None)
    if at_comp is None or at_comp[0] != comp:
        at_comp = game.gold_comp = comp, now
    old = game.gold_tip
    if old and old["key"] == key and comp and old.setdefault("comp", comp) != comp and not (old.get("moved") or old.get("level")) and now - at_comp[1] >= COMP_STOOD:
        game.gold_tip = old = None
        _hold(game, steps, key, stars, gold, now, health, xp)
        if game.gold_tip:
            game.gold_tip.update(comp=comp, moved=True)
        return
    moved = old and old["key"] == key and (old.get("comp"), old.get("moved"))
    _hold(game, steps, key, stars, gold, now, health, xp)
    if game.gold_tip and "comp" not in game.gold_tip:
        game.gold_tip.update(comp=(moved and moved[0]) or comp, moved=bool(moved and moved[1]))


def _hold(game, steps, key, stars, gold, now, health, xp):
    old = game.gold_tip
    fresh = old is None or old["key"] != key or set(stars) - set(old["stars"]) or health != old.get("health")
    lev = next((i for i, s in enumerate(steps) if s["do"].startswith("Level to")), None)
    if lev is not None and key[0] is not None:
        if fresh or old["stop"] is None or old["done"]:
            game.gold_tip = {"key": key, "stop": None, "step": steps[lev], "since": now, "stars": stars, "done": False, "health": health, "level": True}
        elif gold is not None and gold >= old["stop"] + 2:       # a roll has begun and nothing is new: it is finished first
            steps[lev] = old["step"]
        return
    at = next((i for i, s in enumerate(steps) if s["do"].startswith(("Roll ", "Save", "Stay at", "Stop rolling", "Buy XP down"))
               and "next round" not in s["do"]), None)
    if at is None or key[0] is None or gold is None or any(s["do"].startswith("Level to") for s in steps):
        return
    if old and old.get("level"):
        cost = -(-(xp[1] - xp[0]) // 4) * 4 if xp else 99
        if not fresh and gold >= cost:           # a buy or a face unread for a moment: no reason to change the plan
            steps[at] = {**old["step"], "why": re.sub(r"(you (?:still )?keep) \d+", rf"\1 {gold - cost}", old["step"]["why"])}
            old["low"] = None
            return
        if not fresh:                            # too little gold: bought, or misread for a look
            old["low"] = old.get("low") or now
            if now - old["low"] < LOW_STOOD:
                return
        game.gold_tip = old = None
    if old and old.get("low") and gold >= (old["stop"] or 0) + 2:
        old["done"] = old["done"] or now - old["low"] >= LOW_STOOD
        old["low"] = None
    step, m = steps[at], re.match(r"Roll (?:down to (\d+)|all)", steps[at]["do"])
    stop = int(m[1] or 0) if m else None
    old = game.gold_tip
    # The gold of the round came in: now there is some above the number to stay at
    at_ = re.match(r"(?:Save to|Stay at) (\d+) gold", old["step"]["do"]) if old and old["stop"] is None else None
    if at_ and stop is not None and stop >= int(at_[1]) and gold >= stop + 2:
        old = None
    if old is None or old["key"] != key or stop == 0 or old["stop"] is None and stop is not None and now - old["since"] < GOLD_STOOD:
        game.gold_tip = {"key": key, "stop": stop, "step": step, "since": now, "stars": stars, "done": False, "health": health}
    elif old["stop"] is None:
        if stop is None:
            saved, now_ = (re.match(r"Save to (\d+) gold$", s["do"]) for s in (old["step"], step))
            if saved and now_ and int(now_[1]) < int(saved[1]):      # a buy came and went: the same number stays
                steps[at] = {"do": saved[0], "why": f"Interest is {int(saved[1]) // 10} gold a round there. Don't roll"}
            else:
                old["step"] = step
        else:
            steps[at] = old["step"]
    elif old["done"] or gold < old["stop"] + 2 or stop is None and stars != old["stars"]:
        # Gold read wrong for a look ends no roll: so little has to stand for a moment
        old["low"] = old.get("low") or now
        old["done"] = old["done"] or gold >= old["stop"] + 2
        steps[at] = {"do": "Stop rolling", "why": f"That was the roll for this round: keep your {gold} gold"}
    elif stop == old["stop"]:
        old["step"] = step
    else:
        steps[at] = old["step"]


def steady_board(game, new, now, scene, static):
    """The board shown stays until it can't be played any more, or the new one has
    held for a moment. A name that flips between two champions would else make it
    flip as well. scene: what really changes it, my shop, level and round."""
    says = lambda r: (r["team"], r["put"], r["out"], [(b["id"], b["n"]) for b in r["buy"]])
    old, shop, cost = game.board_shown, list(scene[0]), {k: c["cost"] for k, c in static["champions"].items()}
    look, since = game.seats_try
    if old is not None and set(old["team"]) & set(old["mine"]) - set(new["field"]) and any(shop) and look and not look[0] and now - since > 2 and game.has_place(now):
        old = None                               # no fight, as a place is free, and my bench is empty: he is gone, sold perhaps
    if old is not None and old.get("given") and new.get("given") and old["given"][0] != new["given"][0]:
        old = None                               # another comp is suggested now: its buy tips don't stay
    # No word about moves for the moment, though nothing changed: the picture of the board
    # stays, only the tip to do it is gone
    pays = old is not None and sum(cost[b["id"]] * b["n"] for b in old["buy"]) <= (new.get("purse") or 0)
    lost = set(old["field"]) - set(new["field"]) if old is not None else set()     # on my board just now, and somebody there has no name
    if old is not None and old["scene"][1:] == scene[1:] and old["mine"] == new["mine"] and set(new["field"]) <= set(old["field"]) \
            and (0 < len(lost) <= new.get("dark", 0) or new.get("held") and not lost) and (old["scene"][0] == scene[0] and pays or not any(shop) and not old["buy"]):
        return {**new, **{k: old.get(k) for k in ("team", "for", "next", "gain", "lose", "near", "weighed", "dark")},
                "cross": old["out"], "buy": old["buy"] + [b for b in new["buy"] if all(b["id"] != x["id"] for x in old["buy"])]}
    # Same shop, champions, items and plan: then the best board is the same too. In a fight, or while I can't
    # tell for a moment who stands there, it is worked out with less to go by, and that is no better board
    if (old is not None and old["scene"] == scene and old["mine"] == new["mine"] and new.get("given") and old.get("given") == new["given"]
            and pays):
        fight, same = game.stale(now), set(old["field"]) == set(new["field"]) and old["dark"] == new["dark"]
        if fight or (same and old["exact"] >= new["exact"] and set(new["rest"]) <= set(old["rest"]) and set(old["put"]) <= set(new["rest"])):
            game.board_next = None
            kept = {k: old.get(k) for k in ("team", "for", "buy", "own", "next", "gain", "lose", "near", "weighed", "left")}
            return {**new, **kept, **({"cross": old["out"]} if fight else {"put": old["put"], "out": old["out"]})}
    # The shop folds away for a fight: that is no news about my board. Folded away it is still the same shop, one click opens it again: whom to buy stays in the picture, without a tip
    if (old is not None and not any(shop) and any(old["scene"][0]) and old["scene"][1:] == scene[1:] and old["mine"] == new["mine"] and pays
            and not set(old["put"]) & (set(game.face_gone) | set(game.passed) | set(new["field"]))):
        can = not new.get("dark") and set(old["out"]) <= set(new["field"]) and len(old["field"]) == len(new["field"])
        return {**new, **{k: old.get(k) for k in ("team", "for", "next", "gain", "lose", "near", "weighed", "dark")},
                "put": old["put"] if can and not old["buy"] else [], "out": old["out"] if can and not old["buy"] else [],
                "cross": old["out"], "cards": [b["id"] for b in old["buy"]]}
    # Who is nowhere in the picture, with everybody in it named, or whom he passed by, leaves the tip at once.
    # A name that is unread for one look doesn't
    away = set(game.face_gone) | set(game.passed)
    gap, there = None, set(new["field"])
    if (old is not None and old["scene"][1:] == scene[1:] and old["mine"] == new["mine"]
            and not set(old["put"]) & away and (
            not old["put"] and not old["out"] if new.get("dark") else set(old["out"]) <= there
            and not there & set(old["put"]) and len(there) == len(old["field"]))):
        if old["scene"] == scene and new.get("dark", 0) > old.get("dark", 0):
            gap = GAP
    # Most of my board unreadable for a look (a window over it, say): the board stays
    # A champion dragged to sell does it too, even as he levels or buys: it goes by round and whom he still owns
    if (old is not None and old["scene"][2] == scene[2] and set(old["field"]) <= set(new["mine"]) and new.get("dark", 0) * 2 > len(old["team"])
            and not set(old["put"]) & away):
        gap = GAP
    game.board_gap = getattr(game, "board_gap", None) or now if gap else None
    if gap and pays and now - game.board_gap < gap:
        return {**{k: v for k, v in old.items() if k != "scene"}, "twin": new.get("twin")}
    if old is None or says(old) == says(new) or old["scene"] != scene:
        if old is None or old["scene"] != scene:
            game.board_flips = []
        game.board_next = None
        game.board_shown = {**new, "scene": scene}
        return new
    if not game.board_next or game.board_next[0] != says(new):
        game.board_next = says(new), now
    have = set(new["mine"])
    can = (pays and all(shop.count(b["id"]) >= b["n"] for b in old["buy"]) and set(old["put"]) <= have - set(new["field"]) - away
           and set(old["out"]) <= set(new["field"]) and all(u in have or any(b["id"] == u for b in old["buy"]) for u in old["team"])
           and len(old["field"]) == len(new["field"]))
    game.board_flips = [x for x in game.board_flips if now - x[0] < 20]
    wild = sum(x[1] == says(new) for x in game.board_flips) >= 2     # back to the same one again and again
    if can and now - game.board_next[1] < (HOLD * 4 if wild else HOLD):
        spent = lambda r: sum(cost[b["id"]] * b["n"] for b in r["buy"])
        return {**new, **{k: old.get(k) for k in ("team", "for", "put", "out", "buy", "own", "next", "gain", "lose", "near", "weighed")},
                "left": None if new["left"] is None else new["left"] + spent(new) - spent(old)}
    if wild and not can:                         # it keeps flipping: no moves until it settles
        new = {**new, "put": [], "out": [], "exact": False}
    game.board_flips.append((now, says(new)))
    game.board_next = None
    game.board_shown = {**new, "scene": scene}
    return new


GAP = 6                # seconds the board stays while somebody on it can't be named
HOLD = 1.5             # seconds a new best board has to last before it replaces one that can still be played


def buy_focus(static, comp, main):
    """Whose copies are worth gold before they make a star: the carry and the main
    tank, and apart from them whom a reroll comp turns into 3 stars."""
    ch, plan = static["champions"], static["plans"].get(comp["name"]) or {}
    ids = [u["id"] for u in comp["units"]]
    tanks = [u for u in ids if ch[u]["role"] == "tank"]
    held = [u for u in tanks if u in (comp.get("builds") or ())] or sorted(tanks, key=lambda u: ch[u]["cost"])[-1:]
    meta = next((m for m in static["meta"] if m["name"] == comp["name"]), {})
    carries = [main.get("carry") or comp.get("carry"), meta.get("carry2")]
    focus = sorted({u for u in carries + held + [main.get("tank")] if u})
    return focus or None, sorted(plan.get("roll") or ()) if str(plan.get("style", "")).startswith("reroll") else []


def make_ready(static):
    """lineup.advise, remembered: the window asks several times a second."""
    @lru_cache(maxsize=64)
    def ready(key):
        field, rest, shop, level, gold, items, goal, targets, stage, losing, collab, exact, core, hold, fixed, locked, _, extra, focus, three = json.loads(key)
        rules = with_collab(static, collab)
        if extra:                                # its own champion table: lineup remembers one per table
            rules = {**rules, "extra": extra, "champions": dict(rules["champions"])}
        return lineup.advise({**rules, "aim": lineup.AIMED if locked else lineup.AIM}, dict(field), dict(rest), shop, level, gold, dict(items), goal, targets, stage, losing, exact or stage < 2, core, hold, fixed, None if focus is None else set(focus), set(three))
    return ready


def view(static, game, watcher):
    """Everything the window shows, computed from the current game."""
    with game.lock:                              # the rules of this match: what my augments change
        took, taken_key = game.taken.list(), game.taken.key(game.stage)
        static = augments_.apply(static, taken_key, game.emblems)
        rules = static.get("taken") or {}
    if game.__dict__.get("ready_for") is not static:
        game.ready_for, game.ready_board, game.ways = static, make_ready(static), make_ways(static)
    ready_board = game.ready_board
    with game.lock:
        board = game.board()
        names = game.names + [n for n in game.opponents if n not in game.names]
        upgrades = copy.deepcopy(game.upgrades)
        faced = {n: dict(r["units"]) for n, r in game.foes.items()}
        opponents = [{"name": n, **copy.deepcopy(game.opponents.get(n) or game.blank())}
                     for n in names]
        lost = game.missing() | game.bare() | game.doubt - (game.team or set())                    # not on the bench any more: not mine, whatever I bought
        comps, owned = dict(game.components), {k: game.copies(k) for k in game.units if k not in lost}
        board = [b for b in board if b["id"] not in lost]
        mine, owner, offered = dict(game.my_traits), game.owner, list(game.augments)
        bench = {k for k in owned if game.misses[k] >= 4 and not game.units[k]["manual"]}
        seen, level, room = active_traits(static, game.last or {}), game.level, game.room
        tank_items = {"VN", "TG", "RV", "GG", "VG", "VV", "NN", "NG", "TV", "VL"}
        used = [k for u in game.units.values() for k in u["items"] if k not in tank_items]
        streak, collab, locked = game.streak, game.collab, game.locked
        picks = dict(game.main)                  # the main carry and tank I chose myself
        now_at = (game.for_sale(), game.stage, level, game.xp, game.gold, game.health)
        waiting = [k for k in game.bench_try or () if k in static["items"]]
    boards = [o["traits"] for o in opponents if o["traits"] and not o["dead"]]
    drawn, made = suits.pull(static, took, lineup.FIT), suits.made(took)
    lead = {} if made else suits.lead(static, took)              # comps for my trait augments
    led = {c for c, n in lead.items() if n == max(lead.values())}
    path = pro_way(game, now_at[1], owned) if owned else {}
    comps_open = rank_comps(static, owned, opponents,
                            now_at[1][0] if now_at[1] else 2, bench, mine, used, drawn, path)
    # The best team to go for from here. Nothing is held on to: stars, items and
    # copies I have are what keep a direction ahead, not that it was shown before
    rivals, held = taken_copies(opponents, upgrades, faced)
    better, chosen = None, next((c for c in comps_open if c["name"] == locked), None)
    for c in comps_open:
        c["pull"] = drawn.get(c["name"], 0)
    near = [c for c in comps_open if c["have"] or c["pull"]]   # a comp I have nobody for, and no augment, is no direction
    if near and len(owned) < 3:
        keep = next((c for c in near if c["name"] == game.goal and c["score"] > near[0]["score"] - 1), None)
        near = [keep] + [c for c in near if c is not keep] if keep else near
        comps_open = near + [c for c in comps_open if c not in near]
        if not chosen and near[0]["name"] != game.way["name"]:     # what I say now is what a better one has to beat later
            game.way.update(before=game.way["name"], name=near[0]["name"], since=time.time(), round=now_at[1], wait=None, last=None, lock=None)
    elif level and len(owned) >= 3:
        size = min(9, max(level + 1, 8)) + rules.get("room", 0)
        # where I am heading stays among the ones weighed
        weighed = near[:10] + [c for c in near[10:] if c["name"] in (game.way["name"], locked)
                               # nor the one a carry augment is for, nor one whose carry I have upgraded or given items
                               or c["name"] == made or c["name"] in led
                               or owned.get(c["carry"], 0) >= 3 or game.units.get(c["carry"], {}).get("items")]
        ways = game.ways(json.dumps([
            sorted((k, n) for k, n in owned.items() if k not in game.doubt), size,
            sorted((k, u["items"]) for k, u in game.units.items() if u["items"] and k in owned),
            [c["name"] for c in weighed], sorted(rivals.items()), sorted(collab or ()), now_at[1][0] if now_at[1] else 2,
            {c["name"]: round(drawn.get(c["name"], 0) + PATH * path.get(c["name"], 0), 1) for c in weighed},
            static["pros"]["date"] + str(static["pros"]["live"])]))
        if ways:
            pool = [d for d in ways if d["name"] in led] or ways
            if pool is not ways and game.way["name"] not in led:
                game.way.update(name=None, last=None, lock=None)
            first = next((d for d in ways if d["name"] == made), None) or steady_way(
                game, pool, now_at[1], owned, len(took), {c["name"]: c["have"] for c in comps_open})
            listed = {c["name"]: c for c in comps_open}
            # Stand-ins only in the one I'm playing. Another comp shows its own champions,
            # or "8 of 9 owned" would mean my board and not that comp
            ahead = [way_comp(first, listed, owned)] + [
                {**listed[d["comp"]], "fit": d["score"]} for d in ways if d is not first]
            shown = {c["name"] for c in ahead}
            comps_open = ahead + [c for c in comps_open if c["name"] not in shown]
    if made and not chosen:
        comps_open = sorted(comps_open, key=lambda c: c["name"] != made)
        if game.way["name"] != made:
            game.way.update(before=game.way["name"], name=made, since=time.time(), round=now_at[1], wait=None, last=None, lock=None)
    if led and not chosen:
        comps_open = sorted(comps_open, key=lambda c: c["name"] not in led)
        if game.way["name"] not in led:
            game.way.update(before=game.way["name"], name=comps_open[0]["name"], since=time.time(), round=now_at[1], wait=None, last=None, lock=None)
    if chosen:
        # Locked in stays exactly that comp. What fits better is only mentioned
        better = fits_better(game, comps_open, locked, owned, now_at[1])
        if led and locked not in led:            # my lock has nothing from my trait augment
            better = better if better in led else next(c["name"] for c in comps_open if c["name"] in led)
        comps_open = [chosen] + [c for c in comps_open if c["name"] != locked]
    decided = chosen or comps_open[0]["name"] == made
    early = not decided and comps_open[0]["have"] < 3              # nothing decided: show what is open
    game.goal = comps_open[0]["name"]
    pick = None if chosen else choice(static, game, comps_open, now_at[1], owned, took, used, waiting, comps, len(boards))
    picked, real = set(picks.values()), comps_open[0]["carry"]       # the comp's own, before my pick takes the place
    if picks:                                    # my own carry and tank take their places in the comp I build for
        top = comps_open[0]
        comps_open[0] = {**top, "carry": picks.get("carry", top["carry"]),
                         "builds": {**top["builds"], **{u: full_build(static, top, u) for u in picked}}}
    banned = shredders(static, comps_open[0], chosen)
    static = without(static, banned)
    full = lambda u, ks: list(dict.fromkeys([k for k in ks if k not in banned] + (
        [k for k in (*static["pros"]["builds"].get(u, ()), *static["best"].get(u, ()), *("VN", "TG", "GG")) if k not in banned]
        if len(ks) > 1 and (static["champions"][u]["role"] == "tank" or u in static.get("mtft", {})) and set(ks) & banned else [])))[:len(ks)]
    comps_open[0] = {**comps_open[0], "builds": {u: full(u, ks) for u, ks in comps_open[0]["builds"].items()}}
    # Locked in: what each champion should wear is fixed for the match. My components only decide the tip
    if chosen:
        key = (locked, tuple(took))
        if game.__dict__.get("fixed_for") != key:
            game.fixed_for, game.fixed = key, {}
        top = comps_open[0]
        for u in [*top["builds"], *(b["id"] for b in board)]:
            game.fixed.setdefault(u, full_build(static, top, u))
        comps_open[0] = {**top, "builds": {u: game.fixed[u] for u in top["builds"]}}
    else:
        game.fixed_for = None
    builds = {**static["best"], **static["pros"]["builds"]}
    if decided or comps_open[0]["have"] >= 2:              # heading for this comp: use its roles
        goal = comps_open[0]
        builds.update(goal["builds"])
        ids = {b["id"] for b in board}
        # items already on somebody else decide who the carry is, unless he locked
        # the comp in: then its own carry is the one to build for
        load = {b["id"]: len(b["items"]) for b in board
                if (b["role"] or static["champions"][b["id"]]["role"]) != "tank"}
        if goal["carry"] in ids and not any(b["chosen"] for b in board) and (
                chosen or max(load.values(), default=0) <= load.get(goal["carry"], 0) + 1):
            for b in board:
                b["carry"] = b["id"] == goal["carry"]
        role = {u: static["champions"][u]["role"] for u in goal["builds"]}
        tank = next((u for u, r in role.items() if r == "tank" and u in ids), None)
        if tank:
            for b in board:
                b["tank"] = b["id"] == tank
    # Nobody but one holds the end-game carry's items until he comes: whoever wears most of them,
    # else the same as before. Without that every new 2-star became the holder
    aim, first = decided or comps_open[0]["have"] >= 3 or "carry" in picks, comps_open[0]["carry"]
    if aim and first not in {b["id"] for b in board} and not any(b["chosen"] for b in board):
        kind, before = static["champions"][first]["role"][:2], game.__dict__.get("holder")
        his = lambda b: sum(likes(static, first).get(k, 0) >= OFTEN for k in b["items"])
        fit = [b for b in board if (b["role"] or static["champions"][b["id"]]["role"])[:2] == kind and "LL" not in b["items"] and b["id"] not in game.leaving
               and b["id"] not in comps_open[0]["builds"] and (his(b) or (first, b["id"]) == before)]
        if fit:
            top = max(fit, key=lambda b: (his(b), (first, b["id"]) == before, b["count"], b["id"]))
            for b in board:
                b["carry"] = b is top
    # The main tank is one that pros give tank items
    solid = [b for b in board if (b["role"] or static["champions"][b["id"]]["role"]) == "tank"
             and len(builds.get(b["id"], ())) > 1]
    if solid and not any(b["tank"] for b in solid):
        top = max(solid, key=lambda b: (b["id"] == game.tank_now, static["champions"][b["id"]]["cost"]))
        for b in board:
            b["tank"] = b is top
    for job, u in picks.items():                 # what I chose beats everything worked out above
        if any(b["id"] == u for b in board):
            for b in board:
                b[job] = b["id"] == u
    taken = Counter(t for b in boards for t in main_traits(static, b))
    now = time.time()
    limit = (room or 9) + 1
    if len(board) > limit:                       # more than fits: sold ones linger
        likely = {u["id"] for u in comps_open[0]["units"]}
        best = sorted(board, key=lambda b: (not b["carry"], not b["tank"], not b["items"],
                                            b["id"] not in likely))[:limit]
        board = [b for b in board if b in best]
    with game.lock:
        game.carry_now = next((b["id"] for b in board if b["carry"]), None)
        game.tank_now = next((b["id"] for b in board if b["tank"]), None)
    # Little health left or late in the game: whoever hasn't come by now is not planned for
    ending = bool(now_at[1]) and now_at[1] >= (4, 1) and ((now_at[5] or 100) <= LAST or now_at[1] >= (5, 5))
    # Nor is anybody I don't have, from stage 3 on, in a comp I haven't chosen
    unlikely = ending or not chosen and bool(now_at[1]) and now_at[1] >= (3, 1)
    here = {b["id"] for b in board}
    if decided or comps_open[0]["have"] >= 3:    # build only for this comp's item holders
        builds = dict(comps_open[0]["builds"])
        # Without the comp's own carry or tank, whoever does that job now gets theirs.
        # In a locked comp a stand-in carry only holds the comp carry's items
        for b in board:
            if chosen and b["carry"] and not b["chosen"] and not (ending and first not in here):
                continue
            if (b["carry"] or b["tank"]) and b["id"] not in builds and b["id"] in static["pros"]["builds"]:
                builds[b["id"]] = static["pros"]["builds"][b["id"]]
    builds.update({u: comps_open[0]["builds"][u] for u in picked})
    builds = augments_.item_first(static, builds, board)
    hold = {} if ending else {b: u for b, u in holders(static, board, builds, comps_open[0]).items() if b not in picked}
    game.holder = next(((first, b) for b, u in hold.items() if u == first), game.__dict__.get("holder"))
    # A stand-in tank wears its own items, a stand-in carry holds the carry's
    builds.update({b: static["best"].get(b) if static["champions"][u]["role"] == "tank" and b in static["best"]
                   else comps_open[0]["builds"][u] for b, u in hold.items()})
    second = second_ones(static, game, board, comps_open[0], hold)
    builds.update({u: full_build(static, comps_open[0], u) for u in second.values()})
    with game.lock:
        game.told_builds = {k: list(v) for k, v in builds.items()} if chosen else {}
    made = game.just_built(comps, now)
    result = suggest(static, board, comps, opponents, builds, strict=True, standins=hold)
    loose = sum(comps.values())
    # The end-game carry comes first, also while he isn't here yet: what he will wear is built now,
    # on somebody it helps until then. What is left goes to the others
    skip = game.leaving | {u for u, x in game.units.items() if x.get("auto")}
    calm_ = aim and (now_at[5] or 100) > 50 and now_at[1] < (5, 1) if now_at[1] else aim
    lead = next((b for b in board if b["id"] == first or hold.get(b["id"]) == first), None)
    move = None
    if lead:
        wears, listed = lead["items"], comps_open[0]["builds"].get(first, ())
        if (chosen or "carry" in picks) and lead["id"] == first and len(wears) < 3 and "LL" not in wears and first not in skip and now_at[1] and len(wears) + (first in game.badges) < 3:
            # The end-game carry is here: what somebody without a build of his own wore for him goes over
            for b in sorted(board, key=lambda b: -len(b["items"])):
                on = [k for k in b["items"] if k not in wears and k != "LL" and (k in listed or likes(static, first).get(k, 0) >= OFTEN)]
                # Not from somebody with far more stars and cost: a star counts 1.8 times. Our own numbers
                strong = lambda x: static["champions"][x["id"]]["cost"] * 1.8 ** (lineup.stars(x["count"]) - 1)
                if b["id"] != first and b["id"] not in comps_open[0]["builds"] and on and 1.5 * strong(lead) >= strong(b):
                    move = {"from": b["id"], "to": first, "items": sorted(on, key=lambda k: k not in listed)[:3 - len(wears) - (first in game.badges)]}
                    wears = [*wears, *move["items"]]     # those places are taken
                    break
        waits = [k for k in listed if k not in wears][:max(0, 3 - len(wears) - (lead["id"] in game.badges))]
    else:
        waits = [k for k, u in wanted_later(static, board, comps_open[0]) if u == first] if aim and not ending else []
        wears = [k for b in board if b["id"] not in comps_open[0]["builds"] for k in b["items"] if likes(static, first).get(k, 0) >= OFTEN]
    if aim and now_at[1] and (lead or not ending) and len(wears) < 3 and "LL" not in wears and not (lead and lead["id"] in skip):
        got = []
        for want in ([(k, first) for k in waits], [(k, first) for k, x in likes(static, first).items() if x >= OFTEN and k not in (*wears, *static.get("banned", ()))],
                     # Who holds and stays in the comp himself fills up with his own before a second carry gets any
                     [(k, lead["id"]) for k, x in likes(static, lead["id"], lead["role"]).items() if x >= OFTEN and k not in (*wears, *static.get("banned", ()))]
                     if lead and lead["id"] != first and lead["id"] in {u["id"] for u in comps_open[0]["units"]} else [],
                     # My end-game carry stands there with a place free: a good item for them beats a second tank's
                     [(k, first) for k, x in likes(static, first).items() if x >= OFTEN * 2 / 3 and k not in (*wears, *static.get("banned", ()))]
                     if "carry" in picks and lead and lead["id"] == first else []):
            if got or any(p["unit"] == lead["id"] for p in result["plan"] if lead):
                break
            if lead:
                got = [{"item": k, "unit": lead["id"], "score": 0.0, "why": ["pro item"]} for k, _ in want if not Counter(k) - Counter(comps)][:1]
            else:
                got = later_item(static, board, comps, comps_open[0], game.team or None, skip, want=want)
        if got:
            rest = Counter(comps) - Counter(got[0]["item"])
            result["plan"] = got + [p for p in suggest(static, board, rest, opponents, builds, strict=True, standins=hold)["plan"] if not lead or p["unit"] != lead["id"]]
    # The first carry and tank come first: with few components, nothing they still
    # need goes into an item for the second ones
    if loose < 4:
        need = {c for b in board if b["carry"] or b["tank"] for p in result["units"].get(b["id"], ()) for c in p["item"]}
        result["plan"] = [p for p in result["plan"] if p.get("for") or lead and p["unit"] == lead["id"] or p["unit"] not in second.values() or not need & set(p["item"])]
    # With a comp to head for, somebody who won't be in it gets items only as my main tank or for
    # somebody who comes later
    ends = set(hold) | picked | {b["id"] for b in board if b["tank"] or b["carry"] and not chosen} | ({u["id"] for u in comps_open[0]["units"]} if aim else set(second.values()))
    result["plan"] = [p for p in result["plan"] if p.get("for") or p["unit"] in ends]
    # Somebody I only guess from my traits gets no item tip
    result["plan"] = [p for p in result["plan"] if p["unit"] not in game.leaving and not game.units.get(p["unit"], {}).get("auto")]
    # Who sits on the bench gets no items, nor somebody I see nowhere
    with game.lock:
        fights = (game.team or set()) | game.there if game.faced is not None else None
        # Named nowhere for a moment: a tip that already stands there stays
        blurred = {p["unit"] for p in (game.build_shown or (0, ()))[1] if p["unit"] in game.units and (p["unit"] not in game.sees or not game.team)}      # his spare on the bench has a name, he on a glowing hex may not
        tired = {k for k, r in game.build_since.items() if now_at[1] and rounds(now_at[1]) - r >= 3}
    # Built a moment ago and not seen on him yet: that slot is taken
    slots = {b["id"]: len(b["items"]) + (b["id"] in game.badges) + sum(u == b["id"] and i not in b["items"] for u, i in made) for b in board}
    may = lambda p: (p["unit"], p["item"]) not in made | tired and slots.get(p["unit"], 0) < 3 and (not fights or p["unit"] in fights | blurred)
    result["plan"] = [p for p in result["plan"] if may(p)]
    result["second"] = second
    # Nothing perfect to build: pros still build within a round or two, so then something good. Only
    # what the end-game carry has half of waits for the other half, unless I sit on a pile
    if not result["plan"] and now_at[1] and board and loose >= 2 and now_at[1] >= (2, 1):
        spare = beyond(comps, waits) if calm_ and loose < PILE else comps
        busy = skip | ({lead["id"]} if lead else set())        # who wears the first carry's items keeps his places for them
        later = wanted_later(static, board, comps_open[0], {*hold.values(), first})
        if not ending and len(wears) < 3 and "LL" not in wears:
            # What a holder wears ends up on somebody: until my end-game carry has his three, a damage item is his
            later = [(k, u) for k, u in later if static["champions"][u]["role"] == "tank"]
        late = lambda any_: later_item(static, board, spare, comps_open[0], game.team or None, busy, any_, later) if aim and not ending else []
        result["plan"] = late(False)
        if not result["plan"]:
            okay = okay_items(static, board, comps_open[0], hold, second, not aim, now_at[1] >= (4, 1))
            if ending:                           # every item counts now, on anybody who fights and whom pros give it
                okay = {b["id"]: {k for k, x in likes(static, b["id"], b["role"]).items() if x >= OFTEN / 3 and k not in banned} | okay.get(b["id"], set()) for b in board}
            if calm_:                            # no place on the carry goes to something else
                okay = {u: ks for u, ks in okay.items() if not any(b["id"] == u and b["carry"] for b in board)}
            result["plan"] = suggest(static, board, spare, opponents, builds, only=okay)["plan"] or late(True)
            if not result["plan"] and now_at[1] >= (3, 1) and "xReforger" not in (game.bench_try or ()):
                # Parts that nobody needs win no fight either: any tank item pros use, on the main tank
                front = {b["id"]: {k for k, x in likes(static, b["id"], b["role"]).items() if x >= OFTEN / 3 and k not in banned} for b in board if b["tank"]}
                result["plan"] = suggest(static, board, spare, opponents, builds, only=front)["plan"][:1]
    # Whoever carries now without a place in the comps I head for: only an item that a carry of theirs takes over
    if not ending and board and (now_at[1] or (0, 0)) < (4, 1):
        heads = comps_open[:1] if chosen else comps_open[:3]
        stay = {u["id"] for c in heads for u in c["units"]} | picked
        heir = lambda k: next((c["carry"] for c in heads if likes(static, c["carry"]).get(k, 0) >= OFTEN), None)
        for p in result["plan"]:
            if not p.get("for") and p["unit"] not in stay and not any(b["id"] == p["unit"] and b["tank"] for b in board):
                p["heir"] = heir(p["item"]) or ""
        result["plan"] = [p for p in result["plan"] if p.get("heir") != ""]
    game.holder = next(((first, p["unit"]) for p in result["plan"] if p.get("for") == first), game.holder)
    if move:                                     # what he gets from somebody else isn't built a second time
        result["plan"] = [p for p in result["plan"] if p["unit"] != first or p["item"] not in move["items"]]
    # The end-game carry is here with a place free: what pros give him goes on nobody else first
    if (chosen or "carry" in picks) and lead and lead["id"] == first and "LL" not in wears and (not fights or first in fights | blurred):
        free = 3 - max(len(wears) + (first in game.badges), slots.get(first, 0)) - sum(p["unit"] == first for p in result["plan"])
        for p in result["plan"]:
            if free > 0 and p["unit"] != first and likes(static, first).get(p["item"], 0) >= OFTEN and p["item"] not in {
                    *wears, *(q["item"] for q in result["plan"] if q["unit"] == first)}:
                p["unit"], free = first, free - 1
                p.pop("for", None)
    result["plan"] = steady_build(game, [p for p in result["plan"] if may(p)], board, comps,
                                  (tuple(sorted(comps.items())), now_at[1], (locked, *sorted(picks.items())), bool(chosen and lead and lead["id"] == first and first in (fights or {first}))), may)
    used = Counter()                             # never more than three in all
    for p in list(result["plan"]):
        used[p["unit"]] += 1
        if slots.get(p["unit"], 0) + used[p["unit"]] > 3:
            result["plan"].remove(p)
    game.asked_build = [(p["unit"], p["item"]) for p in result["plan"]]
    for p in result["plan"]:                     # a stand-in carry's items are for somebody else too
        to = hold.get(p["unit"])
        if to and static["champions"][to]["role"] != "tank" and (p["item"] in builds.get(p["unit"], ()) or likes(static, to).get(p["item"], 0) >= OFTEN):
            p.setdefault("for", hold[p["unit"]])
    # Every item tip says why it is on that champion
    jobs = {**{u["id"]: "stays in your comp to the end" if aim else "belongs to the comp that fits you best so far" for u in comps_open[0]["units"]},
            **{u: f"is your second {job}" for job, u in second.items()},
            **{b["id"]: "is your main tank" if b["tank"] else "is your carry now" for b in board if b["tank"] or b["carry"] and not hold.get(b["id"])},
            **({first: "is your end-game carry"} if aim and first in here else {})}
    for p in result["plan"]:
        if p.get("heir"):
            p["job"] = f"is your carry now, and {static['champions'][p['heir']]['name']} can take it over later"
            continue
        low = (now_at[5] or 100) <= LAST
        urgent = f"fights now, and with {now_at[5]} health left every item counts"
        # With little health left that is the reason, also for somebody who has a job
        p["job"] = (urgent if low and p["unit"] in here and (fights is None or p["unit"] in fights) and p["unit"] != first else None) or jobs.get(p["unit"]) or (
            urgent if low else "fights now, and this late every item counts" if ending else "")
    if move:                                     # what I can build for him right now takes its place first
        room_ = 3 - len(lead["items"]) - (first in game.badges) - sum(p["unit"] == first for p in result["plan"])
        move["items"] = [k for k in move["items"] if k not in {p["item"] for p in result["plan"]}][:max(0, room_)]
    # What the loose halves wait for, while there is nothing to build
    halves, waiting_for = Counter(comps), []
    for k in waits if aim and not result["plan"] and loose >= 2 else ():
        if not Counter(k) - halves:              # he has both: he was told, and left it
            continue
        c = next((c for c in k if halves[c]), None)
        if c:
            halves[c] -= 1
            waiting_for.append((c, k.replace(c, "", 1), k))
    more = []
    if aim:                                      # the carousel tip and "Keep the ..." ask for the same half
        more = [{"component": o, "item": k, "unit": first, "score": 0.0} for _, o, k in waiting_for]
        tanks = max((len(b["items"]) for b in board if b["tank"] or b["id"] == second.get("tank")), default=0)
        if not more and waits and len(wears) <= tanks and "LL" not in wears:
            # Not one more tank item while the carry has fewer: the half that most of his items need
            use = Counter(c for k in waits for c in set(k))
            pairs = [(k, c) for k in waits for c in k if not comps.get(c) or k == c + c]
            if pairs:                            # one that finishes an item with a loose half comes first
                k, c = max(pairs, key=lambda kc: (comps.get(kc[0].replace(kc[1], "", 1), 0) > 0, use[kc[1]]))
                more = [{"component": c, "item": k, "unit": first, "score": 0.0}]
        result["wants"] = (more + [w for w in result["wants"] if w["component"] not in {m["component"] for m in more}])[:3]
    result["stores"] = storing(static, board, comps_open[0], {*hold, *second.values(), *(b["id"] for b in board if b["carry"] or b["tank"])})
    result["holds"] = hold
    # What the tip builds "for" somebody shows in their row too: the row and the tip are one plan
    result["planned"] = {u: [p["item"] for p in result["plan"] if p.get("for") == u] for u in {p.get("for") for p in result["plan"]} if u}
    tools = tool_tips(static, game.bench_try or (), board, comps_open[0] if aim else None,
                      beyond(comps, [*waits, *wanted_now(static, board, builds, comps)]), not result["plan"] and now - game.__dict__.get("lying_at", 0) > 5 and not (now_at[1] and now_at[1][1] == 7))
    result["rows"] = item_rows(static, board, comps_open[0] if aim and not ending else None, second, hold, result["stores"], fights, picks)
    steady_picks(game, board, result["units"])
    # The row of items and the tip are one plan: what the tip builds takes a place in the row
    for b in board:
        row, now_ = result["units"].get(b["id"], []), [p for p in result["plan"] if p["unit"] == b["id"]]
        if any(p["item"] not in {q["item"] for q in row} for p in now_):
            new = [p["item"] for p in now_]
            result["units"][b["id"]] = (now_ + [q for q in row if q["item"] not in new])[:max(0, 3 - len(b["items"]))]
    # Somebody who wears nothing and for whom nothing is planned says nothing in the rows
    wearing = {b["id"] for b in board if b["items"]}
    result["rows"] = {job: [r for r in rows if r["later"] or r["id"] in wearing or result["units"].get(r["id"])]
                      for job, rows in result["rows"].items()}
    # What every champion on my board would wear: the comp's build, else what pros use most on them
    result["carry"] = real
    result["full"] = {u: game.fixed.get(u) or full_build(static, comps_open[0], u) if chosen else full_build(static, comps_open[0], u)
                      for u in [real, *comps_open[0]["builds"], *(b["id"] for b in board)]}
    if offered and all(n in static["augments"] for n in offered):
        augments = rate_augments(static, offered, mine, comps_open, board, taken, level, owned,
                                  not chosen and not took and (not now_at[1] or now_at[1][0] == 2),
                                  now_at[1], now_at[5], comps, game.__dict__.get("augment_told"))
        game.augment_told = augments[0]["name"]
    else:
        augments = rate_items(static, offered, comps_open[0], board, builds, hold, comps, waiting,
                              () if chosen else comps_open[1:3], fights, unlikely) if offered else []
    # Who could use an artifact best, to show next to the normal items
    rank = {"S": 0, "A": 1, "B": 2, "C": 3}
    artifacts = {u: [x["name"] for x in sorted(static["specials"].values(), key=lambda x: rank[x["tier"]])
                     if u in x["users"]] for u in {b["id"] for b in board} | set(comps_open[0]["builds"])}
    # My exact board, once a free spot has been there for a moment
    with game.lock:
        team = set(game.team) if game.team and owner == "me" and all(k in owned for k in game.team) else None
        stands = game.counted()
        if team is not None and level is not None and game.seats is not None and (stands is None or min(stands, room) != len(team)):
            team = None                          # the picture shows more or fewer: I don't know this board
        if team is not None and game.full and level is not None and len(team) < room:
            team = None                          # as many bars as places: two of one champion, no free spot
        sign = game.has_place(now) if not rules.get("gap") and not rules.get("solo") else None
        if team is not None and level is not None and sign and len(team) >= room:
            team = None                          # the game says that a place is free, so I counted somebody who isn't there
        free = team is not None and level is not None and len(team) < room
        game.free_at = (game.free_at or now) if free else None
        if free and (now - game.free_at < 1.5 or game.covered(now) or rules.get("gap") and len(team) == room - 1):
            team = None
    # The strongest board with what I have right now
    ready = None
    if level and board:
        copies = {k: owned.get(k, 1) for k in owned}
        on = team if team is not None else (game.there & set(owned) if game.faced is not None else set()) or {b["id"] for b in board} - bench
        # Champions on my board I can't name: they keep their places, and with one or
        # two of them the rest still tells who would be stronger
        dark = 0
        if team is None and owner == "me" and game.faced is not None and game.stand and on <= game.there and not game.stale(now):
            dark = max(0, room - len(on)) if not game.has_place(now) else max(0, game.stand - len(on))
        part = 0 < dark <= 2 and len(on) > dark and not rules.get("gap") and not rules.get("solo")
        # only champions I saw being bought and that are not in doubt
        shaky = game.shaky() | game.unsure_of(now)
        with game.lock:
            rest = {k for k in owned if k not in on and k not in game.doubt and k not in shaky
                    and not game.units.get(k, {}).get("auto")}
            if part or team is not None and len(team) >= room:      # he saw that tip long enough and doesn't want it
                rest -= {k for k, n in game.passed.items() if n == lineup.stars(copies.get(k, 0))}
        ready = ready_board(json.dumps([sorted((k, copies[k]) for k in on), sorted((k, copies[k]) for k in rest),
                                        [s for s in now_at[0] if s and s != "?" and not rules.get("closed")], max(1, room - dark), now_at[4],
                                        sorted((b["id"], b["items"]) for b in board if b["items"]),
                                        sorted(u["id"] for u in comps_open[0]["units"]),
                                        sorted((set(comps_open[0]["builds"]) | set((static["plans"].get(
                                            comps_open[0]["name"]) or {"roll": []})["roll"]))
                                               & (set(owned) | {u["id"] for u in comps_open[0]["units"]})),
                                        now_at[1][0] if now_at[1] else 2, (streak or 0) <= -2, sorted(collab or ()), team is not None or part,
                                        core_traits(static, on, comps_open[0]) if chosen and team is not None else [],
                                        sorted({c["carry"] for c in comps_open[:3]} & set(owned)),
                                        sorted(game.stood & set(owned)) if rules.get("stay") else [], bool(chosen),
                                        static["pros"]["date"] + str(static["pros"]["live"]),
                                        # what the trait list counts above the champions on my board: a worn emblem
                                        {t: n for t in set(game.emblems) if (n := min(list(game.emblems).count(t), (game.my_traits or {}).get(t, 0)
                                             - sum(t in static["champions"][u]["traits"] for u in on))) > 0},
                                        *buy_focus(static, comps_open[0], game.main)]))
        ready = {**ready, "exact": team is not None, "field": sorted(on), "dark": dark, "mine": sorted(owned), "rest": sorted(rest), "purse": now_at[4],
                 "given": [comps_open[0]["name"], bool(chosen), (now_at[4] or 0) // 10, sorted((b["id"], sorted(b["items"])) for b in board if b["items"])],
                 "buy": [{**b, "why": f"another {b['id']} for {lineup.stars(owned[b['id']]) + 1} stars"}
                         if b["id"] in owned and b["why"].startswith("a key") and lineup.stars(owned[b["id"]]) < 3 else b
                         for b in ready["buy"]]}
        if dark > 1 or dark and (len(ready["put"]) != len(ready["out"]) or any(
                u in game.odd or u in (game.team or ()) or game.sees.get(u, 0) < copies[u] for u in ready["put"])
                or now - game.looked > 2.5):
            # too little to go by for a swap, or he may be the one I can't name: only whom to buy
            ready["held"] = dark <= 2 and bool(ready["put"] or ready["out"])
            ready.update(put=[], out=[], team=sorted(on | {b["id"] for b in ready["buy"]} & set(ready["team"]),
                                                    key=lambda u: (static["champions"][u]["role"] != "tank", static["champions"][u]["cost"], u)))
        # Somebody who came to my board this moment may be a misread name: no swap yet
        if ready["out"] and any(now - game.joined.get(u, 0) < 4 for u in ready["out"]) and now_at[1] and now_at[1] >= (2, 1):
            ready.update(put=[], out=[], team=sorted(on), held=True)
        # Two copies to sell, but the bench shows one for sure: only that one
        for x in ready["sell"] or ():
            seen = game.seen_copies(x["id"]) if x["id"] in game.units and x["all"] and x["n"] == 2 else 2
            if seen < 2:
                less, before = static["champions"][x["id"]]["cost"], ready["gold"]
                ready = {**ready, "gold": before - less, "sell": [{**y, "n": 1} if y["id"] == x["id"] else y for y in ready["sell"]]}
                if ready["sell_why"] == "interest" and ready["left"] is not None and (ready["left"] + before - less) // 10 <= ready["left"] // 10:
                    ready["sell"] = []           # no longer enough for the next step
                    break
        # A copy to sell has to be one I see, and nobody I can't name may be hiding a better reason to keep him
        ready["spare"] = [x for x in ready["spare"] if game.faced is not None and team is not None and x["id"] not in game.odd
                          and game.sees.get(x["id"], 0) >= copies.get(x["id"], 0)]
        if game.faced is not None:
            ready["sell"] = [x for x in ready["sell"] if game.sees.get(x["id"], 0) >= copies.get(x["id"], 0)]
        # What I told him to sell a moment ago is not what he plays next, nor the other way round
        if now_at[1]:
            at, said = rounds(now_at[1]), game.said
            for u in ready["next"] + ready["put"] + [b["id"] for b in ready["buy"]]:
                said[u] = ("keep", at) if said.get(u, ("", -9))[0] != "sell" or at - said[u][1] > 5 else said[u]
            ready["next"] = [u for u in ready["next"] if said[u][0] == "keep"]
            ready["sell"] = [x for x in ready["sell"] if not x["all"] or said.get(x["id"], ("", -9))[0] != "keep" or at - said[x["id"]][1] > 3]
            if not game.stale(now):
                said.update({x["id"]: ("sell", at) for x in ready["sell"] if x["all"]})
        ready["gold"] = sum(static["champions"][x["id"]]["cost"] * x["n"] for x in ready["sell"])
        if ready["sell_why"] == "interest" and ready["left"] is not None and (ready["left"] + ready["gold"]) // 10 <= ready["left"] // 10:
            ready["sell"] = []
        ready["next"] = [u for u in ready["next"] if u not in game.there and u not in (game.team or ())]
        # Somebody I can't name yet sits on the bench, or the board is full after all: nothing to fill
        full = game.full or game.covered(now)
        if game.faced is not None and (game.nameless or full):
            plan = () if full else {u["id"] for u in comps_open[0]["units"]}
            stay = [{**b, "why": "part of your comp" if b["why"].startswith("fills") else b["why"].replace(" and fills your free spot", "")}
                    for b in ready["buy"] if not b["why"].startswith("fills") or b["id"] in plan]
            if len(stay) < len(ready["buy"]) and not full:
                ready.update(ready["own"])       # then somebody from the bench takes that spot
            ready["buy"], ready["quiet"] = stay, "full" if full else "bench"
        if len(game.seats or ()) >= 9 and (full or len(game.team or ()) >= (level or 99)) and not ready["sell"]:
            # The game refuses whoever doesn't finish a star while every place on the bench is taken
            ready["buy"] = [b for b in ready["buy"] if b["why"].startswith("makes")]
        if game.stale(now):
            # Nor is a buy for a free spot, while somebody on the bench could take it
            ready.update(put=[], out=[], sell=[], spare=[], exact=False, dark=0, held=True,
                         buy=[b for b in ready["buy"] if not (game.faced and b["why"].startswith("fills"))])
            look, since = game.seats_try
            if any(now_at[0]) and look and not look[0] and now - since > 2 and game.has_place(now):      # an empty bench has nobody to put in
                ready["team"] = [u for u in ready["team"] if u in on or u not in owned]
        # A free place for sure, also when I can't name everybody on my board
        ready["open"] = not game.stale(now) and not rules.get("gap") and not rules.get("solo") and (
            sign if sign is not None else game.open_at is not None and now - game.open_at > 3)
        if game.faced is not None and game.stand and game.stand >= room:
            ready["twin"] = None                 # the game put the second copy there itself
        ready["sits"] = bool(game.faced)         # somebody is on the bench
        # Whom of them I know for sure: the one who does most for the board there is
        known = [u for u in game.sees if u in copies and u not in on and u not in game.there and u not in (game.team or ())
                 and u not in game.dim and u not in game.odd] if game.faced and now - game.looked < 8 else []
        ready["who"] = max(known, key=lambda u: (lineup.strength({**static, "aim": lineup.AIMED if chosen else lineup.AIM}, [*sorted(on), u], copies,
                           {b["id"]: b["items"] for b in board}, {x["id"] for x in comps_open[0]["units"]}), u), default=None)
        # Only second copies on the bench: one of those fights too, the strongest of them
        ready["again"] = max(game.again, key=lambda u: (static["champions"][u]["cost"] * 1.8 ** (game.again[u] - 1), u), default=None) \
            if game.faced and not ready["who"] and now - game.looked < 8 else None
        # Nobody left out in silence: whom I can't name is shown as a question mark
        if not ready["exact"] and now_at[1] and now_at[1] >= (2, 1) and not game.has_place(now):
            ready["dark"] = max(ready["dark"], room - len(ready["team"]), room - len(ready["field"]))
        # The board shown holds only mine and what a tip says to buy
        ready["team"] = [u for u in ready["team"] if u in copies or any(b["id"] == u for b in ready["buy"])]
        ready = steady_board(game, ready, now, (tuple(now_at[0]), level, now_at[1]), static)
        if (team is not None or dark) and now_at[1] and now_at[1][1] != 4:
            game.ask(ready["put"])
        if (team is not None or dark) and now_at[1]:
            game.pass_by({k: lineup.stars(copies[k]) for k in ready["put"]}, rounds(now_at[1]))
        game.leaving = set(ready["out"]) if ready["exact"] or ready["dark"] == 1 else set()
        game.advise_sale({x["id"]: x["n"] for x in ready["sell"] if not x["all"]})
    scout = whom_to_scout(opponents, comps_open[0] if comps_open else None, upgrades, now)
    need = lambda c: 9 if static["plans"][c["name"]]["style"].startswith("reroll") else 3
    other = next(((c["name"], c["carry"]) for c in comps_open[1:] if not c["rivals"]
                  and coach_.COPIES.get(static["champions"][c["carry"]]["cost"], 0) - held.get(c["carry"], 0) >= need(c) + 3), None)
    named = lambda p: {"item": static["items"][p["item"]]["name"], "unit": p["unit"], "for": p.get("for"), "job": p.get("job", ""), "end": bool(aim and p.get("for") == first), "stays": p["unit"] in {u["id"] for u in comps_open[0]["units"]},
                       "pro": likes(static, hold.get(p["unit"], p["unit"])).get(p["item"], 0) >= OFTEN or p["item"] in {*builds.get(p["unit"], ()), *static["best"].get(p["unit"], ()), *static["pros"]["builds"].get(p["unit"], ())}}
    # What to take from the carousel, by the same rules as for an anvil, and what if it's gone
    parts_liked = [{"component": parts_[r["name"]], "name": r["name"], "why": r["why"], "score": r["score"]}
             for parts_ in [{c["name"]: k for k, c in static["components"].items()}]
             for r in rate_items(static, list(parts_), comps_open[0], board, builds, hold, comps, waiting, () if chosen else comps_open[1:3], fights, unlikely) if r["score"] > 1]
    # On the carousel itself only what is still there counts
    live, gone = game.carousel(), None
    if live:
        codes = {c["name"]: k for k, c in static["components"].items()}
        there = [n for n, k in codes.items() if "c" + k in live[0]]
        rated = [{"component": codes[r["name"]], "name": r["name"], "why": r["why"], "score": r["score"]}
                 for r in (rate_items(static, there, comps_open[0], board, builds, hold, comps, waiting, () if chosen else comps_open[1:3], fights, unlikely) if there else [])
                 if r["score"] > 0]
        if rated:
            first_ = parts_liked[0] if parts_liked else None
            if first_ and first_["name"] not in there:
                gone = first_["name"] + (" is taken" if "c" + first_["component"] in live[1] else " isn't on this carousel")
            parts_liked = rated
    want = parts_liked[0] if parts_liked else None
    # From 5-4 on the carousel has finished items: seen in all three recorded matches that got there
    whole = None
    if now_at[1] and now_at[1][0] >= 5:
        whole = [p for b in sorted(board, key=lambda b: (not b["carry"], not b["tank"]))
                 for p in result["units"].get(b["id"], [])[:2]]
        if live and any(len(k) == 2 for k in live[0]):
            left_ = [p for p in whole if p["item"] in live[0]]
            if whole and left_[:1] != whole[:1]:
                gone = static["items"][whole[0]["item"]]["name"] + (" is taken" if whole[0]["item"] in live[1] else " isn't on this carousel")
            whole = left_
    # The same carousel tip all round, as long as it still makes sense
    kept = game.__dict__.get("carousel_tip")
    if want and now_at[1]:
        same = next((x for x in parts_liked if kept and kept[0] == now_at[1][0] and x["component"] == kept[1] and x["score"] > parts_liked[0]["score"] - 1), None)
        carrys = next((x for x in parts_liked if more and x["component"] == more[0]["component"]), None)
        want = carrys or same or want            # the end-game carry before a tank who has as many items already
        if not gone:
            game.carousel_tip = now_at[1][0], want["component"]
        others = [x for x in parts_liked if x is not want]      # always a second choice, a third only if it is near
        want = {"component": want["name"], "why": want["why"],
                "else": [x["name"] for n, x in enumerate(others[:2]) if not n or x["score"] > .4 * want["score"]]}
    if ready:                                    # the buy that matters most first: a missed one costs most
        # Main carry and main tank first, then the second ones, the rest last. A cheap star early saves health
        lead = comps_open[0]
        front = {lead["carry"], *(b["id"] for b in board if b["carry"] or b["tank"]),
                 *sorted((u["id"] for u in lead["units"] if static["champions"][u["id"]]["role"] == "tank"),
                         key=lambda u: -static["champions"][u]["cost"])[:1]}
        early_ = not now_at[1] or now_at[1][0] <= 3
        ready["buy"] = sorted(ready["buy"], key=lambda b: (
            0 if b["id"] in front or early_ and b["why"].startswith("makes") and static["champions"][b["id"]]["cost"] <= 2
            else 1 if b["id"] in second.values() else 2,
            0 if b["why"].startswith("makes") else 1 if b["why"].startswith(("a key", "another")) else 2))
    took_ = whole and {"unit": whole[0]["unit"], "item": named(whole[0])["item"], "component": None,
                       "else": list(dict.fromkeys(named(p)["item"] for p in whole if p["item"] != whole[0]["item"]))[:2]} or want
    if took_ and gone:
        took_ = {**took_, "why": f"{gone}. " + (took_.get("why") or f"A finished item for {took_['unit']}")}
    play = coach(static["champions"], comps_open[0], static["plans"].get(comps_open[0]["name"])
                 or own_plan(static, comps_open[0]), owned,
                 [b["id"] for b in sorted(board, key=lambda b: (not b["carry"], not b["tank"]))],
                 *now_at, ready=ready, field=team, boards=static["boards"].get(comps_open[0]["name"]), augment=augments,
                 take=took_,
                 craft=(),                    # no tips on what to build on whom: the list shows each one's best
                 tools=tools, move=None, halves=(),
                 scout=scout, held=held, other=other, streak=streak, loose=loose, rivals=rivals, taken={**rules, "room": room} if rules else None, rolling=game.roll_told == (now_at[1], level), locked=bool(chosen))
    stars = tuple(sorted((u, lineup.stars(n)) for u, n in owned.items() if n >= 3))
    hold_gold(game, play["steps"], (now_at[1], level, game.locked), stars, now_at[4], now, now_at[5], now_at[3], comps_open[0]["name"])
    if any(s["do"].startswith("Roll") and "next round" not in s["do"] for s in play["steps"]):
        game.roll_told = now_at[1], level           # a roll once begun isn't called off halfway
    # Who should have the Bias, all the time Heartsteel is played, seen or not
    bias = augments_.bias_pick(static, game.taken, board, team if team is not None else game.there & set(owned),
                               mine, now, picks, comps_open[0] if chosen else None)
    if team is not None and not offered and not game.stale(now):
        tip = augments_.bias_tip(static, game.taken, board, team, mine, now, picks)
        if tip:
            play["steps"] = play["steps"][:3] + [{"do": tip[0], "why": tip[1]}]
    return {
        "pros": {**{k: static["pros"][k] for k in ("games", "players", "date")},
                 "wanted": bool(getattr(watcher, "learner", None) and watcher.learner.wants_window)},
        "rec": watcher.recorder.state() if getattr(watcher, "recorder", None) else None,
        "auto": game.auto_bench, "icons": watcher.icon_count, "early": early, "play": {**play, "pro": "" if early else play["pro"]}, "unsure": game.unsure and not (now_at[1] and now_at[1][0] > 1 and now_at[1][1] == 4),       # a carousel is nobody's board
       
        "roles": rules.get("role", {}), "took": [{"name": n, "says": augments_.SAYS.get(augments_.base(n), ""), "counts": bool(augments_.effect(n))} for n in took],
        "status": watcher.status, "reading": watcher.reading, "windows": watcher.windows,
        "owner": owner, "seen": seen, "board": board, "components": comps, "lying": waiting,
        "myTraits": active_traits(static, mine), "comps": comps_open, "scouted": len(boards),
        "ready": ready, "main": picks, "locked": chosen and locked, "better": better, "choice": pick, "before": not chosen and game.way["before"] if now - game.way["since"] < 30 else None, "rivals": dict(rivals), "held": held, "faced": faced, "scout": scout, "augments": augments, "artifacts": {u: a for u, a in artifacts.items() if a},
        "opponents": [{"name": o["name"], "next": o["next"], "dead": o["dead"],
                       "age": int((now - o["seen"]) / 60) if o["seen"] else None,
                       "units": o["units"], "like": looks_like(static, o["units"]),
                       "traits": active_traits(static, o["traits"])}
                      for o in opponents],
        "bias": bias,
        "shop": now_at[0], "collab": sorted(collab) if collab else None,
        "crowded": [[t, n] for t, n in sorted(taken.items(), key=lambda x: (-x[1], x[0])) if n >= 2][:6],
        **result}


def act(static, game, watcher, a):
    """Manual corrections from the window."""
    do, uid = a.get("do"), a.get("id")
    with game.lock:
        if do == "add" and uid in static["champions"]:
            game.add_unit(uid, manual=True)
        elif do == "remove":
            game.units.pop(uid, None)
            game.removed.add(uid)
        elif do == "main" and uid in static["champions"]:     # my main carry or tank, a second click undoes it
            role = game.units.get(uid, {}).get("role") or static["champions"][uid]["role"]
            job = "tank" if role == "tank" else "carry"
            if game.main.get(job) == uid:
                del game.main[job]
            else:
                game.main[job] = uid
        elif do == "component" and a.get("c") in COMPONENTS:
            c = a["c"]
            game.components[c] = max(0, min(12, game.components.get(c, 0) + (
                1 if a.get("n", 1) > 0 else -1)))
        elif do == "built" and uid in game.units and a.get("item") in static["items"]:
            u = game.units[uid]
            if len(u["items"]) < 3:
                u["items"].append(a["item"])
                for c in a["item"]:
                    game.components[c] = max(0, game.components.get(c, 0) - 1)
        elif do == "unitem" and uid in game.units and a.get("item") in game.units[uid]["items"]:
            game.units[uid]["items"].remove(a["item"])
        elif do in ("next", "dead") and isinstance(a.get("name"), str):
            o = game.opponent(a["name"])
            on = not o[do]
            o["auto_dead"] = False
            if do == "next":
                for x in game.opponents.values():
                    x["next"] = False
            o[do] = on
        elif do == "lock":
            known = {c["name"] for c in (game.__dict__.get("ready_for") or static)["meta"]}     # those of an augment too
            game.locked = a["name"] if a.get("name") in known and a["name"] != game.locked else None
            if game.locked:                      # the newest click counts: a choice from outside this comp goes
                units = {u for c in (game.__dict__.get("ready_for") or static)["meta"] if c["name"] == game.locked for u in c["units"]}
                game.main = {job: u for job, u in game.main.items() if u in units}
        elif do == "mine":                       # "the board on screen is mine"
            wrong = game.owner
            if wrong != "me":
                game.opponents.pop(wrong, None)
            game.owner, game.hint, game.my_traits, game.shown = "me", None, {}, None
            game.force_me = True
            game.unsure = False
        elif do == "window" and isinstance(a.get("id"), list) and len(a["id"]) == 2:
            watcher.choose(a["id"])
        elif do == "windows":
            watcher.choose_again()
        elif do == "reset":
            game.reset()
            game.names, game.names_try = [], []
        elif do == "debug":
            watcher.want_debug = True
    if getattr(watcher, "recorder", None):       # outside the lock: these touch the disk
        if do == "record":
            watcher.recorder.toggle()
        elif do == "recordings":
            watcher.recorder.show()


def make_handler(static, game, watcher, port):
    with open(os.path.join(HERE, "ui.html"), encoding="utf-8") as f:
        page = f.read().encode()
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, ctype="application/json", code=200):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            if self.headers.get("Host") in hosts:
                return True
            self.send({"error": "forbidden"}, code=403)
            return False

        def do_GET(self):
            if not self.allowed():
                return
            if self.path == "/":
                self.send(page, "text/html")
            elif self.path == "/api/static":
                self.send({k: v for k, v in static.items() if k not in ("pros", "without", "banned")})
            elif self.path == "/api/bis":
                self.send(lookup(static))
            elif self.path == "/api/state":
                self.server.polled = self.server.opened = True
                try:
                    state = view(static, game, watcher)
                except Exception:                # keep running, show it in the console
                    traceback.print_exc()
                    return self.send({"error": "internal"}, code=500)
                self.send(state)
            else:
                self.send({"error": "not found"}, code=404)

        def do_POST(self):
            if not self.allowed():
                return
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                return self.send({"error": "json only"}, code=415)
            try:
                big = self.path == "/api/pros"
                size = min(int(self.headers.get("Content-Length") or 0), 8_000_000 if big else 20_000)
                body = json.loads(self.rfile.read(size))
                if big:
                    if getattr(watcher, "learner", None):
                        watcher.learner.receive(body)
                    return self.send({"ok": True})
                if body.get("do") == "quit":
                    self.send({"ok": True})
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                if body.get("do") == "bye":      # the window is closing, or only reloading
                    self.send({"ok": True})
                    self.server.polled = False
                    threading.Thread(target=stop_after_bye, args=(self.server,), daemon=True).start()
                    return
                act(static, game, watcher, body)
                self.send(view(static, game, watcher))
            except (ValueError, AttributeError, TypeError, KeyError) as e:
                self.send({"error": str(e)}, code=400)

    return Handler


def open_window(url):
    """A small separate window. It behaves like any other window."""
    if sys.platform != "win32":
        return webbrowser.open(url)
    roots = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
    exe = next((p for sub in (r"Microsoft\Edge\Application\msedge.exe",
                              r"Google\Chrome\Application\chrome.exe")
                for p in (os.path.join(r, sub) for r in roots if r) if os.path.exists(p)), None)
    if not exe:
        return webbrowser.open(url)
    subprocess.Popen([exe, f"--app={url}", "--window-size=440,800", "--no-first-run",
                      f"--user-data-dir={os.path.join(HERE, 'window-profile')}"])


def stop_after_bye(server, wait=5):
    """The window said goodbye: stop unless a page asks for the state again."""
    time.sleep(wait)
    if not server.polled:
        print("The window was closed, so the helper has stopped.")
        server.shutdown()


def stop_when_closed(server):
    """Stop reading the screen a while after the window was closed. Counts
    ticks instead of comparing clocks, so waking from sleep doesn't stop it."""
    idle = 0
    while idle < 18:                             # 3 minutes; hidden windows poll slowly
        time.sleep(10)
        idle = 0 if server.polled or not server.opened else idle + 1
        server.polled = False
    print("The window was closed, so the helper has stopped.")
    server.shutdown()


def main():
    ap = argparse.ArgumentParser(description="TFT Item Helper")
    ap.add_argument("--port", type=int, default=8737)
    ap.add_argument("--no-window", action="store_true")
    args = ap.parse_args()
    from recorder import Recorder
    from watcher import Game, Watcher
    static = load_static()
    game = Game(static)
    watcher = Watcher(game, os.path.join(HERE, "debug"))
    try:                                         # replace a copy that is still running
        http_json(f"http://127.0.0.1:{args.port}/api/act", {"Content-Type": "application/json"},
                  timeout=3, data=b'{"do": "quit"}')
        time.sleep(1.5)
    except Exception:                            # nothing there, or not ours
        pass
    for _ in range(5):                           # copies too old to know "quit"
        try:
            http_json(f"http://127.0.0.1:{args.port}/api/state", timeout=2)
            args.port += 1
        except Exception:
            break
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(
        static, game, watcher, args.port))
    server.polled = server.opened = False
    watcher.recorder = Recorder(watcher, lambda: view(static, game, watcher),
                                (CACHE, os.path.join(HERE, "icons")), version=VERSION)
    mtft.start(static, HERE, {k: dict(zip(ROLES, v)) for k, (_, v, _t) in ITEMS.items()}, {meta.plain(v[0]): k for k, v in ITEMS.items()})
    watcher.learner = pros.Learner(static, HERE, set19.NUMBER)
    watcher.learner.start()
    watcher.start()
    if sys.platform == "win32":
        watcher.recorder.start()
    threading.Thread(target=stop_when_closed, args=(server,), daemon=True).start()
    url = f"http://127.0.0.1:{args.port}/"
    print(f"TFT Item Helper version {VERSION}. {static['setName']}: {len(static['champions'])} champions, "
          f"{len(static['items'])} items. Running, keep this open. Ctrl+C stops it.")
    if not args.no_window:
        open_window(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    watcher.recorder.on = False                  # no new pictures, then save the match
    watcher.recorder.finish()


if __name__ == "__main__":
    main()
