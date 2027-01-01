"""One test per problem found in the version 9 audit."""
import sys,time,os,tempfile;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
from coach import coach
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];pan=lambda t:dict(Counter(x for k in t for x in ch[k]["traits"]))
me=["Kennen","Lillia","Nasus","Jax","Samira"];xaf=["Yasuo","Yone","Kayn","Camille","Qiyana","Ekko"]
def see(g,p,t,vis=None):
    a=g.see_traits(p,t,t,vis);return g.see_traits(p,t+.1,t+.1,vis) if a else a
def new():
    g=W.Game(st);g.level=5;g.names=["XAF","Aldin","shzle","Paya El Padré"];see(g,pan(me),0,lambda:{"me"});return g
bad=[]
def check(name,f):
    try:ok=f()
    except Exception as e:ok=False;name+=f" ({type(e).__name__}: {e})"
    print("ok  " if ok else "FAIL",name);bad.append(name) if not ok else 0
def t1():
    g=new();see(g,pan(xaf),5,lambda:set());a=g.unsure;see(g,pan(me),9,lambda:{"me"});return a and not g.unsure
check("question about whose board goes away at home",t1)
def t2():
    g=new();g.add_unit("Ezreal");g.my_traits={};g._store(pan(me),1);g.board();g.units["Ezreal"]["left"]=time.time()-300;g.doubt.add("Ezreal");g.board();return "Ezreal" not in g.units
check("sold champions are forgotten",t2)
check("Collab is never what a comp is built around",lambda:"Collab" not in T.main_traits(st,{"Collab":3,"Slayer":3}))
C={c["name"]:c for c in T.rank_comps(st,{},[])}
def co(name,rnd,lvl,xp,gold,hp=80,shop=(),**k):return [s["do"] for s in coach(ch,C[name],st["plans"][name],{},[],list(shop),rnd,lvl,xp,gold,hp,**k)["steps"]]
check("no XP advice in stage 1",lambda:all("evel" not in x and "XP" not in x for l in(1,2,3) for g in(0,3,8,12) for x in co("Jax Reroll",(1,3),l,None,g)))
tk={"component":"Recurve Bow","item":"x","unit":"Jax"}
check("carousel comes first on its round",lambda:co("Jax Reroll",(3,4),6,(2,36),44,shop=["Jax"],take=tk,craft=[{"item":"y","unit":"Jax"}])[0]=="Take Recurve Bow")
check("gold above 50 goes into XP when not rolling",lambda:co("Classical Jhin",(3,5),6,(0,36),64)==["Buy XP down to 50 gold"])
def t3():
    g=new();p=pan(me);p["Bodyguard"]+=1;see(g,p,5,lambda:{"XAF"});return g.owner=="me" and "XAF" not in g.opponents
check("a fight at my place is not saved as the opponent's board",t3)
def t4():
    g=new();g.click("XAF",5);see(g,pan(xaf),6,lambda:{"me"});return g.owner=="XAF" and g.my_traits==pan(me)
check("visiting a clicked player doesn't overwrite my board",t4)
def t5():
    g=new();g.owner="XAF";g._store(pan(me),2);T.act(st,g,None,{"do":"mine"});see(g,pan(me),9,lambda:{"XAF"});return g.owner=="me" and "XAF" not in g.opponents
check("the button 'This is my board' wins",t5)
check("accents in names",lambda:W.norm("Paya El Padré")==W.norm("Paya El Padre") and W.norm("Привет")!="")
def t6():
    d=tempfile.mkdtemp();w=W.Watcher(None,d+"/debug");w.choose(["wrong","x"]);w.choose_again();return w.choice is None and w.show_all and not os.path.exists(d+"/window.json")
check("a wrong window can be chosen again",t6)
def t7():
    g=new();g.goal=None;v=T.view(st,g,W.Watcher(g,"/tmp/x/d"));u=v["wants"][0]["unit"];b={x["id"]:x for x in v["board"]};return b[u]["carry"] or b[u]["tank"]
check("carousel advice is for the carry or main tank",t7)
def t8():
    g=W.Game(st);g.level=4;g.units={};g.add_unit("Neeko",True);g.board();g.carry_now="Neeko"
    g.add_unit("Kai'Sa",True);g.add_unit("Kai'Sa",True);return next(b["id"] for b in g.board() if b["carry"])=="Kai'Sa"
check("a clearly stronger champion does take over as carry",t8)
def t9():   # nobody shares its main trait: a side trait is no clash
    r=[{"name":"X","units":[],"traits":{"Juggernaut":2,"Frontman":4},"dead":False}];return "X" not in {c["name"]:c for c in T.rank_comps(st,{},r)}["Classical Jhin"]["clash"]
check("a small shared side trait is no clash",t9)
def t10():
    r=[{"name":n,"units":["Jax","Nasus","Vi","Leona","K'Sante"],"traits":{"Bodyguard":5},"dead":False} for n in "AB"]
    own={k:1 for k in me};late=T.rank_comps(st,own,r,3);early=T.rank_comps(st,{"Lillia":1},r,2)
    return late[0]["name"]=="Jax Reroll" and early[0]["name"]!="Jax Reroll" and [c["have"] for c in T.rank_comps(st,own,[],4)[:2]]==[4,1]
check("half a comp in stage 3 beats an empty one, early on a free one wins",t10)
def t11():
    st["augments"].update({"Rich":{"desc":"Gain gold","traits":[]},"Slay":{"desc":"Slayer","traits":["Slayer"]},"Hp":{"desc":"health","traits":[]}})
    r=lambda n:T.rate_augments(st,n,pan(me),T.rank_comps(st,{},[]),[],Counter(),7)
    a={x["name"]:x["why"] for x in r(["Rich","Slay","Hp"])};print("    ",a);return a["Rich"]=="too few games for a grade" and "don't play Slayer" in a["Slay"] and r(["Slay","Rich","Hp"])[-1]["name"]=="Slay"
check("augment reasons are reasons for it",t11)
print("AUDIT OK" if not bad else f"{len(bad)} FAILED")
