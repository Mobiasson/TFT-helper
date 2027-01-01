"""The rules that make a tip safe to follow."""
import json,os,sys,time
sys.path.insert(0,"/home/claude")
import numpy as np
import tft_helper as T,watcher as W,lineup as L,faces as F
T.CACHE="/tmp/trust.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();ch=st["champions"]
clk=[1000.0];W.time.time=lambda:clk[0]
# A swap never ends a trait of the comp I locked in
c=dict(units="Graves,Zac,Taric,Braum,Evelynn,Aurora,Yorick,Pyke".split(","));on=dict(Taric=3,Ashe=3,Zoe=3,Graves=3,Annie=1,Qiyana=1,Zac=2)
core=T.core_traits(st,on,{"units":[{"id":u} for u in c["units"]]});assert ("Renegade",2) in core,core
r=L.advise(st,on,{"Syndra":3},[],7,20,{},c["units"],[],4,True,True,core);assert "Qiyana" not in r["out"] and "Graves" not in r["out"],r
# Never opposite tips, whatever I hold
import random
rnd=random.Random(3);ids=sorted(ch)
for _ in range(150):
    u=rnd.sample(ids,12);lv=rnd.randint(4,8);f={k:rnd.choice((1,1,2,3)) for k in u[:lv]};b={k:rnd.choice((1,2,3)) for k in u[lv:]}
    r=L.advise(st,f,b,[rnd.choice(u+ids[:20]) for _ in range(5)],lv,rnd.randint(5,60),{},rnd.sample(ids,8),rnd.sample(u,2),rnd.randint(2,5),False,True)
    buy={x["id"] for x in r["buy"]};sell={x["id"] for x in r["sell"] if x["all"]}
    assert not buy&set(r["out"]) and not buy&sell and not set(r["put"])&sell and not set(r["next"])&(set(r["out"])|set(f)),r
# Names from the pictures
def game():
    g=W.Game(st);g.level=4;g.stage=(2,3);g.owner="me";return g
def bar(k,seat=None,s=1,isnt=()):return {"name":k,"x":0.1*(seat or 0),"y":.7 if seat is not None else .4,"stars":s,"seat":seat,"isnt":set(isnt)}
def look(g,bars,sec):
    g.seats={b["seat"]:1.0 for b in bars if b["seat"] is not None}
    for _ in range(int(sec)):clk[0]+=1;g.see_faces(bars,clk[0])
g=game()
for k in ("Ashe","Zoe","Taric","Annie"):g.units[k]={"count":1,"items":[],"carry":None,"role":None,"manual":False};g.misses[k]=0
full=[bar("Ashe"),bar("Zoe"),bar("Taric"),bar("Annie",0)]
look(g,full,4);assert set(g.units)=={"Ashe","Zoe","Taric","Annie"} and g.team=={"Ashe","Zoe","Taric"},(g.units,g.team)
look(g,full[:3]+[bar("Garen",0)],6);assert "Garen" not in g.units and "Annie" in g.units          # misread for a moment
look(g,full[:3]+[bar("Garen",0)],14);assert "Garen" in g.units and "Annie" not in g.units          # it stays: that is him
look(g,full[:3]+[bar(None,0,isnt=set(ch)-{"Garen"})],8);assert "Garen" in g.units and "Garen" in g.shaky()   # not sure: no tip
look(g,full[:2]+[bar("Taric",s=2),bar("Garen",0)],4);assert g.units["Taric"]["count"]==3,g.units["Taric"]
clk[0]+=20;assert g.stale(clk[0])                                                                     # a fight: nothing about moving
# Behind a name plate: my traits tell that somebody stands there
g=game();
for k in ("Ashe","Zoe","Graves"):g.units[k]={"count":1,"items":[],"carry":None,"role":None,"manual":False};g.misses[k]=0
shared=st.get("sharedTraits",())
from collections import Counter
g.my_traits=dict(Counter(t for k in ("Ashe","Zoe","Graves") for t in ch[k]["traits"] if t not in shared))
look(g,[bar("Ashe"),bar("Zoe"),bar("Taric",0)],16);assert g.team=={"Ashe","Zoe","Graves"} and g.counted()==3,(g.team,g.counted())
# A new level with an empty bench: the free spot is seen when everybody I own stands there, not when somebody fell
g=game();g.level=3
for k in ("Ashe","Zoe","Graves"):g.units[k]={"count":1,"items":[],"carry":None,"role":None,"manual":False};g.misses[k]=0
three=[bar("Ashe"),bar("Zoe"),bar("Graves")]
look(g,three,4);assert g.full and g.counted()==3
g.level=4;assert not g.full;look(g,three,4);assert g.counted()==3 and g.looked==clk[0],(g.counted(),g.looked,clk[0])
at=g.looked;look(g,three[:2],4);assert g.looked==at
# A swap he leaves alone for two rounds isn't offered again
g.pass_by({"Taric":1},20);g.pass_by({"Taric":1},21);assert not g.passed;g.pass_by({"Taric":1},22);assert g.passed=={"Taric":1}
# What fits better: its carry or half of it, far ahead, for a while, and not where I came from
g=game();comps=[{"name":"A","fit":20,"carry":"Ashe","core":["Ashe","Zoe","Taric","Annie"]},{"name":"B","fit":10,"carry":"Graves","core":["Graves"]}]
f=lambda own,rd=(3,2):T.fits_better(g,comps,"B",own,rd)
own={"Ashe":1,"Zoe":1,"Taric":1}
assert f(own) is None;clk[0]+=16;assert f(own)=="A";assert f({"Garen":1}) is None;clk[0]+=30;f(own);clk[0]+=16;assert f(own)=="A" and f(own,(5,1)) is None
# The faces that ship with the program
x=F.Faces();assert len(x.faces)>95 and len(F.unpack(F.pack(x.faces[:5])))==5
print("TRUST OK",flush=True);os._exit(0)
# Named by an unclear face long after the shop had him: counted, but no tip names him until the face is clear or he is bought
