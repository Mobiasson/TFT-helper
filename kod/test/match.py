"""The recorded match of December 25 (7th place): what went wrong then must be right now."""
import sys,json,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from PIL import Image
D="/home/claude/m1/";T.CACHE="/tmp/riot_m1.json";T.fetch_riot=lambda:json.load(open(D+"extra/riot_data.json"))
st=T.load_static();rd=W.Reader(st);F=lambda n:Image.open(f"{D}{n:05}.jpg").convert("RGB")
for n,x in((0,0),(71,-2),(95,1),(107,3),(137,-1),(165,-3),(196,-5),(240,-7)):assert rd.read_streak(F(n))==x,n
for s in(.45,.6):
    i=F(196);i=i.resize((int(i.width*s),int(i.height*s)),Image.LANCZOS);print("streak at",i.size,rd.read_streak(i));assert rd.read_streak(i)==-5
real=time.time;clock=[0];time.time=lambda:clock[0]
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");R=[json.loads(l) for l in open(D+"log.jsonl")];k=0;out={}
SEE=[27,31,32,36,37,41,42,48,50,52,53,62,64,70,91,95,98,100,104,106,117,118,120,125,126,129,132,136,141,144,157,165,170,179,181,182,183,184,196,204,223]
for n in SEE:
    r=R[n];i=F(n)
    if n>=41:g.locked="Jazz Ahri"
    for j in range(5):clock[0]=r["t"]+j*.4;w.step(i,rd,k);k+=1
    clock[0]=r["t"]+2.2;T.view(st,g,w);v=T.view(st,g,w);out[n]=v
    s=[x["do"] for x in v["play"]["steps"]];buys=[x for x in s if x.startswith("Buy") and "XP" not in x]
    print(n,g.stage,g.level,g.gold,g.health,g.streak,sorted(g.team or ()),s)
    assert len(buys)<=1 and len(v["ready"]["buy"] if v["ready"] else ())<=3,s
    globals()[f"t{n}"]=(set(g.team or ()),s)
time.time=real
assert t70[0]=={"Katarina","Renekton","Swain","Ziggs"} and t100[0]=={"Katarina","Renekton","Swain","Yunara","Ziggs"}
assert t106[0]=={"Galio","Katarina","Renekton","Yunara","Ziggs"} and t120[0]=={"Galio","Illaoi","K'Sante","Katarina","Lucian"}
assert t136[0]=={"Galio","Illaoi","K'Sante","Katarina","Lucian","Renekton"}
assert g.emblems==["Juggernaut"] and g.collab=={"Katarina","Yunara","Renekton","Draven","Ahri","Sona"},(g.emblems,g.collab)
# 66 to 73 health: five or more losses left, so a losing streak is no reason to spend the interest
for n in(144,157,165,170):assert not any(x.startswith("Roll down to") and x!="Roll down to 50 gold" for x in globals()[f"t{n}"][1]),n
# 41 health after five and six losses in a row: roll, but not everything
for n in(204,223):assert any(x.startswith("Save for level 8") for x in globals()[f"t{n}"][1]),n    # 27: a 4-cost carry isn't rolled for on level 7, as pros do
json.dump({n:out[n] for n in(144,)},open("/tmp/v141.json","w"));print("MATCH OK")
