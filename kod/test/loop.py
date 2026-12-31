"""The real two loops, fed with screenshots: how fast is a change on screen?"""
import sys,time,threading;sys.path.insert(0,"/home/claude")
exec(open("/home/claude/test/scout_real.py").read().split("for n,i,want")[0])
D=win("4f0462ab-image.png",671,38,2568,1105);feed=[D]
for x in(A,B):                                   # same round everywhere, or it is a new game
    bar=D.crop((int(D.width/2-.2*D.height),0,int(D.width/2+.2*D.height),int(.036*D.height))).resize((int(.4*x.height),int(.036*x.height)))
    x.paste(bar,(int(x.width/2-.2*x.height),0))
class Win:
    def __init__(s,w):pass
    def grab(s):return feed[0].copy()
    def front(s):return True
W.Window=Win;W.download=lambda *a:{};W.Icons=lambda i:type("I",(),{"ready":False,"keys":[]})()
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");threading.Thread(target=w._scan,daemon=True).start()
def until(f,m=20):
    t=time.time()
    while time.time()-t<m:
        with g.lock:
            if f():return time.time()-t
        time.sleep(.005)
    raise SystemExit(("TIMEOUT",w.status,g.owner,g.names,g.my_traits,g.units.keys()))
print("start %.1fs"%until(lambda:len(g.names)==7 and g.stage==(3,3) and "Senna" in g.units,60))
time.sleep(2);R=[]
for _ in range(4):
    feed[0]=A;a=until(lambda:g.owner=="Grifty");b=until(lambda:g.opponents.get("Grifty",{}).get("traits"))
    print("Grifty: name %.2fs, traits %.2fs"%(a,a+b));R.append(a+b);time.sleep(.6);g.opponents.pop("Grifty",0)
    feed[0]=B;a=until(lambda:g.owner=="Blackstar950707");b=until(lambda:g.opponents.get("Blackstar950707",{}).get("traits"))
    print("Blackstar: name %.2fs, traits %.2fs"%(a,a+b));R.append(a+b);time.sleep(.6);g.opponents.pop("Blackstar950707",0)
    feed[0]=D;a=until(lambda:g.owner=="me");print("home %.2fs"%a);time.sleep(.5)
    assert "Annie" not in g.units and g.my_traits.get("True Damage")==3,(g.units.keys(),g.my_traits)
print("worst %.2fs"%max(R),w.status);assert max(R)<2.5 and len(g.names)==7
print("LOOP OK",flush=True)
import os;os._exit(0)
