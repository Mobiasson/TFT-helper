"""Item tips: early, for the end-game carry, on one holder, and never without a reason."""
import sys;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/home/claude")
import tft_helper as T,watcher as W
T.CACHE="/tmp/none_plan.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static()
def fresh():
    g=W.Game(st);g.locked="Heartsteel Aphelios";return g,W.Watcher(g,"/tmp/x/d")
def say(at,U,comps,hp=60,gw=None):
    g,w=gw or fresh()
    with g.lock:g.units.clear();g.build_since={};g.build_shown=None
    g.level,g.stage,g.xp,g.gold,g.health=max(3,len(U)),at,(0,60),20,hp
    for k,n,i in U:g.add_unit(k,True);g.units[k].update(count=n,items=list(i),manual=False)
    g.team={u[0] for u in U};g.components=dict(comps);T.view(st,g,w);v=T.view(st,g,w)
    return v,{s["do"]:s["why"] for s in v["play"]["steps"] if s["do"].startswith(("Build","Keep the","Move"))}
S=("Sett",3,[]);gw=fresh()
# the carry isn't here: his item is built at once, on Viego, and Viego stays the holder when Kayn gets more stars
v,t=say((2,2),[("Viego",3,[]),S],{"B":1,"L":1},gw=gw);assert "end-game carry" in t["Build Infinity Edge on Viego"],t
v,t=say((2,5),[("Viego",3,["BL"]),S,("Kayn",6,[]),("Ezreal",3,[])],{"R":1,"W":1},gw=gw);assert "Build Guinsoo's Rageblade on Viego" in t,t
# halves of his item wait for the other half, and the window says for what
v,t=say((3,5),[("Viego",3,["WR","BL"]),("K'Sante",2,["VN","TG","TV"]),S,("Kayn",2,[])],{"B":1,"N":1,"R":2});assert t=={"Keep the Negatron Cloak":"Take Recurve Bow next: that makes Kraken's Fury for Aphelios"},t
# he has come: the items go over, unless who wears them fights far better
v,t=say((3,5),[("Viego",3,["WR","BL"]),("K'Sante",2,["VN","TG","TV"]),S,("Aphelios",1,[])],{"N":1});assert "Move Guinsoo's Rageblade and Infinity Edge from Viego to Aphelios" in t,t
v,t=say((3,5),[("Viego",9,["WR","BL"]),("K'Sante",2,["VN","TG","TV"]),S,("Aphelios",1,[])],{"N":1});assert not any(k.startswith("Move") for k in t),t
# 5-5 with 5 health: who fights now comes first, K'Sante is there, nobody plans for Aphelios, and loose parts are used
U=[("Yone",3,["WL","BL","WR"]),("K'Sante",3,["VN","TG","TV"]),("Kayn",3,[]),("Viego",3,[]),("Alune",3,[]),("Leona",3,[]),("Dr. Mundo",1,[])]
v,t=say((5,5),U,{"B":1,"N":1},5);r=v["rows"];assert r["carry"][0]["id"]=="Yone" and r["tank"][0]["id"]=="K'Sante" and not any(x["later"] for q in r.values() for x in q) and "5 health" in next(iter(t.values())),(r,t)
v,t=say((4,2),U,{},60);r=v["rows"];assert r["carry"][0]["id"]=="Yone" and r["carry"][-1]=={"id":"Aphelios","later":True,"for":None},r
# tanks: what pros put on that tank. Sett gets no damage items
assert not {"BL","TL","BB","BG"}&{k for k,x in T.likes(st,"Sett").items() if x>=T.OFTEN} and "BG" in T.likes(st,"Garen") and max(T.likes(st,"Alistar"),key=T.likes(st,"Alistar").get)=="TV"
# what lies on the bench and is no item: the Reforger for a part nobody needs, a duplicator for the copy that makes a star
g,w=fresh();g.locked="Hyperpop Reroll";g.bench_try=["cR","cN","cN","xReforger","xLesser Champion Duplicator"]
v,t=say((3,5),[("Ziggs",8,[]),("Kobuko",3,[]),("Sett",3,["TV","VN"])],{"N":2,"R":1},gw=(g,w));do={s["do"]:s["why"] for s in v["play"]["steps"]}
assert "Use the Reforger on one Negatron Cloak" in do and do["Use the Lesser Champion Duplicator on Ziggs"]=="That makes a 3-star Ziggs" and not any("Dragon" in d for d in do),do
g,w=fresh();g.locked="Hyperpop Reroll";v,t=say((3,3),[("Ziggs",7,[]),("Kobuko",3,["VN"]),("Sett",3,["TV","VN"])],{"N":1},gw=(g,w));assert v["wants"][0]["unit"]=="Ziggs",v["wants"]
c=[s for s in v["play"]["steps"] if "arousel" in s["do"]];assert c and "Ziggs" in c[0]["why"],v["play"]["steps"]
import numpy as np,cv2,icons as I
r=np.random.RandomState(1);art={k:cv2.resize(r.randint(0,255,(8,8,3),np.uint8),(64,64)) for k in["cN","cR","cB","cW","cT","cG","VN","xReforger"]};ic=I.Icons(art)
assert "xReforger" in ic.lying and "xReforger" not in ic.keys and I.components(["cN","xReforger",None,"?"])=={"N":1}
# not in the comp and carries now: only what the later carry can take over
g,w=fresh();v,t=say((2,1),[("Neeko",3,[]),("Sett",3,[])],{"L":1,"R":1,"V":1},gw=(g,w))
for p in v["plan"]:
    if p["unit"]=="Neeko":assert p.get("heir") and T.likes(st,p["heir"]).get(p["item"],0)>=T.OFTEN,p
# an item moved from one champion to another isn't on both, a built one is
def moved(built):
    g,w=fresh();g.locked="Hyperpop Reroll"
    for u in("Sett","Kobuko"):
        for _ in range(3):g.add_unit(u)
    g.team={"Sett","Kobuko"};see=lambda gr,who:g.see_equipped(gr,st["itemValues"],st["best"],0,[2]*len(gr),[(.3*i,.3) for i in range(len(gr))],who)
    see([["TV","VN","VN"]],["Sett"]);g.just_built({"T":1,"V":1} if built else {},0);g.just_built({},1)
    see([["TV","TG"],["VN"]],["Kobuko",None]);see([["TV","TG"],["VN"]],["Kobuko","Sett"]);return g.units
u=moved(False);assert u["Sett"]["items"]==["VN"] or "TV" not in u["Sett"]["items"],u
u=moved(True);assert "TV" in u["Sett"]["items"] and "TV" in u["Kobuko"]["items"],u
print("ITEM PLAN OK")
