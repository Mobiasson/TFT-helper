import sys,os,json,time
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
import tft_helper as T, watcher as W, coach as C
T.CACHE="/tmp/trust.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();ch=st["champions"]
o=[{"name":"A","units":["Lux"],"dead":False,"seen":None},{"name":"B","units":["Lux"],"dead":True,"seen":None},{"name":"C","units":[],"dead":False,"seen":time.time()}]
p,h=T.taken_copies(o,{"A":{"Lux":2},"B":{"Lux":3},"C":{"Jax":3}})
assert p=={"Lux":1,"Jax":1} and h=={"Lux":3,"Jax":9},(p,h)
g=W.Game(st)
g.see_names(["Alpha","Bravo","Carol","Delta","Echoo","Fox","Golf"]);g.see_names(["Alpha","Bravo","Carol","Delta","Echoo","Fox","Golf"])
g.see_upgrades([("Alpha","Jax",2,"Jax")]);g.see_upgrades([("A1pha","Jax",3,"Jax"),("Alpha","Jax",2,"Jax")])
assert g.upgrades=={"Alpha":{"Jax":3}},g.upgrades
assert g._their_board({})==[]
g.more,g.level=2,7
assert "Ekko" in g._their_board({'True Damage':5,'R&B':1,'Arcanist':1,'Bodyguard':1,'Frontman':1,'Hitmaker':1,'Juggernaut':1,'Prodigy':1,'Renegade':1})
comp=T.rank_comps(st,{"Jax":1},[],3)
comp=next(c for c in comp if ch[c["carry"]]["cost"]<=3)
carry=comp["carry"];cost=ch[carry]["cost"]
view=T.view(st,g,type("Wt",(),{"status":"","reading":True,"windows":[],"icon_count":0})())
json.dumps(view)
assert view["held"]=={"Jax":9},view["held"]
plan=st["plans"][comp["name"]]
def play(n):
    return C.coach(ch,comp,plan,{carry:1},[carry],[],(3,3),6,(2,36),40,70,held={carry:n},other=("Other comp","Ahri"))["steps"]
most=C.COPIES[cost]
reroll=plan["style"].startswith("reroll");need=(9 if reroll else 3)-1
assert any(s["do"].startswith("Change carry") and "Ahri" in s["why"] for s in play(most-1)),play(most-1)
assert not any(s["do"].startswith(("Change carry","Careful")) for s in play(0))
o=[{"name":"A","seen":None,"dead":False,"clash":[]},{"name":"B","seen":None,"dead":False},{"name":"C","seen":time.time()-10,"dead":False}]
assert T.whom_to_scout(o,{"units":[{"id":"Jax"}],"carry":"Jax","clash":["B"]},{},time.time())=="B"
assert T.whom_to_scout(o[2:],None,{},time.time())==""
print("SCOUT OK")
