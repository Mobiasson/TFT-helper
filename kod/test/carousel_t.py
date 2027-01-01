import sys,time;sys.path.insert(0,sys.path[0]+"/..")
import tft_helper as T,watcher as W
W.GRACE=0;T.CACHE="/tmp/none_car.json"
st=T.load_static();g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug")
g.level,g.stage,g.xp,g.gold,g.health=5,(3,4),(6,20),18,70
g.locked="Jax Reroll"
g.owner="me";g._store({"Juggernaut":2,"Frontman":1},time.time())
for u in g.units.values():u["auto"]=False
g.see_bench(["cB"]+[None]*9,{"B":1});g.see_bench(["cB"]+[None]*9,{"B":1})
tip=lambda:next((s for s in T.view(st,g,w)["play"]["steps"] if s["do"].startswith(("Take ","Next carousel"))),None)
name={k:c["name"] for k,c in st["components"].items()}
before=tip();print(before)
every={"c"+k for k in name}
def look(keys,n=2):
    for _ in range(n):g.see_carousel(list(keys),g.stage)
look(every);assert tip()["do"]==before["do"],tip()
first=next(k for k,n in name.items() if before["do"].startswith("Take "+n))
look(every-{"c"+first},1);assert tip()["do"]==before["do"],"one look isn't enough: "+tip()["do"]
look(every-{"c"+first},1);x=tip();print(x);assert not x["do"].startswith("Take "+name[first]) and x["why"].startswith(name[first]+" is taken"),x
look(every);assert tip()["do"]==before["do"],"seen again, so it is back: "+tip()["do"]
g.stage=(3,5);assert g.carousel() is None
print("CAROUSEL OK")
