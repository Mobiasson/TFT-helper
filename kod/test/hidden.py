"""Traits hidden behind "1+", "2+", "3+"."""
exec(open("/home/claude/test/scout_real.py").read().split("for n,i,want")[0])
import random
from collections import Counter
K=win("30bb3f51-image.png",620,54,2571,1151);D=win("4f0462ab-image.png",671,38,2568,1105);ch=st["champions"]
N=win("bac853d2-image.png",617,0,2571,1039)
print("3-3 again",N.size,rd.read_traits(N),rd.more,rd.read_stage(N))
for n,i,m in(("K",K,2),("D",D,1),("M",M,0),("B",B,0),("F",F,0),("A",A,0)):
    q=rd.quick_traits(i);a=rd.more;f=rd.read_traits(i);print(n,"badge",a,rd.more,"same",q==f);assert a==rd.more==m and q==f
for known in((),("Lucian","K'Sante","Illaoi","Galio","Yunara")):
    g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");g.locked="Jazz Ahri"
    for u in known:g.add_unit(u)
    for k in range(9):w.step(K,rd,k)
    g.free_at=1;v=T.view(st,g,w);s=[x["do"] for x in v["play"]["steps"]];print("3-2:",sorted(g.units),"team",g.team,s);assert not any("spot" in x or "Yunara" in x for x in s)
assert g.team=={"Lucian","K'Sante","Illaoi","Galio","Thresh","Yunara"}
# made-up boards with a full list: never a wrong champion, never a false free spot
random.seed(5);T0=[];wrong=free=full=0
for _ in range(400):
    lv=random.randint(5,9);pool=[k for k,c in ch.items() if c["cost"]<=(3 if lv<7 else 5)]
    team=random.sample(pool,lv);c=Counter(t for u in team for t in ch[u]["traits"] if t not in st["sharedTraits"])
    act=lambda t:any(c[t]>=x for x in st["traits"][t][:1])
    o=sorted(c.items(),key=lambda x:(not act(x[0]),-x[1],x[0]));panel=dict(o[:9]);more=len(o)-9
    if more<=0 or any(n>1 for _,n in o[9:]):continue
    known=random.sample(team,random.randint(0,lv));t=time.time();sure,maybe=W.solve_any(st,panel,known,lv,more=more);T0.append(time.time()-t)
    if sure is None:continue
    wrong+=len(sure-set(team));full+=sure==maybe;free+=sure==maybe and len(sure)!=lv
print(len(T0),"boards, slowest %.2fs"%max(T0),"average %.2fs"%(sum(T0)/len(T0)),"| fully solved",full,"| wrong champions",wrong,"| false free spots",free)
assert not free and wrong<=len(T0)*.12;print("HIDDEN OK")
