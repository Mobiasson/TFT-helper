import sys;sys.path.insert(0,"/home/claude/test")
from icons_t import *
from icons import vector,inner
exec(open("/home/claude/test/scout_real.py").read().split("for n,i,want")[0])
import icons as I
H=win("0539627e-image.png",653,30,2573,1108)
print(H.size,H.width/H.height,"icons",ic.keys)

print({k:v[1] for k,v in T.COMPONENTS.items()});rd.icons=ic

import time
a=np.asarray(H)[:,:,::-1];t=time.time();b=ic.bench(a);t1=time.time();e=ic.equipped(a);print(b,"%.2fs"%(t1-t),e,"%.2fs"%(time.time()-t1))
assert b[1:6]==["cB","cT","cR","cG","cN"] and b[0]=="?"
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");g.locked="Malzahar Reroll"
for k in range(9):w.step(H,rd,k)
v=T.view(st,g,w);nm=lambda i:st["items"][i]["name"];s=[(x["do"],x["why"]) for x in v["play"]["steps"]]
print(g.components,{k:u["items"] for k,u in g.units.items()},v["holds"]);print(s)
for q in v["board"]:print("  ",q["id"],q["carry"],q["tank"],[nm(p["item"]) for p in v["units"].get(q["id"],[])])
assert not any(u["items"] for u in g.units.values()) and any("Sparring Gloves" in x[0] for x in s) and not any("Rod" in x[0] for x in s)
# Riot's own spelling must give every icon
R=["B.F. Sword","Chain Vest","Giant's Belt","Needlessly Large Rod","Negatron Cloak","Recurve Bow","Sparring Gloves","Tear Of The Goddess","Hand Of Justice"]+[n for n in (i["name"] for i in st["items"].values()) if n!="Hand of Justice"]
T.fetch_riot=lambda:{"img":{n:"u/"+n for n in R},"augments":{}};T.CACHE="/tmp/none_sp.json"
import os
os.path.exists(T.CACHE) and os.remove(T.CACHE)
z=T.load_static();os.remove(T.CACHE);miss=[c["name"] for c in [*z["components"].values(),*z["items"].values()] if not c["icon"]];print("without icon:",miss);assert not miss
print("BENCH REAL OK")
