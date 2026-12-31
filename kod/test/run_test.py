import json, os, random, shutil, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
sys.path.insert(0, "/home/claude")
import tft_helper as T
random.seed(1)
roles = ["ADCarry", "APCaster", "APTank", "ADTank", "ADFighter", "APFighter"]
champs = [{"apiName": f"TFT99_C{i}", "name": f"Champ{i}", "cost": i % 5 + 1, "role": roles[i % 6],
           "traits": [f"Trait{i%8}", f"Class{i%6}"], "stats": {"range": 4, "armor": 30, "mana": 50},
           "ability": {"desc": "heal" if i % 7 == 0 else "x"}, "tileIcon": "ASSETS/X.tex"} for i in range(60)]
items = [{"apiName": a, "name": n, "composition": [], "icon": "ASSETS/I.tex"} for a, n in T.COMPONENTS.values()]
for k, v in T.ITEMS.items():
    items.append({"apiName": "TFT_Item_" + k, "name": v[0], "composition": [T.COMPONENTS[c][0] for c in k], "icon": None})
S = {"number": 99, "name": "Mock Set", "mutator": "TFTSet99", "champions": champs, "items": [i["apiName"] for i in items],
     "traits": [{"name": f"Trait{i}", "effects": [{"minUnits": 2}, {"minUnits": 4}]} for i in range(8)]}
raw = {"items": items, "setData": [S, {**S, "mutator": "TFTSet99_PAIRS", "name": "bad"}]}
st = T.build_static(raw)
assert st["setName"] == "Mock Set" and len(st["items"]) == 36, len(st["items"])
assert len(T.ITEMS) == 36
ids = {r: next(c for c in st["champions"].values() if c["role"] == r)["id"] for r in ("adc", "apcaster", "tank")}
board = [{"id": ids["adc"], "carry": True}, {"id": ids["tank"]}]
ap = [{"units": [c["id"] for c in st["champions"].values() if c["role"] == "apcaster"][:6], "source": "scouted"}]
ad = [{"units": [c["id"] for c in st["champions"].values() if c["role"] == "adc"][:6], "source": "scouted"}]
r = T.suggest(st, board, {"B": 1, "L": 1, "V": 1, "N": 1}, [])
print([(p["item"], p["unit"]) for p in r["plan"]])
assert {(p["item"], p["unit"]) for p in r["plan"]} == {("BL", ids["adc"]), ("VN", ids["tank"])}
one = [{"id": ids["tank"]}]
pick = lambda o: T.suggest(st, one, {"V": 2, "N": 2}, o)["alternatives"]
sc = lambda o: {p["item"]: p["score"] for p in pick(o)}
assert sc(ap)["NN"] > sc(ap)["VV"] and sc(ad)["VV"] > sc(ad)["NN"]
big = [{"id": c} for c in list(st["champions"])[:10]]
t = time.time(); r = T.suggest(st, big, {k: 2 for k in "BWRTVN"}, ap); print("12 components, 10 units: %.2fs" % (time.time() - t), len(r["plan"]))
used = "".join(p["item"] for p in r["plan"]); assert all(used.count(c) <= 2 for c in "BWRTVN")
assert T.suggest(st, [], {"B": 2}, [])["plan"] == []

d = "/home/claude/test/app"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
for f in ("tft_helper.py", "ui.html"): shutil.copy("/home/claude/" + f, d)
json.dump(raw, open(d + "/tft_data_cache.json", "w"))
# fake game + fake Riot API answers injected into a wrapper
open(d + "/wrap.py", "w").write('''
import tft_helper as T
N=[f"P{i}#EUW" for i in range(8)]
T.read_live=lambda:{"connected":True,"mode":"TFT","time":125.5,"level":4,"me":N[0],"players":N}
T.History.key=staticmethod(lambda:"x")
def get(self,p):
    if "by-riot-id" in p: return {"puuid":"u"+p[-9:]}
    if "/ids" in p: return ["M1"]
    return {"info":{"tft_set_number":99,"participants":[{"puuid":"u/P%d%%23EUW"%i,"placement":1,"units":[]} for i in range(1)]+[{"puuid":q,"placement":2,"units":[{"character_id":"tft99_c%d"%i} for i in range(6)]} for q in PU]}}
PU=[]
def acc(self,p):
    r=get(self,p)
    if "puuid" in r: PU.append(r["puuid"])
    return r
T.History._get=acc
T.main()
''')
p = subprocess.Popen([sys.executable, "wrap.py", "--no-browser", "--port", "8799"], cwd=d)
try:
    time.sleep(2)
    try:
        urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8799/api/static", headers={"Host": "evil.com"})); assert 0
    except urllib.error.HTTPError as e: assert e.code == 403
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 1400, "height": 1000})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("https://raw.communitydragon.org/**", lambda r: r.abort())
        pg.goto("http://127.0.0.1:8799/"); pg.wait_for_selector("text=Live game")
        pg.wait_for_selector("text=Recent game", timeout=15000)
        for n in ("Champ0", "Champ3", "Champ1"):
            pg.fill("#search", n); pg.press("#search", "Enter")
        pg.locator(".carry").first.click()
        for c in ("B.F. Sword", "Sparring Gloves", "Chain Vest", "Negatron Cloak", "Recurve Bow"):
            pg.locator(".comp", has_text=c).click()
        pg.locator("#opps button:text('Scout')").first.click()
        for n in ("Champ13", "Champ19"):
            pg.fill("#search", n); pg.press("#search", "Enter")
        pg.wait_for_selector("text=Scouted this game"); pg.wait_for_selector(".plan")
        time.sleep(.5); pg.screenshot(path="/home/claude/test/a.png")
        before = pg.locator(".held img").count(); pg.locator(".plan button").first.click(); time.sleep(.5)
        assert pg.locator(".held img").count() == before + 1
        pg.reload(); time.sleep(1); assert pg.locator(".held img").count() == before + 1
        assert not errs, errs
        b.close()
    print("UI OK")
finally:
    p.terminate()
