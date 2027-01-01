import sys;sys.path.insert(0,"/home/claude")
import tft_helper as T,meta
from coach import coach
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"]
C={c["name"]:c for c in T.rank_comps(st,{},[])}
def go(comp,rnd,lvl,xp,gold,hp,owned,shop=(),**k):
    r=coach(ch,C[comp],st["plans"][comp],{o:1 for o in owned},list(owned),list(shop),rnd,lvl,xp,gold,hp,**k)
    print(f"{comp[:18]:18} {rnd} L{lvl} {xp} {gold}g {hp}hp ->",[s["do"] for s in r["steps"]]);return r
d=lambda r:" | ".join(s["do"] for s in r["steps"])
me=["Jax","Nasus","Kennen","Lillia","Samira"]
def has(t,*a,**k):
    r=go(*a,**k);assert t in d(r),(t,d(r));return r
r=full={"Seraphine":3,"Jax":3,"Nasus":3,"Kennen":1,"Lillia":1}
def go(comp,rnd,lvl,xp,gold,hp,owned,shop=(),riv=0,**k):
    o=owned if isinstance(owned,dict) else {o:1 for o in owned}
    r=coach(ch,{**C[comp],"rivals":riv},st["plans"][comp],o,list(o),list(shop),rnd,lvl,xp,gold,hp,**k)
    print(f"{comp[:18]:18} {rnd} L{lvl} {xp} {gold}g {hp}hp ->",[s["do"] for s in r["steps"]]);return r
jh=["Lucian"];j2={"Jhin":3,"Thresh":3};hy=["Ziggs","Kobuko"]
has("Buy Nasus","Jax Reroll",(3,5),6,(2,36),40,70,me,["Nasus","?"])
# VoidS1n: level 4 on 2-1 only with a reason, 30 gold to level in stage 3, over 35 left on 8
has("Don't level yet","Classical Jhin",(2,1),3,(2,6),8,100,jh)
has("Level to 4","Classical Jhin",(2,1),3,(2,6),8,100,{"Lucian":3})
has("Level to 6","Jax Reroll",(3,3),5,(6,20),36,78,me)
has("Save for level 6","Classical Jhin",(3,2),5,(2,20),22,80,jh)
has("Level to 7","Classical Jhin",(3,6),6,(20,36),50,60,jh)
has("Save for level 7","Classical Jhin",(3,6),6,(10,36),50,60,jh)
has("Level to 7","Classical Jhin",(4,1),6,(20,36),50,60,jh)
has("Buy XP down to 50","Classical Jhin",(3,6),6,(0,36),58,60,jh)
has("Level to 8","Classical Jhin",(4,2),7,(48,60),50,60,jh)
has("Level to 8","Classical Jhin",(4,2),7,(40,60),50,60,jh)      # 30 left pays the same interest as the 35 asked for
has("Save for level 8","Classical Jhin",(4,2),7,(36,60),50,60,jh)
assert "Level to 8" not in d(go("Classical Jhin",(4,1),7,(48,60),50,60,jh))
has("Level to 8","Classical Jhin",(4,1),7,(48,60),50,60,jh,riv=2)
has("Roll down to 30","Classical Jhin",(4,5),8,(0,68),50,60,jh)
has("Level to 9","Classical Jhin",(5,5),8,(40,68),70,60,j2)
has("Level to 9","Classical Jhin",(5,5),8,(40,68),70,80,jh)
assert "Level to 9" not in d(go("Classical Jhin",(5,5),8,(40,68),70,60,jh))
# TFT Academy: 2-costs roll on 6 for 2-stars, then slow roll; 1-costs slow roll on 5
has("Roll down to 30 gold","Jax Reroll",(3,2),6,(0,36),44,70,me)
has("Save to 50","Jax Reroll",(3,2),6,(0,36),44,70,full)
has("Roll down to 50","Jax Reroll",(3,6),6,(2,36),58,70,full)
has("Roll down to 50","Hyperpop Reroll",(3,5),6,(2,36),60,80,hy)
has("Stay at 50","Hyperpop Reroll",(3,2),5,(2,20),50,80,hy)
assert "Level" not in d(go("Jax Reroll",(4,5),6,(2,36),60,70,full))
has("Level to 7","Jax Reroll",(4,5),6,(20,36),50,70,{"Jax":9,"Nasus":9})
has("Save to 50","Viego Slayer Reroll",(3,5),7,(0,60),40,70,["Viego"])
has("Roll down to 30 gold","Viego Slayer Reroll",(4,1),7,(0,60),40,70,["Viego"])
has("Reroll 4 times","Jax Reroll",(2,2),3,(2,6),12,100,["Jax"])
assert "Reroll 4" not in d(go("Jax Reroll",(2,2),3,(2,6),12,100,["Jax","Seraphine"])) and "Reroll 4" not in d(go("Classical Jhin",(2,2),3,(2,6),12,100,["Jax"]))
# fast 9: no roll-down on 8 while healthy, roll on 9
assert "Roll" not in d(go("Vladimir Fast 9",(4,3),8,(0,68),40,85,["Bard"]))
has("Save for level 9","Vladimir Fast 9",(4,3),8,(0,68),40,60,["Bard"])    # a 5-cost at level 8: 1 in 7 with that gold
has("Roll down to 30","Vladimir Fast 9",(5,2),9,(0,68),60,80,["Bard"])
has("Save to 50","Jax Reroll",(3,5),6,(0,36),44,70,me)   # one roll-down, then save
# health: two losses, one loss
has("Roll down to 10","Jax Reroll",(4,2),6,(2,36),30,22,full)
has("Roll all your gold","Classical Jhin",(5,1),8,(0,68),40,15,jh)
go("Rock Aurora",(1,2),1,None,2,100,[],["Olaf","Gnar",None,None,None]);go("Rock Aurora",None,None,None,None,None,[])
assert "carousel" in d(go("Jax Reroll",(3,3),6,(2,36),44,70,me,take={"component":"Recurve Bow","item":"x","unit":"Jax"}))
def pos(n):
    b=C["Jax Reroll"]["units"];b=[u["id"] for u in b]
    o=[{"name":f"p{i}","units":b,"traits":{"Bodyguard":6},"dead":False} for i in range(n)]
    return [c["name"] for c in T.rank_comps(st,{u:1 for u in b[:2]},o)].index("Jax Reroll")
print("place of my comp with 0-3 rivals",[pos(n) for n in range(4)])
assert pos(0)==0 and pos(3)>pos(1)
# augments follow the tier list
A=st["augments"];A.update({n:{"desc":"","traits":t} for n,t in {"Hedge Fund":[],"Cloning":[],"Slayer Crown":["Slayer"],"K/DA Crown":["K/DA"],"Unknown":[]}.items()})
r=T.rate_augments(st,["Hedge Fund","Slayer Crown","Cloning"],{"Bodyguard":4},[C["Jax Reroll"]],[],{},5)
assert [x["name"] for x in r]==["Cloning","Hedge Fund","Slayer Crown"],r
# from the match that ended 7th: a round behind, 8 of 10 XP, 44 gold: 4 gold is level 5 now, at no interest
f="Heartsteel Aphelios Yone";up=lambda rnd,lv,xp,g,hp,streak:coach(ch,C[f],st["plans"][f],{"Sett":3},["Sett"],[],rnd,lv,xp,g,hp,streak=streak)["steps"]
assert up((3,1),4,(8,10),44,81,-1)[0]["do"]=="Level to 5",up((3,1),4,(8,10),44,81,-1)
assert up((2,2),3,(4,6),9,95,-1)[0]["do"]=="Don't buy XP"
# sitting on gold while losing stands out, and only then
x=up((3,5),5,(4,20),62,57,-4)[0];assert x.get("urgent") and x["do"]=="Level to 6" and "57 left" in x["why"] and "due on 3-2" in x["why"],x
assert not any(s.get("urgent") for s in up((3,2),5,(0,20),52,90,3))
# a 4-cost carry isn't rolled for before level 8, as pros do, unless the next loss could be the last
assert up((4,3),7,(2,60),50,49,-1)[0]["do"]=="Save for level 8",up((4,3),7,(2,60),50,49,-1)
assert up((4,3),7,(2,60),50,11,-1)[0]["do"].startswith("Roll")
assert not up((4,3),7,(2,60),50,75,-1)[0]["do"].startswith("Roll")
# nothing crashes or contradicts itself anywhere
for c in C:
    for s in range(1,8):
        for n in range(1,8):
            for lv in range(1,11):
                for g in (None,0,9,30,50,77):
                    for hp in (None,12,80):
                        x=coach(ch,C[c],st["plans"][c],{},[],["Olaf","?",None,"Jax","Mel"],(s,n),lv,None,g,hp,augment=[{"name":"A","why":"x"},{"name":"B","why":"y"}] if n==1 else None)
                        t=d(x);assert not("Save" in t and "Roll down" in t),t
                        assert "Level to 11" not in t and "Level to 10" not in t and t.count("Level to")<2
print("COACH OK")
