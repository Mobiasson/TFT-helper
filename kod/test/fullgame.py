"""Follow the coach's advice through whole games and look for nonsense."""
import sys,random,re;sys.path.insert(0,"/home/claude")
import tft_helper as T
from coach import coach,XP_NEEDED,after,CURVES
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];C={c["name"]:c for c in T.rank_comps(st,{},[])}
def play(name,hp_loss,show=False,seed=1):
    random.seed(seed);rnd,lvl,xp,gold,hp=(1,2),1,0,2,100;owned={};log=[];reached={}
    pool=[u["id"] for u in C[name]["units"] if ch[u["id"]]["cost"]<=5]
    while rnd<=(6,3) and hp>0:
        if rnd==(2,1):lvl,xp=3,0             # the free XP of stage 1
        shop=random.sample([k for k in ch if ch[k]["cost"]<=max(1,min(5,lvl-1))],5)
        did=[]
        for turn in range(12):
            r=coach(ch,C[name],st["plans"][name],owned,list(owned),shop,rnd,lvl,(xp,XP_NEEDED.get(lvl,999)) if lvl>=2 else None,gold,hp,take={"component":"Tear","item":"i","unit":"u"})
            texts=[s["do"] for s in r["steps"]]
            assert len(texts)<=4 and texts,(name,rnd,texts)
            assert all(s["do"].strip() and "None" not in s["do"]+s["why"] and "undefined" not in s["why"] for s in r["steps"]),r["steps"]
            t=next((x for x in texts if re.match("Buy (?!XP)|Level|Roll|Buy XP|Save|Stay|Don't|Keep",x)),None)
            did.append(t)
            assert not(hp<=2*{3:10,4:12,5:14,6:17}.get(rnd[0],0) and lvl>=5 and gold>=16 and rnd[1]!=7 and t and (t.startswith("Save to") or t.startswith("Stay"))),(name,rnd,hp,texts)
            if t is None:break
            if t.startswith("Buy XP"):gold-=4;xp+=4
            elif t.startswith("Buy "):
                for s in list(shop):
                    if s and s in t and ch[s]["cost"]<=gold:owned[s]=owned.get(s,0)+1;gold-=ch[s]["cost"];shop[shop.index(s)]=None
            elif t.startswith("Level to"):
                need=XP_NEEDED[lvl]-xp;n=-(-need//4)*4;assert gold>=n,(t,gold,n);gold-=n;xp+=n
            elif t.startswith("Roll down to") or t.startswith("Roll all") or t.startswith("Roll for"):
                stop=0 if "all" in t else 10 if " for " in t else int(t.split()[3]);assert gold>stop,(t,gold)
                while gold-2>=stop:
                    gold-=2
                    if random.random()<.25:u=random.choice(pool);owned[u]=owned.get(u,0)+1;gold-=min(gold,ch[u]["cost"])
                break
            else:break
            while lvl in XP_NEEDED and xp>=XP_NEEDED[lvl]:xp-=XP_NEEDED[lvl];lvl+=1
            assert gold>=0
        reached.setdefault(lvl,rnd)
        log.append((f"{rnd[0]}-{rnd[1]}",lvl,gold,hp,[d for d in did if d]))
        gold+=min(gold//10,5)+(6 if rnd>=(2,1) else 3);xp+=2 if rnd>=(2,1) or lvl<3 else 0
        while lvl in XP_NEEDED and xp>=XP_NEEDED[lvl]:xp-=XP_NEEDED[lvl];lvl+=1
        if rnd[0]>=2:hp-=random.choice(hp_loss)
        lvl=max(lvl,1);rnd=after(rnd)
    if show:
        print("==",name)
        for l in log:print("  %-4s L%d %3dg %3dhp  %s"%(l[0],l[1],l[2],l[3]," > ".join(l[4])))
    return reached,log
play("Jax Reroll",[0,0,4,8],True);play("Classical Jhin",[0,3,5],True)
print("\nround each level was reached:")
for n in C:
    rs=[play(n,[0,2,5,9],seed=s)[0] for s in range(6)]
    print("  %-22s"%n,st["plans"][n]["style"],{l:"%d-%d"%sorted(r.get(l,(9,9)) for r in rs)[3] for l in(5,6,7,8,9)})
