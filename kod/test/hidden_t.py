"""Somebody behind a tooltip stays mine, a sold one goes, a level tip stays for the round, one misread star is no 3-star."""
import os,sys,time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,watcher as W
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();ch=st["champions"]
clk=[1000.0];time.time=lambda:clk[0]
def bar(k,seat=None,s=1,isnt=()):return {"name":k,"x":0.1*(seat or 0),"y":.7 if seat is not None else .4,"stars":s,"seat":seat,"isnt":set(isnt)}
def look(g,bars,sec):
    g.seats={b["seat"]:1.0 for b in bars if b["seat"] is not None}
    for _ in range(int(sec)):clk[0]+=1;g.see_faces(bars,clk[0])
def gold(g,n):
    for _ in range(2):g.see_stage((5,5),7,None,n)
team=["Nasus","K'Sante","Shyvana","Kennen","Vi","Jax","Seraphine"];shared=st.get("sharedTraits",())
def start():
    g=W.Game(st);g.owner="me";gold(g,36)
    for k in team:g.units[k]={"count":9 if k in("Jax","Seraphine") else 1,"items":[],"carry":None,"role":None,"manual":False};g.misses[k]=0
    g.my_traits=dict(Counter(t for k in team for t in ch[k]["traits"] if t not in shared))
    look(g,[bar(k,s=3 if k in("Jax","Seraphine") else 1) for k in team]+[bar("K'Sante",0)],4);assert g.team==set(team),g.team
    return g
covered=[bar(k) for k in team[:5]]+[bar("K'Sante",0)]
g=start();look(g,covered,12)                         # the match of 31 December 07:07, picture 293
assert {"Jax","Seraphine"}<=set(g.units) and g.team==set(team) and g.units["Jax"]["count"]==9,(g.units,g.team)
# Sold: the gold went up and the trait list changed
g=start();gold(g,45);g.my_traits=dict(Counter(t for k in team if k!="Jax" for t in ch[k]["traits"] if t not in shared))
look(g,[bar(k) for k in team if k not in("Jax",)]+[bar("K'Sante",0)],8);assert "Jax" not in g.units and "Seraphine" in g.units,g.units
# Copies: a 2-star on the board I can't name and one on the bench are both his, and bought to 3 stars he stays (1 January 09:41)
def lucian():
    g=start();g.units["Nasus"]["count"]=5;g.sees={}
    look(g,[bar(None,s=2,isnt=()) if k=="Nasus" else bar(k,s=3 if k in("Jax","Seraphine") else 1) for k in team]+[bar("Nasus",0,2),bar("Nasus",1),bar("Nasus",2)],4);return g
g=lucian();assert g.units["Nasus"]["count"]==8,g.units["Nasus"]
g=start();g.units["Nasus"]["count"]=5;three=[bar(None,s=3,isnt=("Nasus",)) if k=="Nasus" else bar(k,s=3 if k in("Jax","Seraphine") else 1) for k in team]+[bar("K'Sante",0)]
look(g,three,12);assert g.units["Nasus"]["count"]==9,g.units.get("Nasus")
# The gold for all of him, and the next look doesn't show him: sold, whoever else I can't name (Renata, 1 January 10:15)
g=start();g.units["Zoe"]={"count":6,"items":[],"carry":None,"role":None,"manual":False};bench=[bar("Zoe",0,2),bar("Zoe",1,2),bar("K'Sante",2)];full=[bar(k,s=3 if k in("Jax","Seraphine") else 1) for k in team]
look(g,full+bench,4);assert g.units["Zoe"]["count"]==6;gold(g,g.gold+6*ch["Zoe"]["cost"]-2*(ch["Zoe"]["cost"]>1))
look(g,full+[bar("K'Sante",2),bar(None,3,2)],7);assert "Zoe" not in g.units,g.units["Zoe"]
# The same when two went between two looks at my gold
g=start();new=lambda n:{"count":n,"items":[],"carry":None,"role":None,"manual":False};g.units["Zoe"]=new(6);g.units["Renata Glasc"]=new(3)
look(g,full+[bar("Zoe",0,2),bar("Zoe",1,2),bar("Renata Glasc",3,2)],4);c=ch["Renata Glasc"]["cost"];gold(g,g.gold+6*ch["Zoe"]["cost"]+3*c-(c>1))
look(g,full+[bar("K'Sante",2),bar(None,4,2)],7);assert not {"Zoe","Renata Glasc"}&set(g.units),g.units
# Nobody of my bench is sold because a fight hides it
g=start();g.units["Zoe"]={"count":2,"items":[],"carry":None,"role":None,"manual":False};look(g,full+[bar("Zoe",0),bar("Zoe",1)],4);look(g,full,30)
assert g.units.get("Zoe",{}).get("count")==2,g.units.get("Zoe")
# One roll or level decision a round, also for a level
G=type("G",(),{"gold_tip":None})
def said(g,do,gold,t,stars=(),hp=57,xp=(32,68),key=((5,2),8)):
    s=[{"do":do,"why":"Costs 36 gold, you keep 19"}];T.hold_gold(g,s,key,stars,gold,t,hp,xp);return s[0]["do"],s[0]["why"]
g=G();assert said(g,"Level to 9",55,0)[0]=="Level to 9"
assert said(g,"Roll down to 30 gold",51,5)==("Level to 9","Costs 36 gold, you keep 15")
said(g,"Save for level 9",5,6);assert said(g,"Roll down to 30 gold",51,7)[0]=="Level to 9"     # gold misread for one look
assert said(g,"Roll down to 30 gold",30,9)[0]=="Roll down to 30 gold" and said(g,"Roll down to 30 gold",33,13)[0]=="Roll down to 30 gold"   # the gold is gone
g=G();said(g,"Level to 9",55,0);assert said(g,"Roll down to 30 gold",51,1,hp=20)[0].startswith("Roll")   # health changed: at once
g=G();said(g,"Level to 9",55,0);assert said(g,"Roll down to 30 gold",51,1,(("Yone",2),))[0].startswith("Roll")   # so did a star
g=G();said(g,"Roll down to 30 gold",60,0);assert said(g,"Level to 9",50,2)[0]=="Roll down to 30 gold"
assert said(g,"Level to 9",31,4)[0]=="Level to 9"                                              # that roll is over
g=G();said(g,"Save to 50 gold",41,0);assert said(g,"Level to 9",50,2)[0]=="Level to 9"         # enough gold now: no waiting
g=G();r="Roll down to 30 gold";said(g,r,60,0);assert said(g,r,4,2)[0]=="Stop rolling" and said(g,r,60,3)[0]==r     # gold misread for one look
assert said(g,r,31,8)[0]=="Stop rolling" and said(g,r,44,12)[0]=="Stop rolling"                # down for real: it stays over
# Another comp locked in the middle of a round: its own gold tip at once. The comp suggested changes nothing
g=G();T.hold_gold(g,[{"do":"Level to 8","why":""}],((5,1),7,"A"),(),77,0,50,None);z=[{"do":"Roll down to 50 gold","why":""}]
T.hold_gold(g,z,((5,1),7,"B"),(),77,1,50,None);assert z[0]["do"]=="Roll down to 50 gold"
g=W.Game(st);[g.see_stage((4,2),x) for x in (7,7,76,76)];assert g.level==7                    # "Lvl. 7" ran into the XP
# Another comp suggested: nothing for a moment, then its tip, and only once a round
g=G();z=lambda do,t,c:(lambda s:(T.hold_gold(g,s,((5,1),7,None),(),77,t,50,(20,56),c),s[0]["do"])[1])([{"do":do,"why":"Costs 36 gold, you keep 19"}])
R,L="Roll down to 50 gold","Level to 8";assert [z(R,0,"A"),z(L,20,"B"),z(R,23,"A"),z(L,26,"B"),z(L,30,"B")]==[R]*5
assert z(L,37,"B")==L and z(R,40,"A")==L and z(R,60,"A")==L
# The gold of the round came in: no longer "stay"
g=G();said(g,"Stay at 50 gold",49,0);assert said(g,"Roll down to 50 gold",62,20)[0]=="Roll down to 50 gold"
# Near the third star: bought, and never sold for interest. Nor are copies of somebody with items
import lineup
f_={"Jax":3,"Nasus":3,"Kennen":3,"Zoe":8};ad=lambda n,shop,it:lineup.advise(st,{**f_,"Zoe":n},{},shop,4,18,it,goal=["Jax","Nasus"],stage=4)
assert [b["id"] for b in ad(7,["Zoe"],{})["buy"]]==["Zoe"],ad(7,["Zoe"],{})["buy"]
assert not ad(8,[],{})["sell"] and not ad(5,[],{"Zoe":["BT"]})["sell"] and ad(5,[],{})["sell"],ad(5,[],{})["sell"]
# Opponents' stars
g=W.Game(st);g.names=["A"];g.stage=(4,2);see=lambda s:(g.see_them("A",[("Yone",s)]),g.foes["A"]["units"])[1]
see(1);assert see(1)=={};assert see(1)=={"Yone":1} and see(3)=={"Yone":1} and see(3)=={"Yone":2} and see(3)=={"Yone":3}
print("HIDDEN OK")
