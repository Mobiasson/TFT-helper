import sys,time,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
W.GRACE=0
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];pan=lambda t:dict(Counter(x for k in t for x in ch[k]["traits"]))
me=["Kennen","Lillia","Nasus","Jax","Samira"];xaf=["Yasuo","Yone","Kayn","Camille","Qiyana","Ekko"]
ids=lambda g:{b["id"] for b in g.board()}
def new():
    g=W.Game(st);g.level=5;g.names=["XAF","Aldin","shzle","Rykubo"];see(g,pan(me),0);return g
def see(g,p,t,vis=None):
    a=g.see_traits(p,t,t,vis);return g.see_traits(p,t+.1,t+.1,vis) if a else a
g=new();assert ids(g)==set(me)
# emblem / misread keep the board
p=pan(me);p["Slayer"]=1;see(g,p,5);assert ids(g)==set(me),ids(g)
p=pan(me);p["Bodyguard"]=3;p["Classical"]=6;see(g,p,9);assert len(ids(g))>=4,ids(g)
# emblem accuracy
random.seed(5);bad=hit=tot=0;slow=0
for _ in range(150):
    team=[random.choice(list(ch))]
    while len(team)<7:
        tr={t for k in team for t in ch[k]["traits"]};team.append(random.choice([k for k in ch if k not in team and tr&set(ch[k]["traits"])] or [k for k in ch if k not in team]))
    p=pan(team);t=random.choice([t for t in T.set19.BREAKPOINTS if t!="K/DA"]);p[t]=p.get(t,0)+1
    s=time.time();sure,_m=W.solve_any(st,p);slow=max(slow,time.time()-s)
    tot+=7;hit+=len((sure or set())&set(team));bad+=len((sure or set())-set(team))
print("with an emblem: found %d%%, wrong %d%%, slowest %.2fs"%(100*hit/tot,100*bad/tot,slow))
for n in(6,9,12):
    s=time.time();W.solve_any(st,{t:min(n,8) for t in T.set19.BREAKPOINTS});print("worst-case panel %.2fs"%(time.time()-s))
g=new()
# click: not yet loaded -> my board isn't filed under them
g=new();g.click("XAF",10);assert g.see_traits(pan(me),10.3,10.4) and g.see_traits(pan(me),11,11.1);assert not g.opponents,g.opponents
see(g,pan(xaf),11.6);assert g.owner=="XAF" and set(g.opponents["XAF"]["units"])<=set(xaf);assert ids(g)==set(me)
g.click("me",20);see(g,pan(me),21);assert g.owner=="me"
# click that never loads
g.click("Aldin",30);see(g,pan(me),33,lambda:{"me"});assert g.owner=="me" and "Aldin" not in g.opponents
# a click on the wrong row loses against the name above the board
g.click("Aldin",35);see(g,pan(xaf),36,lambda:{"Rykubo"});assert g.owner=="Rykubo" and "Aldin" not in g.opponents
# a similar board of someone else is not filed under the last player
sim=dict(pan(xaf));sim["Slayer"]=3;see(g,sim,37,lambda:{"shzle"});assert g.opponents["shzle"]["traits"]==sim and g.opponents["Rykubo"]["traits"]==pan(xaf)
# no evidence: nothing is saved
n=len(g.opponents);jhin=["Jhin","Thresh","Vladimir","Mel","Galio"];before={k:dict(o["traits"]) for k,o in g.opponents.items()}
see(g,pan(jhin),38,lambda:set());assert g.unsure and len(g.opponents)==n and before=={k:o["traits"] for k,o in g.opponents.items()}
# a fight shows two names: only a click settles it
see(g,pan(jhin),38.5,lambda:{"XAF","Aldin"});assert g.unsure
g.click("Aldin",39);see(g,pan(jhin),40,lambda:{"XAF","Aldin"});assert g.opponents["Aldin"]["traits"]==pan(jhin) and not g.unsure
see(g,pan(me),39.5,lambda:{"me"});assert g.owner=="me" and ids(g)==set(me)
# without a click, by the name on the board
see(g,pan(xaf),40,lambda:{"shzle"});assert g.owner=="shzle"
# UI not blocked while names are read
import threading;g=new();done=[]
def slowvis():time.sleep(1);return {"XAF"}
th=threading.Thread(target=lambda:see(g,pan(xaf),50,slowvis));th.start();time.sleep(.3);s=time.time();T.view(st,g,W.Watcher(g,"/tmp/x/d"));print("view while reading names %.2fs"%(time.time()-s));th.join()
# stage: single misread ignored, real new game resets
g=new();g.see_stage((4,2),7);g.see_stage((4,2),7);g.see_stage((1,1),1);g.see_stage((4,3),7);assert g.units and g.level==7
g.see_stage((1,1),1);g.see_stage((1,1),1);assert not g.units and not g.names
# names completed later, new lobby noticed
g=W.Game(st);A=["aaaa1","bbbbb","ccccc","ddddd"];[g.see_names(A) for _ in "ab"];[g.see_names(A+["eeeee","fffff","ggggg"]) for _ in "ab"];assert len(g.names)==7
g.units={};B=["hhhhh","iiiii","jjjjj","kkkkk","lllll","mmmmm","nnnnn"];[g.see_names(B) for _ in "abc"];assert set(g.names)==set(B),g.names
# main tank differs from other tanks
v=T.view(st,new(),W.Watcher(g,"/tmp/x/d"));print({k:[st["items"][i["item"]]["name"] for i in x] for k,x in v["units"].items()})
# the program stops after the window closes
class S:polled=False;opened=True;n=0
s=S();s.shutdown=lambda:setattr(s,"n",1);T.time=type("t",(),{"sleep":staticmethod(lambda x:None),"time":time.time});T.stop_when_closed(s);assert s.n
T.time=time
def top(g):
    r=T.view(st,g,W.Watcher(g,"/tmp/x/d"));return [(c["name"],c["clash"]) for c in r["comps"]],r
c,r=top(new());print(c[:4]);assert c[0][0]=="Jax Reroll"
assert next(b for b in r["board"] if b["carry"])["id"]=="Jax" and next(b for b in r["board"] if b["tank"])["id"]=="Nasus"
assert sorted(st["items"][p["item"]]["name"] for p in r["units"]["Jax"])==["Bloodthirster","Spear of Shojin","Titan's Resolve"]
g=new()
for n in("XAF","Aldin"):g.owner=n;g._store(pan(["Jax","Nasus","Vi","Leona","K'Sante","Kennen"]),1)
g.owner="me";c,r=top(g);print(c[:4],r["opponents"][0]["like"],r["crowded"]);assert dict(c)["Jax Reroll"]==["XAF","Aldin"] and not (c[0][1] and c[1][1]) and r["opponents"][0]["like"]=="Jax Reroll"
T.act(st,g,None,{"do":"lock","name":"Jax Reroll"});c,r=top(g);assert c[0][0]=="Jax Reroll" and r["locked"]=="Jax Reroll"
T.act(st,g,None,{"do":"lock","name":"Classical Jhin"});c,r=top(g);assert c[0][0]=="Classical Jhin"
T.act(st,g,None,{"do":"lock","name":"Classical Jhin"});assert g.locked is None
# champions I don't have are never made up
for team,extra,lvl in((["Lillia","Neeko"],{"K/DA":4},5),(["Lillia"],{"K/DA":3},3),(["Lillia","Neeko","Gragas"],{"K/DA":7},6),(["Kayn","Sett"],{"Heartsteel":3},4),(["Olaf","Gnar"],{"Pentakill":3},4)):
    g=W.Game(st);g.level=lvl;p=pan(team);p.update(extra);see(g,p,1);assert ids(g)<=set(team),(team,ids(g));print(team,"->",sorted(ids(g)))
g=W.Game(st);g.level=6;g.add_unit("Akali (K/DA)");see(g,{**pan(["Lillia","Akali (K/DA)"])},1);assert "Akali (K/DA)" in ids(g)
print("BUG TESTS OK")
