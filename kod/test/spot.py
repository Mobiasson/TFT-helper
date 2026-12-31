"""Free spots, leveling and choices between items."""
import sys;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W,time,random
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];w=W.Watcher(W.Game(st),"/tmp/x/d")
def pan(team):return dict(Counter(t for u in team for t in ch[u]["traits"]))
def game(team,level,stage,gold,lock,hp=80,bench=(),shop=(None,)*5,xp=None):
    g=W.Game(st);g.level,g.stage,g.gold,g.locked,g.health,g.xp=level,stage,gold,lock,hp,xp;g.shop=list(shop)
    for u in [*team,*bench]:g.add_unit(u)
    g.owner="me";g._store(pan(team),1);g.free_at=time.time()-5;v=T.view(st,g,w);s=[(x["do"],x["why"]) for x in v["play"]["steps"]]
    print(lock,"L",level,stage,gold,"g team",sorted(g.team or []),"bench",bench,"\n   ",s);return s,v
s,_=game(["Jax","Nasus","Kennen","Lillia","K'Sante"],6,(3,3),40,"Jax Reroll",shop=["Seraphine","Olaf",None,None,None]);assert "Seraphine" in s[0][0] and "free spot" in s[0][1]
s,_=game(["Jax","Nasus","Kennen","Lillia"],5,(2,5),20,"Jax Reroll",bench=["K'Sante"]);assert s[0][0]=="Put K'Sante on the board"
s,_=game(["Olaf","Gnar","Taric"],4,(2,2),10,"Swiftstriker Kayle");assert "spot" in s[0][0]+s[0][1]
s,_=game(["Jax","Nasus","Kennen","Lillia","K'Sante"],5,(3,2),50,"Jax Reroll",xp=(4,20));assert any(a.startswith("Level to 6") for a,b in s) and not any("Then play" in a+b for a,b in s)   # he owns nobody for the spot
s,_=game(["Ahri","Leona","Galio","Garen","Lucian","K'Sante","Illaoi"],7,(4,2),62,"Jazz Ahri",xp=(48,60));assert any(a=="Level to 8" for a,b in s) and not any("Then play" in a+b for a,b in s)
s,_=game(["Jax","Nasus","Kennen","Lillia","K'Sante","Seraphine"],6,(3,5),44,"Jax Reroll");assert not any("spot" in a+b for a,b in s)
# choices
def pick(names,lock,team):
    g=W.Game(st);g.level,g.stage,g.gold,g.locked,g.health=7,(4,2),30,lock,70
    for u in team:g.add_unit(u)
    g._store(pan(team),1);g.see_augments(names);v=T.view(st,g,w);assert len(v["play"]["steps"])==1;print(names,"->",v["play"]["steps"][0]);return v["play"]["steps"][0]["do"]
A=["Ahri","Leona","Galio","Garen","Lucian"]
assert pick(["Titanic Hydra","Dawncore","Mittens"],"Jazz Ahri",A)=="Pick Dawncore"
assert pick(["Slayer Emblem","Heartsteel Emblem","Pentakill Emblem"],"Viego Slayer Reroll",["Viego","Briar","Kayn"])=="Pick Slayer Emblem"
assert pick(["Radiant Dragon's Claw","Radiant Jeweled Gauntlet","Radiant Edge of Night"],"Jazz Ahri",A)=="Pick Radiant Jeweled Gauntlet"
assert pick(["Chain Vest","Sparring Gloves","Recurve Bow","Giant's Belt"],"Malzahar Reroll",["Malzahar","Neeko"]) in("Pick Sparring Gloves",)
# every comp, every level: never a contradiction, and always a name for the new spot
random.seed(2)
for m in st["meta"]:
    for lv in range(4,10):
        for _ in range(6):
            team=random.sample(m["units"],min(len(m["units"]),lv-1));g=W.Game(st);g.level,g.stage,g.gold,g.health,g.locked=lv,(random.randint(2,5),random.randint(1,7)),random.randint(0,60),random.randint(10,100),m["name"]
            for u in team:g.add_unit(u)
            g._store(pan(team),1);g.free_at=time.time()-5;v=T.view(st,g,w);d=[x["do"] for x in v["play"]["steps"]]
            assert v["play"]["steps"],m["name"]
            assert not(any(x.startswith("Level to") for x in d) and any(x.startswith(("Save","Stay","Don't")) for x in d)),d
            if g.team and len(g.team)<lv:assert any("spot" in x["do"]+x["why"] for x in v["play"]["steps"]),(m["name"],lv,d,g.team,team,g.stage,g.health,v["comps"][0]["name"]);assert not("Fill your free spot" in d and lv<7 and any(x.startswith("Level to") for x in d)),d
            for x in v["play"]["steps"]:
                if "Then play" in x["why"]:assert x["why"].split("Then play ")[1].replace(" from your shop","") not in (g.team or ()),x
print("SPOT OK")
