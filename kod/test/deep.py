"""Thousands of random games through the whole program: no crash, no nonsense."""
import sys,random,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{"Cloning":"","Hedge Fund":"","Slayer Crown":"Gain a Slayer Emblem"}}
st=T.load_static();ch=st["champions"];w=W.Watcher(W.Game(st),"/tmp/x/d");random.seed(11);P=["A1","B2","C3","D4","E5","F6","G7"]
names=list(st["specials"])+[i["name"] for i in st["items"].values()]+[c["name"] for c in st["components"].values()];worst=0;n=Counter()
def pan(t):
    c=Counter(x for u in t for x in ch[u]["traits"]);return dict(sorted(c.items(),key=lambda x:-x[1])[:9])
for k in range(2500):
    g=W.Game(st);g.names=list(P);lv=random.randint(1,10);m=random.choice(st["meta"])
    g.level,g.stage,g.gold,g.health=random.choice([lv,lv,None]),random.choice([(random.randint(1,7),random.randint(1,7)),None]),random.choice([None,random.randint(0,150)]),random.choice([None,random.randint(1,100)])
    pool=m["units"] if random.random()<.5 else list(ch);team=random.sample(pool,min(len(pool),random.randint(0,lv)))
    for u in team:
        if random.random()<.6:
            for _ in range(random.randint(1,9)):g.add_unit(u)
    if team:g._store(pan(team),1)
    for p in random.sample(P,random.randint(0,7)):
        g.owner=p;g._store(pan(random.sample(list(ch),random.randint(1,8))),time.time())
    g.owner=random.choice(["me"]*4+P[:1]);g.shop=[random.choice([None,"?",*ch]) for _ in range(5)]
    g.components={c:random.choice([0,0,0,1,2]) for c in T.COMPONENTS};g.locked=random.choice([None,None,m["name"]]);g.free_at=random.choice([None,1])
    if random.random()<.2:g.see_augments(random.sample(names,random.randint(2,5)))
    if random.random()<.1:g.see_augments(["Cloning","Hedge Fund","Slayer Crown"])
    t=time.time();v=T.view(st,g,w);worst=max(worst,time.time()-t);s=v["play"]["steps"];d=[x["do"] for x in s]
    assert len(d)==len(set(d))<=4,d
    assert not(any(x.startswith("Level to") for x in d) and any(x.startswith(("Save","Stay","Don't")) for x in d)),d
    if g.augments:assert len(d)==1 and d[0].startswith("Pick"),d
    for x in s:
        assert "None" not in x["do"]+x["why"] and "  " not in x["why"],x
        if x["why"].startswith("A finished item for"):
            assert g.stage[0]>=5,x;whole={i["name"] for i in st["items"].values()};assert set(x["do"].split("take ")[-1].replace("Take ","").split(" or "))<=whole,x
        elif "Next round is carousel" in x["do"] or x["do"].startswith("Take "):
            c=x["do"].split("take ")[-1].replace("Take ","");names_=[q["name"] for q in st["components"].values()];assert c in names_ and x["why"] and all(e in names_ for e in x["why"].split("If it's gone: ")[-1].split(" or ") if "gone: " in x["why"]),x
    n[d[0].split(" ")[0] if d else "-"]+=1
print(dict(n),"slowest %.0f ms"%(worst*1000));print("DEEP OK")
