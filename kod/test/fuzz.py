"""Random game states: advice must be affordable, consistent and complete."""
import sys,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,meta
from coach import coach,XP_NEEDED,LOSS
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];C={c["name"]:c for c in T.rank_comps(st,{},[])}
random.seed(7);bad=Counter();ex={}
def flag(k,*a):bad[k]+=1;ex.setdefault(k,a)
for _ in range(200000):
    n=random.choice(list(C));p=st["plans"][n];rnd=(random.randint(2,6),random.randint(1,7));lv=random.randint(3,min(9,rnd[0]*2+2))
    need=XP_NEEDED.get(lv);xp=(random.randrange(0,need,2),need) if need and random.random()<.9 else None
    g=random.randint(0,90);hp=random.randint(1,100);riv=random.choice([0,0,1,2,3])
    ow={u["id"]:random.choice([1,2,3,5,9]) for u in C[n]["units"] if random.random()<.6}
    r=coach(ch,{**C[n],"rivals":riv},p,ow,list(ow),[],rnd,lv,xp,g,hp);d=[s["do"] for s in r["steps"]];t=" | ".join(d);a=(n,rnd,lv,xp,g,hp,ow,t)
    if not d:flag("empty",*a)
    if "Level to" in t:
        cost=-(-(xp[1]-xp[0])//4)*4 if xp else -(-need//4)*4
        if cost>g:flag("cannot afford level",*a)
        if hp<=LOSS.get(rnd[0],0) and lv>=7 and g-cost<10:flag("levels away last gold",*a)
    for s in d:
        if s.startswith("Roll down to") and g<=int(s.split()[3]):flag("roll without gold",*a)
        if s.startswith("Save to") and int(s.split()[2])<=g:flag("save below current",*a)
        if s.startswith("Roll ") and rnd[0]==2 and "50" not in s:flag("rolls in stage 2",*a)
        if (s.startswith("Save") or s.startswith("Stay")) and rnd[0]>=3 and rnd[1]!=7 and hp<=2*LOSS[rnd[0]] and g>=16 and lv>=5:flag("saves while dying",*a)
        if s.startswith("Save") and g>=60 and rnd[1]!=7:flag("hoards",*a)
        # with three losses left it may roll: in the match of December 26 he saved at 32 health and went out with 24 gold
        # nor does it wait on level 7 in stage 4 with half its health gone: December 26, 7th place, 49 to 31 in one fight
        if s.startswith("Roll") and p["style"].startswith("fast") and lv<8 and hp>(50 if rnd[0]==4 and lv==7 else 3*LOSS.get(rnd[0],0)):flag("fast comp rolls early",*a)
    if any("  " in s["why"] or s["why"].strip().endswith(("  ",",")) for s in r["steps"]):flag("text",*a)
for k,v in bad.items():print(k,v,ex[k])
print("FUZZ OK" if not bad else "FUZZ FAILED")
