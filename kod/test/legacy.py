import sys,re
sys.path.insert(0,"/home/claude")
from tft_helper import *
ASSET_URL="x/"
def icon_url(path):
    if not path:
        return ""
    return ASSET_URL + re.sub(r"\.(tex|dds)$", ".png", path.lower())


def guess_role(ch):
    """Use the game's own role tag if present, otherwise infer from stats."""
    role = str(ch.get("role") or "").lower()
    st = ch.get("stats") or {}
    desc = str((ch.get("ability") or {}).get("desc") or "").lower()
    rng = st.get("range") or 1
    armor = st.get("armor") or 0
    mana = st.get("mana") or 0
    if role.startswith("ap"):
        ap = True
    elif role.startswith("ad"):
        ap = False
    else:
        ap = "magicdamage" in desc or "magic damage" in desc
    if "tank" in role:
        return "tank"
    if any(w in role for w in ("fighter", "reaper", "assassin")):
        return "apfighter" if ap else "adfighter"
    if "caster" in role:
        return "apcaster" if ap else "adcaster"
    if any(w in role for w in ("carry", "marksman", "specialist")):
        return "apcaster" if ap else "adc"
    if rng >= 3:
        if ap:
            return "apcaster"
        return "adcaster" if 0 < mana <= 60 else "adc"
    if armor >= 45 or (armor >= 40 and (st.get("damage") or 50) <= 55):
        return "tank"
    return "apfighter" if ap else "adfighter"


def build_static(raw, forced_set=None):
    sets = []
    for s in raw.get("setData") or []:
        champs = [c for c in s.get("champions") or []
                  if c.get("traits") and c.get("name")
                  and 1 <= (c.get("cost") or 0) <= 7]
        if len(champs) >= 20:
            sets.append((s.get("number") or 0, s, champs))
    if not sets:
        raise RuntimeError("No playable set found in the downloaded game data")
    number = forced_set or max(n for n, _, _ in sets)
    options = [x for x in sets if x[0] == number]
    if not options:
        raise RuntimeError(f"Set {number} is not in the game data. Available: "
                           + ", ".join(str(n) for n in sorted({x[0] for x in sets})))
    # Several variants share a number (PvE, Double Up...); the base one has
    # the shortest mutator name.
    _, chosen, champs = min(options, key=lambda x: len(str(x[1].get("mutator") or "")))

    champions = {}
    for c in champs:
        champions[c["apiName"]] = {
            "id": c["apiName"], "name": c["name"], "cost": c["cost"],
            "traits": c["traits"], "role": guess_role(c),
            "heal": "heal" in str((c.get("ability") or {}).get("desc") or "").lower(),
            "icon": icon_url(c.get("tileIcon") or c.get("squareIcon") or c.get("icon")),
        }

    traits = {}
    for t in chosen.get("traits") or []:
        steps = sorted({e.get("minUnits") or 0 for e in t.get("effects") or []})
        traits[t["name"]] = [x for x in steps if x > 0]

    all_items = {i.get("apiName"): i for i in raw.get("items") or [] if i.get("apiName")}
    listed = chosen.get("items") or []
    current = {i if isinstance(i, str) else i.get("apiName") for i in listed}
    letter = {v[0]: k for k, v in COMPONENTS.items()}
    components = {k: {"id": k, "name": (all_items.get(api) or {}).get("name") or name,
                      "icon": icon_url((all_items.get(api) or {}).get("icon"))}
                  for k, (api, name) in COMPONENTS.items()}
    found = {}
    for api, it in all_items.items():
        comp = it.get("composition") or []
        if (len(comp) == 2 and all(c in letter for c in comp)
                and api.startswith("TFT_Item_") and it.get("name")):
            key = pair_key(letter[comp[0]], letter[comp[1]])
            if key not in found or (api in current and found[key]["apiName"] not in current):
                found[key] = it
    # Only trust the set's own item list if it actually covers the core items
    use_current = sum(1 for i in found.values() if i["apiName"] in current) >= 25
    items = {}
    for key, (name, _, tags) in ITEMS.items():
        it = found.get(key)
        if use_current and (not it or it["apiName"] not in current):
            continue
        items[key] = {"id": key, "name": (it or {}).get("name") or name,
                      "icon": icon_url((it or {}).get("icon")), "tags": tags.split()}
    # Augments offered in this set
    api_trait = {t.get("apiName"): t["name"] for t in chosen.get("traits") or []}
    listed = {a if isinstance(a, str) else a.get("apiName") for a in chosen.get("augments") or []}
    pool = [i for a, i in all_items.items() if "augment" in a.lower() and i.get("name")]
    if sum(i["apiName"] in listed for i in pool) >= 20:
        pool = [i for i in pool if i["apiName"] in listed]
    else:                                        # no usable list: this set + shared ones
        pool = [i for i in pool if re.match(rf"TFT({number})?_", i["apiName"])]
    augments = {}
    for i in pool:
        desc = re.sub(r"<[^>]+>|@[^@]*@|%i:\w+%|&nbsp;", " ", str(i.get("desc") or ""))
        text = f"{i['name']} {desc}".lower()
        linked = {api_trait[t] for t in i.get("associatedTraits") or [] if t in api_trait}
        linked |= {t for t in traits if re.search(rf"\b{re.escape(t.lower())}\b", text)}
        augments[i["name"]] = {"traits": sorted(linked), "desc": re.sub(r"\s+", " ", desc).strip()}
    return {"augments": augments, "set": number, "setName": chosen.get("name") or f"Set {number}",
            "champions": champions, "traits": traits,
            "items": items, "components": components}



import tft_helper as T
T.build_static=build_static
