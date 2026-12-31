"""Purchases right after a reroll, at the speed of version 25's reader."""
import sys,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();C=st['champions']
clock=[1e9];W.time=type('t',(),{'time':staticmethod(lambda:clock[0]),'sleep':time.sleep})
by={c:[k for k in C if C[k]['cost']==c] for c in range(1,6)}
def play(events,gold=50,lag=(.3,.35),free=False,seats=None):
    """events: (t,'roll',cards) (t,'buy',slot) (t,'cover',slot,end) (t,'xp'). lag: when gold and shop are read."""
    g=W.Game(st);shop=[by[1][0],by[2][0],by[3][0],by[1][1],by[2][1]];truth=W.Counter();t=0;G=[(-99,gold)];S=[(-99,tuple(shop))];cov=[]
    for e in sorted(events,key=lambda e:e[0]):
        if e[1]=='roll':shop=list(e[2]);gold-=0 if free else 2
        if e[1]=='buy':truth[shop[e[2]]]+=1;gold-=C[shop[e[2]]]['cost'];shop[e[2]]=None
        if e[1]=='cover':cov.append((e[0],e[3],e[2]))
        G.append((e[0],gold));S.append((e[0],tuple(shop)))
    at=lambda L,x:[v for q,v in L if q<=x][-1]
    while t<events[-1][0]+9:
        clock[0]=1e9+t;x=t-3
        gg=at(G,x-lag[0]);s=list(at(S,x-lag[1]))
        for a,b,i in cov:
            if a<=x-lag[1]<b:s[i]=None
        g.see_stage((4,2),7,(4,60),gg);g.see_shop(s);t+=.1
    got=W.Counter({k:u['count'] for k,u in g.units.items()});return got==truth,dict(got),dict(truth)
A=[by[3][1],by[1][2],by[4][0],by[2][2],by[1][3]];B=[by[2][3],by[4][1],by[1][4],by[3][2],by[3][3]];D=[by[1][5],by[2][4],by[3][4],by[4][2],by[2][5]]
tests={'buy, no reroll':[(2,'buy',2)],'buy 1.0 s after reroll':[(2,'roll',A),(3,'buy',2)],'buy 2.5 s after':[(2,'roll',A),(4.5,'buy',3)],
'two rerolls then buy':[(2,'roll',A),(3.2,'roll',B),(4.4,'buy',1)],'roll buy roll buy':[(2,'roll',A),(3.2,'buy',0),(4.4,'roll',B),(5.6,'buy',4)],
'buy then roll at once':[(2,'buy',1),(2.7,'roll',A)],'roll, buy two':[(2,'roll',A),(3.2,'buy',0),(3.9,'buy',3)],
'three rolls, buy each':[(2,'roll',A),(3,'buy',2),(4,'roll',B),(5,'buy',0),(6,'roll',D),(7,'buy',3)],
'COVER 2-cost during reroll':[(2,'cover',1,4),(2.5,'roll',A)],'COVER after reroll':[(2,'roll',A),(2.9,'cover',3,5)],'COVER, two rerolls':[(2,'roll',A),(2.8,'cover',3,3.6),(3.6,'roll',B),(4.4,'cover',0,6)],
'COVER while buying another':[(2,'roll',A),(3,'cover',1,6),(3.6,'buy',0)],'COVER same cost, buy other':[(2,'cover',0,3),(2.9,'cover',0,6),(4,'buy',3)]}
# lag: the gold is read before the cards, a little after them, or both at once
for n,e in tests.items():
    for lag in ((.3,.3),(.3,.35),(.7,.35)):
        ok,got,tr=play(e,lag=lag);more={k:v for k,v in got.items() if v>tr.get(k,0)}
        assert not more,(n,lag,"never bought",more)
        assert ok or n.startswith("COVER same"),(n,lag,got,tr)
assert play([(2,'roll',A),(4,'buy',2)],free=True)[0]
print("PURCHASES OK")
# A name on the bench that I never counted as bought: soon believed when he was just for sale
def wait(k,left=False,more=()):
    g=W.Game(st);g.stage,g.level=(3,2),5;own=by[1][6];g.add_unit(own);clock[0]=1e9
    for s in ([k,*by[2][5:9]],*more):
        for _ in range(2):g.see_shop(list(s));clock[0]+=1
    if left:
        for _ in range(2):g.see_shop([None,*by[2][5:9]]);clock[0]+=1
    g.got.clear();t0=clock[0]
    while clock[0]<t0+20:
        bars=[{"name":n,"stars":1,"seat":i,"isnt":set(),"far":.5} for i,n in enumerate((own,NEW))]
        if g._odd(bars,clock[0])[1]["name"]:return clock[0]-t0
        clock[0]+=.5
NEW=by[4][5]
assert wait(NEW)<=2.5 and wait(NEW,True)<=2.5,(wait(NEW),wait(NEW,True))
assert wait(by[4][6])>=11                                                   # never for sale
assert wait(NEW,more=(by[3][:5],by[3][5:10],by[4][:5]))>=11                 # three shops ago
print("NAMES OK")
