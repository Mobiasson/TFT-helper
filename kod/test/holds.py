import sys;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];w=W.Watcher(W.Game(st),"/tmp/x/d");import random;random.seed(3);seen=spare=0
valid={i for i in st["items"]}
for _ in range(1500):
    g=W.Game(st);n=random.randint(1,8);g.level=max(3,n);g.stage=(random.randint(2,5),random.randint(1,7));g.gold=random.randint(0,60);g.health=random.randint(5,100)
    for k in random.sample(list(ch),n):g.add_unit(k,True)
    g.components={c:random.choice([0,0,1,2]) for c in T.COMPONENTS}
    v=T.view(st,g,w);B={**st["best"],**st["pros"]["builds"],**v["comps"][0]["builds"]};B={u:[*ks,*(k for k,_,_ in st["mtft"].get(u,{"items":[]})["items"])] for u,ks in B.items()}
    for u,p in v["units"].items():
        ok=[*B[v["holds"][u]],*st["best"].get(u,[]),*st["pros"]["builds"].get(u,[])] if u in v["holds"] else [*B.get(u,[]),*st["best"].get(u,[]),*st["pros"]["builds"].get(u,[])]
        ok+=[q["item"] for q in v["plan"] if q["unit"]==u]      # the tip and the row are one plan
        assert all(i["item"] in ok for i in p),(u,p,ok);assert len(p)+len(g.units[u]["items"])<=3
    for u,h in v["holds"].items():
        seen+=1;a,b=ch[u]["role"],ch[h]["role"];assert a[:2]==b[:2] and (a=="tank")==(b=="tank"),(u,h)
    # Every item tip has a reason: whom it is for, or the job he has. Nobody else gets one
    goal=v["comps"][0];mine={q["id"] for q in goal["units"]}
    for p in v["plan"]:
        u=p["unit"];b=next(b for b in v["board"] if b["id"]==u);for_=p.get("for");tank=lambda x:ch[x]["role"]=="tank"
        assert (for_ or p["job"]) and len(b["items"])<3 and p["item"] not in b["items"],p
        late=g.stage>=(4,1) and (g.health<=T.LAST or g.stage>=(5,5))
        if for_:
            spare+=u not in v["holds"];assert for_ not in g.units and for_ in goal["builds"] and tank(u)==tank(for_) and not late,p
            assert p["item"] in goal["builds"][for_] or T.likes(st,for_).get(p["item"],0)>=T.OFTEN,p
        else:
            assert late or b["carry"] or b["tank"] or u in mine or goal["have"]<3 and u in v["second"].values(),(u,p)
            who={u,v["holds"].get(u,u)};assert any(T.likes(st,x).get(p["item"],0)>=(T.OFTEN/3 if late or b["tank"] and g.stage>=(3,1) else T.OFTEN) or p["item"] in s.get(x,()) for x in who for s in(B,st["best"],st["pros"]["builds"])),(u,p)
    # who wears items is always in the rows, and who isn't here is marked
    for job,rows in v["rows"].items():
        for r in rows:assert r["later"]==(r["id"] not in g.units) and (job=="tank")==(ch[r["id"]]["role"]=="tank"),r
    assert {b["id"] for b in v["board"] if b["items"]}<={r["id"] for rows in v["rows"].values() for r in rows}
    assert v["play"]["steps"]
print("only items with a reason on 1500 random boards; held for someone else",seen,"times, spare parts used",spare,"times\nHOLDS OK")
