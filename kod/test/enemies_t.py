import sys,os,json,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
import tft_helper as T, watcher as W, enemies
T.CACHE="/tmp/trust.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static()
g=W.Game(st);g.stage=(3,2)
g.see_them("Alpha",[("Braum",2)]);assert g.foes["Alpha"]["units"]=={}
g.see_them("Alpha",[("Braum",2),("Annie",1)]);assert g.foes["Alpha"]["units"]=={}
g.see_them("Alpha",[("Braum",2),("Annie",1)]);assert g.foes["Alpha"]["units"]=={"Braum":2},g.foes
g.stage=(3,6);g.see_them("Alpha",[("Jax",1)]);assert g.foes["Alpha"]["units"]=={"Braum":2}
g.see_them("Alpha",[("Jax",1)]);g.see_them("Alpha",[("Jax",1)]);assert g.foes["Alpha"]["units"]=={"Jax":1}     # a new round replaces
p,h=T.taken_copies([{"name":"Alpha","units":["Lux"],"dead":False}],{"Alpha":{"Jax":2}},{"Alpha":{"Jax":1,"Braum":2}})
assert h=={"Lux":1,"Jax":3,"Braum":3},h
assert enemies.red_bars(np.zeros((900,1600,3),np.uint8))==[]
assert enemies.Eyes().look(np.zeros((900,1600,3),np.uint8))==[]
# How sure: in three pictures, and no two of the same moment. Once is not enough, however clear
g.reset();g.stage=(3,2);see=lambda c,p,t,who="Alpha":(g.see_them(who,[(c,1,p)],t),g.foes.get("Alpha",{}).get("units",{}))[1]
assert see("Jax",.7,100.)=={} and see("Jax",.7,101.)=={} and see("Jax",.7,103.)=={} and see("Jax",.7,106.)=={"Jax":1} and see("Zoe",.99,103.)=={"Jax":1} and see("Zoe",.5,106.)=={"Jax":1}
# A fight: what I saw before his name could be read is his, and next round starts anew
g.reset();g.stage=(3,2);see("Jax",.9,97.,None);see("Jax",.9,100.,None);assert see("Jax",.9,103.,None)=={};g.facing("Alpha");assert g.foes["Alpha"]["units"]=={"Jax":1}
see("Zoe",.9,104.,None);assert see("Zoe",.9,107.,None)=={"Jax":1};assert see("Zoe",.9,110.,None)=={"Jax":1,"Zoe":1};g.stage=(3,3);see("Lux",.9,127.,None);see("Lux",.9,130.,None);assert see("Lux",.9,133.,None)=={"Jax":1,"Zoe":1};g.facing("Beta");assert g.foes["Beta"]["units"]=={"Lux":1}
# What his damage list said stays, and what I see comes on top
g.see_list("Beta",[("Ashe",1),("Jinx",2),("Zeri",1)]);g.see_them(None,[("Lux",1,.99)],140.);assert set(g.foes["Beta"]["units"])=={"Ashe","Jinx","Zeri","Lux"}
# Bars: full, hurt, and an orange one in the damage list
a=np.full((900,1600,3),(160,140,90),np.uint8)
def bar(x,y,n,c=(155,20,20)):a[y-3:y+9,x-30:x+30]=(5,20,35);a[y-1:y+4,x-27:x-27+n]=c
bar(700,200,53);bar(900,300,9);bar(1380,400,53,(220,90,10));bar(600,400,53,(30,160,30));a[405:408,573:626]=(150,30,30);b=enemies.red_bars(a);assert len(b)==2 and abs(b[0][0]+100/900)<.004 and abs(b[1][0]-100/900)<.004,b
g.reset();view=T.view(st,g,type("Wt",(),{"status":"","reading":True,"windows":[],"icon_count":0})());json.dumps(view)
g.reset();assert g.foes=={}
print("ENEMIES OK")
