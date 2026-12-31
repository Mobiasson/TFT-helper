"""December 25, 2-3 and 2-4: three emblems, and champions I don't have were suggested."""
import sys,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ck=[1e9];time.time=lambda:ck[0]
a={'Heartsteel':2,'Classical':2,'Slayer':2,'Frontman':1,'Collab':1};b={'Heartsteel':3,'Classical':2,'Slayer':2,'Frontman':1,'Hitmaker':1,'Illbeats':1,'Trickshot':1,'Collab':1}
own={"Kayn","Katarina","Sett","Draven"}
t,ok,e=W.solve_mine(st,a,0,4,own-{"Draven"},(),[],None);assert t==[{"Kayn","Katarina","Sett"}] and ok and e==["Classical"],(t,e)
t,ok,e=W.solve_mine(st,b,0,4,own,(),["Classical"],None);assert t==[own] and ok and sorted(e)==["Heartsteel","Hitmaker"],(t,e)
t,ok,e=W.solve_mine(st,b,0,4,own,(),[],None);assert t==[own] and len(e)==3,(t,e)
t,ok,e=W.solve_mine(st,b,0,4,{"Kayn","Katarina"},(),[],None);print("two strangers:",t,ok);assert not ok or len(t)!=1 or not any("Thresh" in x for x in t)
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.status,w.reading="Reading TFT",True;g.owner="me";g.level,g.stage,g.health,g.gold,g.gold_at=4,(2,3),92,22,(2,3);g.shop=["Olaf",None,"Lucian",None,None]
for u in("Kayn","Katarina","Katarina","Sett","Varus"):g.add_unit(u)
g.locked="Draven Reroll";seen=[]
def look(p):
    g._infer_mine(p);g.my_traits=dict(p);ck[0]+=1
    v=T.view(st,g,w);return [x["do"] for x in v["play"]["steps"]],v
for i in range(45):
    s,v=look(a);seen.append(s[0])
print(list(dict.fromkeys(seen)),g.team);assert any("Varus" in x for x in seen[:20]) and not any("Varus" in x for x in s) and any(x.startswith("Buy") for x in s),s
g.add_unit("Varus");look(a);assert "Varus" not in g.doubt
g.see_stage((2,3),4,None,23);g.see_stage((2,3),4,None,23);s,v=look(a);assert "Varus" in g.doubt and not any("Varus" in x for x in s),s
g.see_stage((2,4),4,None,29);g.see_stage((2,4),4,None,29);g.add_unit("Draven")
for i in range(4):s,v=look(b)
assert g.team==own and v["ready"]["out"]==[] and "Thresh" not in str(v["play"])+str(v["units"])+str(v["ready"]),(g.team,v["ready"])
g.level=5;g.gold=15;g.stage=(2,5);c=dict(b)
for shop,want in((["Olaf",None,"Lucian",None,None],"Buy"),([None]*5,"spare Katarina")):
    g.shop=shop
    for i in range(5):s,v=look(c)
    print(s,g.team);assert any(want in x for x in s) and not any("Thresh" in x or "Varus" in x for x in s),s
print("EMBLEMS OK")
