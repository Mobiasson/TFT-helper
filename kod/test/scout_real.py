"""The two real scouted boards, and boards of my own as the counter-check."""
import sys,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W,numpy as np
from PIL import Image
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();rd=W.Reader(st);U="/mnt/user-data/uploads/"
def win(p,*b):
    u=Image.open(U+p).convert("RGB");k=u.width/2576;return u.crop([int(v*k) for v in b])
A=win("679ee68b-image.png",919,31,2570,901);B=win("0c340c94-image.png",918,27,2570,899)
F=win("5ae2f8e7-image.png",466,38,2569,1221);M=win("229e971f-image.png",775,24,2569,1032);C=win("f740f3ed-image.png",706,0,2562,1044)
for n,i,want in(("Grifty",A,True),("Blackstar",B,True),("fight",F,False),("mine",M,False),("carousel",C,False)):
    for s in(1,.7,.5):
        j=i.resize((int(i.width*s),int(i.height*s)),Image.LANCZOS);v=W.viewing(np.asarray(j));print(n,j.size,v);assert v[0]==want and (v[1] is not None)==want
print("stages",[rd.read_stage(i)[0] for i in(A,B,F,M,C)])
assert [rd.read_stage(i)[0] for i in(A,B,M,C)]==[(1,3),(2,7),(3,3),(1,1)]
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug")
g.names=["Old One","Old Two","Old Three","Old Four","Old Five","Old Six","Old Seven"]
for n in g.names:g.opponent(n)["traits"]={"Rock":2}
g.stage=(6,2)
t=time.time();k=0
while w.board(A,rd):pass
print("Grifty in %.2fs"%(time.time()-t),g.owner)
for k in range(6):w.step(A,rd,k)
print(g.names,list(g.opponents),g.stage);assert not any("Old" in n for n in list(g.opponents)+g.names) and len(g.names)==7
assert g.owner=="Grifty" and g.opponents["Grifty"]["traits"]=={'Bodyguard':1,'Encore':1,'Rock':1,'True Damage':1} and not g.my_traits
for _ in range(9):
    t=time.time();n=0
    while w.board(B,rd):n+=1
    if _==0:print("next player in %.2fs"%(time.time()-t),g.owner,g.opponents[g.owner]["traits"],g.opponents[g.owner]["units"])
assert g.owner=="Blackstar950707" and g.opponents[g.owner]["traits"]["Ionic Spark"]==5 and len(g.opponents)<=7
t=time.time();w.board(B,rd);print("unchanged picture %.3fs"%(time.time()-t))
assert not g.my_traits and not g.units and not g.components
w.board(M,rd);w.board(M,rd);print("home:",g.owner,g.my_traits,sorted(g.units));assert g.owner=="me" and "Jax" in g.units
D=win("4f0462ab-image.png",671,38,2568,1105)
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug")
for x in("Lulu","Tristana"):g.add_unit(x);g.misses[x]=9
for k in range(8):w.step(D,rd,k)
v=T.view(st,g,w);print("own 3-3:",sorted(g.units),v["comps"][0]["name"],[s["do"] for s in v["play"]["steps"]],g.gold,g.level,g.health,g.stage)
assert v["comps"][0]["name"]=="Senna Reroll" and {"Senna","Ekko","Kennen","Gragas","Briar","Viego"}<=set(g.units) and (g.gold,g.level,g.health,g.stage)==(63,6,84,(3,3))
for n,i in(("A",A),("B",B),("M",M),("F",F),("D",D)):
    q=rd.quick_traits(i);assert q==rd.read_traits(i),(n,q)
print("SCOUT REAL OK")
