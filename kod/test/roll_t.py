"""Rolling after losses: a losing streak alone must not spend the interest."""
import sys,random;sys.path.insert(0,"/home/claude")
import tft_helper as T
from coach import coach,LOSS
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"];C={c["name"]:c for c in T.rank_comps(st,{},[])}
def go(comp,rnd,lvl,gold,hp,streak,owned):
    return [x["do"] for x in coach(ch,C[comp],st["plans"][comp],owned,list(owned),[],rnd,lvl,(0,99),gold,hp,streak=streak)["steps"]]
roll=lambda s:next((x for x in s if x.startswith("Roll")),None)
random.seed(5);n=0
for _ in range(6000):
    comp=random.choice(list(st["plans"]));c=C[comp];rnd=random.choice([(a,b) for a in (3,4,5) for b in (1,2,3,5,6,7)])
    lvl,gold=random.randint(5,9),random.randint(0,75);hp=random.randint(51,100)
    if hp<=3*LOSS[rnd[0]]:continue
    own={u["id"]:random.choice((1,2,3,4)) for u in random.sample(c["units"],min(len(c["units"]),5))}
    a,b=go(comp,rnd,lvl,gold,hp,0,own),go(comp,rnd,lvl,gold,hp,-random.randint(2,3),own);n+=1
    assert roll(a)==roll(b),(comp,rnd,lvl,gold,hp,own,a,b)      # a level may be bought, nothing rolled
    x=roll(a);assert not x or x in("Roll down to 30 gold","Roll down to 50 gold"),(comp,rnd,lvl,gold,hp,a)
    w=roll(go(comp,rnd,8,gold,hp,4,own));assert not w or lvl<8 or "50" in w or "30" in w,w
print(n,"healthy states")
# close to the end it still rolls
o={"Draven":2,"Kai'Sa":2,"Illaoi":2}
assert roll(go("Draven Reroll",(4,3),7,50,24,-5,o))=="Roll down to 10 gold"
assert roll(go("Draven Reroll",(5,3),7,50,14,-3,o))=="Roll all your gold"
print("ROLL OK")
