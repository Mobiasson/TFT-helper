"""Emblems on champions: seen in the picture, and counted as a taken place. Needs the recordings."""
import sys,os,tempfile,zipfile,glob;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import cv2,numpy as np,icons,watcher,tft_helper as T
z="/mnt/project-files/recordings/match 2026-12-27 1150.zip"
if os.path.exists(z):
    f=zipfile.ZipFile(z);size=.0117*1600
    for n,at in((186,(920,276)),(212,(818,283)),(238,(820,283)),(352,(1077,351))):
        i=cv2.imdecode(np.frombuffer(f.read(next(x for x in f.namelist() if x.endswith(f"{n:05}.jpg"))),np.uint8),1)
        got=icons.Icons._emblems(i[90:720,192:1280],size);assert any(abs(x+192-at[0])<4 and abs(y+90-at[1])<4 for x,y in got),(n,got)
T.CACHE=tempfile.mkdtemp()+"/r.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();g=watcher.Game(st)
g.units={k:dict(count=1,items=["VN","TV"] if k=="K'Sante" else [],carry=None,role=None,manual=False) for k in("K'Sante","Leona")}
g.see_emblems([("K'Sante",False)],now=100);assert not g.badges
g.see_emblems([("K'Sante",False)],now=103);assert "K'Sante" in g.badges and g.units["K'Sante"]["items"]
for t in(110,113,118):g.see_emblems([("K'Sante",True)],now=t)
assert g.units["K'Sante"]["items"]==[],"only the emblem is left"
g.see_emblems([],{"K'Sante"},now=140);assert not g.badges
print("EMBLEM OK")
