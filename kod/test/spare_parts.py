"""Components lie unused and the comp's own champions aren't here yet: what to
build for the late game, and who holds it until then."""
import sys,time,threading;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/home/claude")
import tft_helper as T,watcher as W
T.CACHE="/tmp/none_spare.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.status,w.reading="Reading TFT",True
def state(comp,units,parts,stage=(3,5)):
    with g.lock:
        g.units.clear();g.picks={};g.second={};g.locked=comp;g.level,g.stage,g.xp,g.gold,g.health=7,stage,(8,60),20,64
    for k,(n,i) in units.items():
        g.add_unit(k,True);g.units[k].update(count=n,items=list(i),manual=False)
    g.team=set(units);g.components=dict(parts);T.view(st,g,w);v=T.view(st,g,w)
    assert not [s for s in v["play"]["steps"] if s["do"].startswith(("Build","Keep the","Move"))],v["play"]["steps"]
    return v,[{"do":f"Build {st['items'][p['item']]['name']} on {p['unit']}"} for p in v["plan"][:1]]
G="Jazz Jinx"
# the stand-in carry holds for Jinx, and the tip says so
v,b=state(G,{"Viego":(3,[]),"Taric":(3,["NG","TV","TV"]),"Annie":(1,[])},{"B":2})
assert b and b[0]["do"]=="Build Deathblade on Viego" and v["plan"][0]["for"]=="Jinx",b
# the comp's own champions are full: the item goes on somebody outside the comp, who is sold later
need=[(k,u) for k,u in T.wanted_later(st,[{"id":"Jinx","items":[]}],v["comps"][0])];print(need[:6])
v,b=state(G,{"Jinx":(3,["BG","TL","BB"]),"Taric":(3,["NG","TV","TV"]),"Syndra":(3,["TT","RL","RT"]),"Annie":(1,[]),"Ziggs":(3,[])},{"R":2,"L":1,"G":1,"W":1})
print(b,v["plan"],v["holds"],v["stores"]);p=v["plan"][0];goal={u["id"] for u in v["comps"][0]["units"]}
assert p["for"] in goal and p["unit"] not in goal and p["for"] not in g.units and p["item"] in v["comps"][0]["builds"][p["for"]],p
held=p
# it is built: not asked for twice, and the window knows who it is for
u={"Jinx":(3,["BG","TL","BB"]),"Taric":(3,["NG","TV","TV"]),"Syndra":(3,["TT","RL","RT"]),"Annie":(1,[]),"Ziggs":(3,[])}
u[p["unit"]]=(u[p["unit"]][0],[p["item"]]);v,b=state(G,u,{c:2 for c in p["item"]})
assert not any(q["item"]==p["item"] and q.get("for")==p["for"] for q in v["plan"]),v["plan"]
assert {**v["holds"],**v["stores"]}.get(p["unit"])==p["for"],(v["holds"],v["stores"])
# nothing the comp wants can be made: something that helps now, never what a champion already wears, and never on a full one
v,b=state("Viego Slayer Reroll",{"Viego":(3,["BL"]),"Amumu":(3,["GG","TG","VN"]),"Camille":(3,[]),"Katarina":(1,[]),"Olaf":(1,[])},{"R":1,"T":2,"W":1},(4,2));assert not b,b          # nothing good for anybody here: no random item
v,b=state("Viego Slayer Reroll",{"Viego":(3,["BL"]),"Amumu":(3,["GG","TG","VN"]),"Camille":(3,[]),"Katarina":(1,[]),"Olaf":(1,[])},{"V":1,"W":1,"R":1,"T":1},(4,2))
print(b,v["plan"]);assert not b or v["plan"][0]["unit"] not in("Viego","Amumu")
# one or two loose components early are no pile
v,b=state("Viego Slayer Reroll",{"Viego":(3,["BL"]),"Amumu":(3,["GG","TG","VN"]),"Katarina":(1,[])},{"R":1,"W":1},(3,1));assert not b,b
print("SPARE PARTS OK");import os;os._exit(0)
