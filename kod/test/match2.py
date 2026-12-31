"""The recorded match of December 25, 22:39 (5th place): boards checked against the pictures, and the advice."""
import sys,json,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from PIL import Image
D="/home/claude/m2/";T.CACHE="/tmp/riot_m2.json";T.fetch_riot=lambda:json.load(open(D+"extra/riot_data.json"))
st=T.load_static();rd=W.Reader(st);clock=[0];real=time.time;slow=0
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");R=[json.loads(l) for l in open(D+"log.jsonl")];k=0;out={}
for r in R[5:290:2]+R[290:348:4]:
    n=r["n"];i=Image.open(f"{D}{n:05}.jpg").convert("RGB")
    if n>=51:g.locked="Draven Reroll"
    time.time=lambda:clock[0]
    for j in range(5):clock[0]=r["t"]+j*.4;w.step(i,rd,k);k+=1
    clock[0]=r["t"]+2.2;g.components=dict(r["view"]["components"]);t0=time.perf_counter();T.view(st,g,w);v=T.view(st,g,w);slow=max(slow,time.perf_counter()-t0);time.time=real
    s=[x["do"] for x in v["play"]["steps"]];out[n]=(g.stage,g.level,g.gold,g.health,g.streak,g.owner,sorted(g.team or ()),s)
    print(n,*out[n],flush=True)
    assert "Thresh" not in str(s) or n<54,(n,s)
B=lambda n:set(out[n][6])
assert B(99)=={"Draven","Kai'Sa","Katarina","Kayn","Sett"},B(99)
assert B(161)=={"Braum","Draven","Illaoi","Kai'Sa","Kayn","Sett"},B(161)
assert "Varus" not in B(93),B(93)
own=[n for n in out if out[n][5]=="me" and out[n][0] and out[n][0]>=(2,1)]
print("board known in",sum(bool(out[n][6]) for n in own),"of",len(own),"| slowest view %.2fs"%slow)
# 46 health after three losses, four left: roll for a likely 2-star, but keep 20 gold
assert any("Roll down to 20" in x for x in out[239][7]) and any(x.startswith("Build") for x in out[239][7]),out[239]
print("MATCH2 OK")
