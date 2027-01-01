import sys,os,json,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
import tft_helper as T, watcher as W, enemies
T.CACHE="/tmp/trust.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static()
g=W.Game(st);g.stage=(3,2)
g.see_them("Alpha",[("Braum",2)]);assert g.foes["Alpha"]["units"]=={}
g.see_them("Alpha",[("Braum",2),("Annie",1)]);assert g.foes["Alpha"]["units"]=={"Braum":2},g.foes
g.stage=(3,6);g.see_them("Alpha",[("Jax",1)]);assert g.foes["Alpha"]["units"]=={"Braum":2}
g.see_them("Alpha",[("Jax",1)]);assert g.foes["Alpha"]["units"]=={"Jax":1}     # a new round replaces
p,h=T.taken_copies([{"name":"Alpha","units":["Lux"],"dead":False}],{"Alpha":{"Jax":2}},{"Alpha":{"Jax":1,"Braum":2}})
assert h=={"Lux":1,"Jax":3,"Braum":3},h
assert enemies.red_bars(np.zeros((900,1600,3),np.uint8))==[]
assert enemies.Eyes().look(np.zeros((900,1600,3),np.uint8))==[]
view=T.view(st,g,type("Wt",(),{"status":"","reading":True,"windows":[],"icon_count":0})());json.dumps(view)
g.reset();assert g.foes=={}
print("ENEMIES OK")
