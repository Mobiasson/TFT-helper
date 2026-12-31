"""Recorder: a whole fake evening, plus replaying what it saved."""
import sys,time,json,zipfile,os,tempfile,io;sys.path.insert(0,"/home/claude")
exec(open("/home/claude/test/scout_real.py").read().split("for n,i,want")[0])
import recorder as R;R.KEEP=3
D=win("4f0462ab-image.png",671,38,2568,1105);tmp=tempfile.mkdtemp();os.makedirs(tmp+"/app/icons");open(tmp+"/app/icons/x.png","w").write("x");open(tmp+"/app/riot.json","w").write("{}")
g=W.Game(st);w=W.Watcher(g,tmp+"/app/debug");w.recorder=r=R.Recorder(w,lambda:T.view(st,g,w),(tmp+"/app/riot.json",tmp+"/app/icons"),tmp+"/rec")
for k in range(8):w.step(D,rd,k)
w.now,w.front,w.reading=D,True,True
now=1000.0
def run(sec,step=.5):
    global now
    for _ in range(int(sec/step)):r.tick(now);now+=step
run(20);n1=r.count;assert r.dir and n1==4,(n1)
w.front=False;run(20);assert r.count==n1,"recorded while another window was in front"
w.front=True;g.level=7;run(1);assert r.count==n1+1;run(30)
zips=lambda:sorted(f for f in os.listdir(tmp+"/rec") if f.endswith(".zip"))
w.reading=False;run(60);assert not zips();run(70);assert len(zips())==1 and not r.dir and r.state()["saved"]
z=zipfile.ZipFile(tmp+"/rec/"+zips()[0]);assert z.testzip() is None;names=z.namelist();print(len(names),[x for x in names if "extra" in x]);assert "extra/icons/x.png" in names and "extra/riot.json" in names
rows=[json.loads(l) for l in z.read("log.jsonl").decode().splitlines()];assert len(rows)==sum(x.endswith(".jpg") for x in names)
im=Image.open(io.BytesIO(z.read("00000.jpg"))).convert("RGB");print(im.size,"%.0f KB"%(len(z.read("00000.jpg"))/1024),"log row %.0f KB"%(len(json.dumps(rows[0]))/1024),rows[0]["view"]["comps"][0]["name"],rows[0]["raw"]["gold"])
# replay: the saved picture must read the same as the screen did
G2=W.Game(st);w2=W.Watcher(G2,"/tmp/x/d");rd.shop_row=None
for k in range(8):w2.step(im,rd,k)
assert (G2.my_traits,G2.gold,G2.level,G2.stage,G2.health)==(g.my_traits,63,6,(3,3),84) and set(G2.units)>= {"Senna","Viego"},(G2.my_traits,G2.gold,G2.stage)
# next match starts right after: split, and only three are kept
w.reading=True
for m in range(4):
    g.stage=(4,2);run(40);g.stage=(1,2);run(1)
w.reading=False;run(130);print(zips());assert len(zips())==3
keep=sorted(zips(),key=lambda f:os.path.getmtime(tmp+"/rec/"+f));w.reading=True;g.stage=(2,2);run(40);r.finish();assert len(zips())==3 and keep[0] not in zips() or os.path.getmtime(tmp+"/rec/"+keep[0])>time.time()-2;assert keep[1] in zips() and keep[2] in zips(),"deleted a newer match"
# switched off: stops, stays off after a restart, on again
w.reading=True;g.stage=(2,2);run(40);assert r.dir;r.toggle();time.sleep(1);assert not r.dir and not r.on and R.Recorder(w,None,(),tmp+"/rec").on is False
c=len(zips());run(40);assert not r.dir and len(zips())==c;r.toggle();assert r.on and R.Recorder(w,None).on
# cut off in the middle: saved at the next start
run(40);assert r.dir;cut=r.dir;q=R.Recorder(w,None,(),tmp+"/rec");q.leftovers();assert os.path.isdir(cut) and not q.saved,"took a folder that is still in use"
r.leftovers();assert os.path.isdir(cut)
def age(p):
    for f in [*(p+"/"+x for x in os.listdir(p)),p]:os.utime(f,(time.time()-90,)*2)
age(cut);open(cut+".part","w").write("x");q.leftovers();assert os.path.isdir(cut),"another copy is saving it";os.remove(cut+".part");age(cut)
q.leftovers();assert not [f for f in os.listdir(tmp+"/rec") if os.path.isdir(tmp+"/rec/"+f)] and q.saved
# somebody else's files in the folder are never touched
r.dir=None;os.makedirs(tmp+"/rec/holiday");open(tmp+"/rec/notes.zip","w").write("a");r.leftovers();r.stage=None;g.stage=(2,1);run(40);r.finish();assert os.path.exists(tmp+"/rec/holiday") and os.path.exists(tmp+"/rec/notes.zip")
r.bytes=R.LIMIT+1;k=r.count;run(20);assert r.count==k
t=time.time();r.bytes=0;r.save(D,"x",now);print("one picture costs %.0f ms"%((time.time()-t)*1000))
# many hits at once: pictures, switching off and on, saving
import threading
g.stage=(3,1);r.finish();err=[]
def hammer(f):
    try:
        for _ in range(40):f();time.sleep(.004)
    except Exception as e:err.append(repr(e))
def snap():
    global now
    now+=2;g.level=(g.level or 1)%9+1;r.tick(now)
T_=[threading.Thread(target=hammer,args=(f,)) for f in(snap,r.toggle,r.state,r.leftovers,lambda:T.view(st,g,w))];[t.start() for t in T_];[t.join(60) for t in T_];assert not err and not any(t.is_alive() for t in T_),err
for f in zips():assert zipfile.ZipFile(tmp+"/rec/"+f).testzip() is None if f!="notes.zip" else 1
print("REC OK")
