"""An offline TFT match without Riot's game: shop odds, a shared pool, gold,
interest, XP, components and health. The real helper gives the advice, a robot
player obeys it. Fights are decided by a referee, a rough model, so places are
only good for comparing versions. What it is for: finding bad or contradictory tips.
  python3 test/sim.py [games] [folder of the version] [referee: new|old]"""
import sys,os,random,math,json,time,traceback
from collections import Counter,defaultdict
N=int(sys.argv[1]) if len(sys.argv)>1 else 40
DIR=os.path.abspath(sys.argv[2]) if len(sys.argv)>2 else "/home/claude"
REF=sys.argv[3] if len(sys.argv)>3 else "new"
SHOW=len(sys.argv)>4
sys.path.insert(0,DIR)
import tft_helper as T,watcher as W,coach,lineup
from itertools import combinations
T.CACHE="/tmp/none_sim.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"]
clock=[1e9];time.time=lambda:clock[0]
XPN={1:2,**coach.XP_NEEDED}
POOL={1:30,2:25,3:18,4:10,5:9}
if REF=="new":
    sys.path.insert(1,"/home/claude")
    import importlib.util as iu
    def mod(n):
        s=iu.spec_from_file_location("ref_"+n,f"/home/claude/{n}.py");m=iu.module_from_spec(s);s.loader.exec_module(m);return m
    P=mod("pros");R=mod("lineup");model=P.builtin(ch,{k:v["name"] for k,v in st["items"].items()});rs={**st,"pros":model}
    power=lambda team,have:R.strength(rs,team,have,{})
else:                                            # version 18's idea of strength
    C={1:1,2:1.35,3:1.8,4:2.9,5:3.8,7:5};S={1:1,2:2.2,3:4.6}
    def power(team,have):
        c=Counter(t for u in team for t in ch[u]["traits"] if t!="Collab");s=sum(C[ch[u]["cost"]]*S[lineup.stars(have[u])] for u in team)
        for t,n in c.items():
            r=max((x for x in st["traits"].get(t,()) if x<=n),default=0);s+=r if r>1 or st["traits"].get(t)==[1] else .3*r
        return s
CURVE={"new":{2:(6,10),3:(12,17),4:(19,26),5:(28,33),6:(35,39),7:(41,44),8:(45,47)},"old":{2:(6,11),3:(12,18),4:(20,28),5:(30,36),6:(39,43),7:(45,48),8:(49,51)}}[REF]
PLACE=[((4,3),8),((4,6),7),((5,2),6),((5,5),5),((5,7),4),((6,2),3),((6,5),2)]
bugs=defaultdict(list)
def play(seed):
    rnd=random.Random(seed);g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.status,w.reading="Reading TFT",True;g.owner="me"
    pool={u:POOL[c["cost"]] for u,c in ch.items() if c["cost"] in POOL and not c["unlock"]}
    have,field,comps=Counter(),set(),Counter();gold,level,xp,hp,streak=0,1,0,100,0;held=defaultdict(list);spent=Counter();used=set();log=[]
    def shop():
        out=[]
        for _ in range(5):
            cost=rnd.choices([1,2,3,4,5],W.ODDS[min(level,10)])[0];c=[(u,n) for u,n in pool.items() if ch[u]["cost"]==cost and n>0]
            out.append(rnd.choices([u for u,_ in c],[n for _,n in c])[0] if c else None)
        return out
    def gain(n):
        nonlocal xp,level
        xp+=n
        while level<10 and XPN.get(level) and xp>=XPN[level]:xp-=XPN[level];level+=1
    def push(r,sh):
        g.stage,g.level,g.gold,g.health,g.xp=r,level,gold,hp,(xp,XPN.get(level) or 99);g.shop=list(sh);g.streak=streak
        for u in list(g.units):
            if u not in have:g.units.pop(u);g.misses.pop(u,None)
        for u,n in have.items():
            e=g.units.setdefault(u,{"count":1,"items":[],"carry":None,"role":None,"manual":False});e["count"]=n;e["items"]=list(held[u]);g.misses[u]=0 if u in field else 4
        g.components=Counter(comps);g.auto_bench=True;g.team=set(field);g.my_traits=dict(Counter(t for u in field for t in ch[u]["traits"]))
        clock[0]+=2;T.view(st,g,w);clock[0]+=2;return T.view(st,g,w)
    rounds=[(1,x) for x in(2,3,4)]+[(s,r) for s in range(2,9) for r in range(1,8)]
    for r in rounds:
        s,k=r
        # opponents take copies as the game goes on
        if s>=2 and k in(1,4):
            for u in pool:
                if rnd.random()<.25:pool[u]=max(0,pool[u]-rnd.randint(0,2))
        base={(1,2):2,(1,3):2,(1,4):3,(2,1):4}.get(r,5);a=abs(streak);gold+=base+min(5,gold//10)+(0 if a<2 else 1 if a<5 else 2 if a==5 else 3)
        if r!=(1,2):gain(2)
        if s==1 or k==7 or k==4:
            for _ in range(1 if k==4 else 3 if k==7 else 1):comps[rnd.choice("BWRTVNGL")]+=1
        if s==1:                                 # loot: a champion and a little gold
            u=rnd.choice([u for u in pool if ch[u]["cost"]==1]);have[u]+=1;pool[u]-=1;gold+=rnd.randint(1,3)
        elif k==7:gold+=rnd.randint(4,9)
        sh=shop();seen=Counter();acts=0
        while True:
            acts+=1
            if acts>90:bugs["endless loop of tips"].append((seed,r,[x["do"] for x in v["play"]["steps"]]));break
            v=push(r,sh);p=[x["do"] for x in v["play"]["steps"]];rd=v["ready"];did=None
            if len(p)!=len(set(p)):bugs["same tip twice"].append((seed,r,p))
            if len([x for x in p if x.startswith(("Save","Stay","Roll","Level","Buy XP"))])>1:bugs["two gold plans at once"].append((seed,r,p))
            buys=[(b["id"],b["n"]) for b in rd["buy"]] if rd else []
            if not rd:                                                     # first champions: from the text
                buys=[(u,1) for u in sh if u and any(x.startswith("Buy ") and u in x for x in p)] or ([(max((u for u in sh if u and ch[u]["cost"]<=gold),key=lambda u:ch[u]["cost"],default=None),1)] if not have else [])
            for u,n in buys:
                for _ in range(n):
                    if u and u in sh and gold>=ch[u]["cost"]:
                        gold-=ch[u]["cost"];sh[sh.index(u)]=None;have[u]+=1;pool[u]=max(0,pool.get(u,0)-1);spent[u]+=ch[u]["cost"];did="buy"
                    elif u in sh:bugs["told to buy without the gold"].append((seed,r,u,gold,p))
            if did:
                bench=[u for u in have if u not in field]
                if len(bench)>8:                                           # sell what helps least
                    keep=set(rd["team"]) if rd else set();goal={x["id"] for x in v["comps"][0]["units"]}
                    x=min((u for u in bench if u not in keep and not held[u]),key=lambda u:(u in goal,have[u],ch[u]["cost"]),default=None)
                    if x:gold+=ch[x]["cost"]*have[x];pool[x]+=have[x];del have[x]
                continue
            if rd and rd["exact"] and set(rd["team"])!=field and len(rd["team"])<=level:
                key=tuple(sorted(rd["team"]));seen[key]+=1
                if seen[key]>2:bugs["swaps back and forth"].append((seed,r,sorted(field),rd["team"]));break
                field=set(rd["team"]);used|=field;log.append((r,"field"));continue
            if len(field)<min(level,len(have)):
                if s>1:bugs["free spot, but nobody told to go in"].append((seed,r,level,sorted(field),sorted(have),p))
                field|=set(sorted((u for u in have if u not in field),key=lambda u:-ch[u]["cost"])[:level-len(field)]);continue
            done=False
            for x in v["plan"]:
                a1,b1=x["item"]
                if x["unit"] in have and len(held[x["unit"]])<3 and (comps[a1]>=1 and comps[b1]>=1 if a1!=b1 else comps[a1]>=2):
                    comps[a1]-=1;comps[b1]-=1;held[x["unit"]].append(x["item"]);done=True;break
            if done:continue
            lvl=next((x for x in p if x.startswith("Level to")),None);xpb=any(x.startswith("Buy XP") for x in p)
            if (lvl and level<int(lvl.split()[-1].split()[0]) or xpb) and level<10:
                if gold>=4 and (lvl or gold-4>=50):gold-=4;gain(4);continue
                if lvl:bugs["told to level without the gold"].append((seed,r,level,gold,p))
                break
            roll=next((x for x in p if x.startswith(("Roll down","Roll all"))),None)
            if roll:
                stop=0 if "all" in roll else int(roll.split()[-2])
                if gold-2>=stop:gold-=2;sh=shop();spent["_roll"]+=2;continue
            break
        if gold>=70:bugs["70+ gold unspent"].append((seed,r,level,gold,hp,p))
        if SHOW:print(r,"L",level,gold,"g",hp,"hp",streak,v["comps"][0]["name"],"|",", ".join(f"{u}{have[u]}" for u in sorted(field)),"| %.1f"%(power(field,have) if field else 0),"|"," > ".join(p))
        if s>=2 and k not in(4,7) and field:
            lo,hi=CURVE[s];enemy=rnd.gauss(lo+(hi-lo)*(k-1)/6,3.5+.4*s);nit=sum(len(held[u]) for u in field);mine=power(field,have)+.8*(nit-min(9,1.5*(s-1)+.3*k))
            log.append((r,mine-lo-(hi-lo)*(k-1)/6))
            if rnd.random()<1/(1+math.exp(-(mine-enemy)/2.5)):streak=max(1,streak+1)
            else:streak=min(-1,streak-1);hp-={2:5,3:10}.get(s) or coach.LOSS.get(min(s,7),10)
            if hp<=0:break
    place=next((p for at,p in PLACE if r<=at),1) if hp<=0 else 1
    waste=sum(n for u,n in spent.items() if u!="_roll" and u not in used)
    return place,r,waste/max(1,sum(spent.values())),v["comps"][0]["name"],[x for x in log if x[1]!="field"],level,sum(1 for x in log if x[1]=="field")
if __name__=="__main__":
    res=[];real=time.perf_counter()
    for i in (range(N) if not SHOW else [int(sys.argv[4])]):
        try:res.append(play(i))
        except Exception as e:bugs["crash "+repr(e)[:120]].append((i,traceback.format_exc()[-700:]))
    av=lambda x:sum(x)/max(1,len(x))
    print(f"{DIR} referee {REF}: {len(res)} games, average place {av([r[0] for r in res]):.2f}, top 4 {100*av([r[0]<=4 for r in res]):.0f}%, gold on champions never played {100*av([r[2] for r in res]):.0f}%, swaps a game {av([r[6] for r in res]):.0f}, {(time.perf_counter()-real)/N:.1f}s a game")
    d=defaultdict(list)
    for r in res:
        for (s,k),x in r[4]:d[s].append(x)
    print("  strength against the lobby per stage:",{s:round(av(x),1) for s,x in sorted(d.items())});print("  comps:",Counter(r[3] for r in res).most_common(9))
    for b,x in sorted(bugs.items(),key=lambda q:-len(q[1])):print(f"  !! {b}: {len(x)}x, e.g. {str(x[0])[:420]}")
    from collections import Counter as _C
    pl={"Jazz Ahri":4.03,"Swiftstriker Kayle":3.97,"Qiyana Reroll":3.38,"Jax Reroll":3.55,"Rock Aurora":3.82,"Juggernaut Vayne":3.67,"Draven Reroll":3.29,"Jazz Jinx":4.19,"Heartsteel Aphelios":4.05,"Heartsteel Yone":4.7,"Ionic Spark Jinx":3.83,"Classical Jhin":4.23,"Senna Reroll":3.82,"Ashe Reroll":4.18,"Gu Feng Xayah":3.84,"Zeri Mundo":3.57,"Renegade Graves":4.07,"Vladimir Zeri":4.14,"Malzahar Reroll":3.83,"Bard Reroll":3.79,"Viego Slayer Reroll":3.52,"Hyperpop Reroll":4.38,"K/DA Reroll":5,"Encore Ezreal Reroll":4.2,"Juggernaut Gnar Reroll":5.67,"Draven Viego Reroll":5}
    print("  what pros average with the comps it headed for: %.2f"%av([pl.get(r[3],4.6) for r in res]))
