"""The learning from pro games: right numbers from known games, and safe with bad data."""
import sys,random,json,os,tempfile,time,math;sys.path.insert(0,"/home/claude")
import tft_helper as T,pros as P,lineup as L
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];items={k:v["name"] for k,v in st["items"].items()};m=st["pros"]
assert P.usable(m) and set(m["builds"])<=set(ch) and all(len(b)==3 for b in m["builds"].values())
bad=[x for p in m["lift"] for x in p.split("|") if x not in ch];assert not bad,set(bad)
assert set(m["results"])=={c["name"] for c in st["meta"]}
v={c["name"]:P.value(m,c["name"],c["value"]) for c in st["meta"]}
print("best first:",[f"{n} {x[0]:.1f}" for n,x in sorted(v.items(),key=lambda k:-k[1][0])][:26])
assert v["Draven Reroll"][0]>v["Jazz Ahri"][0]+.8 and P.rates(m,"Illaoi Reroll")["win"] is None
# made-up games in the site's own format
random.seed(3);api=lambda u:"DA_"+T.meta.plain(u).title()+"19";names=list(ch)
look={"units":[{"name":"Akali" if u.startswith("Akali") else u,"apiName":("DA_AkaliKDA19" if u=="Akali (K/DA)" else "DA_Akali_TrueDamage19" if u.startswith("Akali") else api(u))} for u in names],
 "items":[{"name":n,"apiName":"DA_"+T.meta.plain(n)} for n in items.values()]}
of={u:x["apiName"] for u,x in zip(names,look["units"])}
def prof(n):
    ms=[]
    for i in range(n):
        c=random.choice(st["meta"][:8]);us=c["units"][:8]
        ms.append({"queue_id":1100,"riot_match_id":f"X{random.random()}","placement":random.randint(1,4) if c["name"]=="Draven Reroll" else random.randint(3,8),"patch":"19.2" if i%3 else "19.1",
         "summary":{"units":[{"character_id":of[u],"tier":2,"itemNames":["DA_"+T.meta.plain(items[k]) for k in (c["builds"].get(u) or [])]} for u in us]+[{"character_id":"DA_Unknown19","tier":1}]}})
    return {"matches":ms+[{"queue_id":1090,"placement":1,"summary":{"units":[]}},{}]}
games=[[p,*g] for p in range(30) for g in P.compact(prof(80))]
t=time.time();new=P.learn(games+games[:500],look,ch,items,st["meta"]);print("learned",new["games"],"games in %.2fs"%(time.time()-t),{k:x for k,x in new["results"].items()})
assert new["games"]==2400 and new["players"]==30 and P.usable(new)
assert new["results"]["Draven Reroll"][1]<3<new["results"]["Jazz Ahri"][1]
assert new["lift"]["Braum|Draven"]>1>new["lift"]["Ahri|Draven"] and new["builds"]["Jax"] and set(new["builds"]["Jax"])==set(next(c for c in st["meta"] if c["name"]=="Jax Reroll")["builds"]["Jax"])
assert P.learn(games[:300],look,ch,items,st["meta"]) is None and P.learn([],{}, ch,items,st["meta"]) is None
# the background refresh: works, fails safely, asks the window
d=tempfile.mkdtemp();pl=[{"aliases":[{"region":"euw1","riot_id":f"Pl/ay #{i}#A&B"},{"region":"LOLTMNT01","riot_id":"x#y"}]} for i in range(30)];urls=[]
def fake(u):
    urls.append(u);return {"data":pl} if u.endswith("pro_players") else look if "lookups" in u else prof(80)
P.PAUSE=0;P.get=fake;ln=P.Learner(st,d,19);assert not ln.fresh();ln.run()
assert st["pros"]["live"] and ln.fresh() and len(urls)==32 and "Pl%2Fay%20%230/A%26B?" in urls[1],urls[1]
urls.clear();ln.run();assert not urls
s2=T.load_static();P.Learner(s2,d,19);assert s2["pros"]["live"];s3=T.load_static();P.Learner(s3,d,20);assert not s3["pros"]["live"]
open(d+"/pros.json","w").write("{broken");s4=T.load_static();l4=P.Learner(s4,d,19);assert not s4["pros"]["live"]
def deny(u):raise OSError("403")
P.get=deny;l4.run();assert l4.wants_window and not s4["pros"]["live"]
for p in range(30):l4.receive({"player":p,"games":P.compact(prof(80))})
l4.receive({"lookup":look});assert s4["pros"]["live"] and not l4.wants_window
l4.receive({"player":1,"games":[]});print("PROS OK")
