"""Recorder: no match is ever deleted, and a nearly full disk stops it."""
import sys,os,tempfile,threading,time;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import numpy as np;from PIL import Image
import recorder as R,watcher as W,tft_helper as T
T.CACHE=tempfile.mkdtemp()+"/r.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static()
tmp=tempfile.mkdtemp();os.makedirs(tmp+"/app");g=W.Game(st);w=W.Watcher(g,tmp+"/app/debug")
r=R.Recorder(w,lambda:{"comps":[]},(),tmp+"/rec");w.now,w.front,w.reading=Image.fromarray(np.zeros((90,160,3),np.uint8)),True,True
now=[1000.0];zips=lambda:sorted(f for f in os.listdir(tmp+"/rec") if f.endswith(".zip"))
def run(s):
    for _ in range(int(s*2)):r.tick(now[0]);now[0]+=.5
k=[0];real=time.strftime;time.strftime=lambda f,*a:"match 2026-12-27 %04d"%k[0] if f.startswith("match") else real(f,*a)
for m in range(25):
    k[0]=m;g.stage=(4,2);run(40);g.stage=(1,2);run(1)
r.finish();first=zips();assert len(first)>=25 and "match 2026-12-27 0000.zip" in first,len(first)
# the disk is nearly full: the match so far is saved, nothing more is recorded, nothing is deleted
g.stage=(3,1);run(40);assert r.dir;r.full=True;run(1);assert not r.dir and len(zips())==len(first)+1 and r.state()["full"]
run(40);assert not r.dir and not r.count;r.full=False;run(5);assert r.dir and not r.state()["full"];r.finish()
assert set(first)<=set(zips())
# it notices by itself, also before the folder exists
q=R.Recorder(w,lambda:{"comps":[]},(),tmp+"/not/yet");assert q.space()>0
R.shutil.disk_usage=lambda p:type("D",(),{"free":1e9})();threading.Thread(target=q._run,daemon=True).start();time.sleep(.5);assert q.full
print("REC OK")
