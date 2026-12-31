import sys,time,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
W.GRACE=0
T.fetch_riot=lambda:{"img":{},"augments":{}};T.CACHE="/tmp/none19.json"
st=T.load_static();ch=st["champions"];random.seed(3)
for size in (3,5,7,8,9):
    hit=tot=none=0;wrong=0;worst=0
    for _ in range(60):
        # boards as people build them: units sharing traits
        team=[random.choice([k for k in ch if ch[k]["cost"]<=4])]
        while len(team)<size:
            tr={t for k in team for t in ch[k]["traits"]}
            team.append(random.choice([k for k in ch if k not in team and ch[k]["cost"]<=5 and tr&set(ch[k]["traits"])]or[k for k in ch if k not in team]))
        panel=Counter(t for k in team for t in ch[k]["traits"])
        t=time.time();sure,maybe=W.solve_board(st,panel);worst=max(worst,time.time()-t)
        if sure is None:none+=1;continue
        assert set(team)<=maybe;wrong+=len(sure-set(team));hit+=len(sure);tot+=size
    print(size,"units: identified %.0f%%"%(100*hit/max(1,tot)),"wrong",wrong,"gave up",none,"slowest %.2fs"%worst)
    assert wrong==0
g=W.Game(st);team=["Lillia","Kennen","Neeko","Kai'Sa"];p=dict(Counter(t for k in team for t in ch[k]["traits"]))
g.see_traits(p);g.see_traits(p);print(g.my_traits,sorted(b["id"] for b in g.board()))
g.add_unit("Zoe");g.my_traits={};g._store(p,0);assert "Zoe" not in {b["id"] for b in g.board()}   # benched
print("SOLVER OK")
