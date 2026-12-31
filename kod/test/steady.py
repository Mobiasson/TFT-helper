import sys,time,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];pan=lambda t:dict(Counter(x for k in t for x in ch[k]["traits"]))
random.seed(2)
def run(team,level,noise,buy=()):
    g=W.Game(st);g.level=level;g.names=["A1","B1"];w=W.Watcher(g,"/tmp/x/d");t=1.0;shots=[]
    for b in buy:g.add_unit(b)
    for i in range(80):
        p=pan(team)
        if noise and random.random()<.35:
            k=random.choice(list(p));p[k]=random.choice([p[k]+1,max(1,p[k]-1)]) if random.random()<.6 else p[k]
            if random.random()<.4:p.pop(k)
        for _ in range(2):g.see_traits(p,t,t,lambda:{"me"});t+=1
        if i%9==0:g.owner="A1";g._store(pan(random.sample(list(ch),6)),t);g.owner="me";g.shown=None
        v=T.view(st,g,w);shots.append((v["comps"][0]["name"],[(b["id"],b["carry"],b["tank"],tuple(x["item"] for x in v["units"][b["id"]])) for b in v["board"]]))
    s=shots[5:];ch_=sum(a!=b for a,b in zip(s,s[1:]));order=0
    for a,b in zip(s,s[1:]):
        A=dict((x[0],x[1:]) for x in a[1]);B=dict((x[0],x[1:]) for x in b[1])
        order+=a[0]==b[0] and any(A[k]!=B[k] for k in A if k in B)
        common=[x[0] for x in a[1] if x[0] in B];assert common==[x[0] for x in b[1] if x[0] in A]
    return ch_,order,len({x[0] for x in s}),max(len(x[1]) for x in s)
print("quiet game (changes, item swaps, comps shown, champions):",run(["Kennen","Lillia","Nasus","Jax","Samira"],5,False))
r=run(["Kennen","Lillia","Nasus","Jax","Samira"],5,True);print("misreads every third scan:",r);assert r[1]==0 and r[0]<=8,r
r=run(["Xayah","Wukong","Leona","K'Sante","Janna","Alune","Lee Sin"],7,True,["Lillia","Neeko","Kennen","Lucian","Kai'Sa","Ezreal"]);print("late game with sold champions:",r);assert r[1]==0 and r[3]<=8
print("STEADY OK")
