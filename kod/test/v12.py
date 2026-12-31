import sys,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];pan=lambda t:dict(Counter(x for k in t for x in ch[k]["traits"]));w=W.Watcher(W.Game(st),"/tmp/x/d")
def game(team,stage,lvl):
    g=W.Game(st);g.level=lvl;g.stage=(stage,3);g.gold=33;g.health=60;g.shop=["Olaf","Mel",None,"Jax","Lux"]
    for t in team:g.add_unit(t,True)
    g.owner="me";g._store(pan(team),1);return g,T.view(st,g,w)
# a board no meta comp covers: still a real comp, with my own champions standing in
g,v=game(["Kayn","Sett","K'Sante","Yone","Alune","Ezreal"],4,7);c=v["comps"][0];print(c["name"],[u["id"] for u in c["units"]],[(s["do"],s["why"]) for s in v["play"]["steps"]])
own={"Kayn","Sett","K'Sante","Yone","Alune","Ezreal"};assert not c["name"].startswith("Your") and len(own&{u["id"] for u in c["units"]})>=5 and v["play"]["steps"]
g,v=game(["Kayn","Sett","K'Sante","Yone"],2,5);assert v["comps"][0]["tier"]           # early: still a meta comp
g,v=game(["Jax","Nasus","Kennen","Leona","Lillia"],4,7);assert v["comps"][0]["name"]=="Jax Reroll"
g,v=game(["Lux","Karthus","Zoe","Renekton","Camille","Varus"],4,7);c=v["comps"][0];print(c["name"],[u["id"] for u in c["units"]],v["play"]["steps"]);assert not c["name"].startswith("Your") and v["ready"]["team"]   # nothing fits: a real comp all the same, and my board stays the tip
# random boards never crash, stay stable and never name a comp I have nothing of
random.seed(4);n=Counter()
for i in range(250):
    t=[random.choice(list(ch))]
    while len(t)<random.choice([4,5,7,8]):
        tr={x for k in t for x in ch[k]["traits"]};t.append(random.choice([k for k in ch if k not in t and tr&set(ch[k]["traits"])] or [k for k in ch if k not in t]))
    g,v=game(t,random.choice([3,4,5]),min(9,len(t)));a=v["comps"][0];b=T.view(st,g,w)["comps"][0]
    assert a["name"]==b["name"];n["own" if a["tier"] is None else "meta"]+=1
    real={c["name"]:c for c in st["meta"]}[a["name"]];near=max(len(set(c["units"])&set(t)) for c in st["meta"]);mine=len(set(real["units"])&set(t))
    n["gap",near-mine]+=1;assert a["tier"] is not None and (near-mine<=3 or a["carry"] in t),(t,a["name"],mine,near)
print(dict(n))
# items: more counts at once, a dip in a fight changes nothing
g,v=game(["Jax","Nasus","Kennen","Leona"],3,6);V=st["itemValues"];B=st["best"]
g.see_equipped([["BN"],["VN","TG"]],V,B);assert g.units["Jax"]["items"]==["BN"]
g.see_equipped([["BN"]],V,B,enemies=3);g.see_equipped([["BN"]],V,B,enemies=3);assert sum(len(u["items"]) for u in g.units.values())==3
r=W.time.time;now=r()
for s in range(0,28,2):
    W.time.time=lambda:now+s;g.see_equipped([["BN"]],V,B)
    if s==10:assert sum(len(u["items"]) for u in g.units.values())==3
assert sum(len(u["items"]) for u in g.units.values())==1
for s in range(28,100,3):
    W.time.time=lambda:now+s;g.see_equipped([],V,B);assert g.units["Jax"]["items"]==["BN"]
W.time.time=r
print("V12 OK")
