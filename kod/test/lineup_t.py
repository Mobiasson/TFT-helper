"""Does the board formula agree with the pros? Take each of Sologesang's boards,
mix in champions a player could also own, and see if it finds his board back."""
import sys,random,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,lineup as L
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();ch=st["champions"]
B=[(n,lv,b) for n,x in st["boards"].items() for lv,vs in x.items() for b in vs if len(b)==lv and lv>=4]
def run(seed=1,extra=4):
    random.seed(seed);hit=tot=perfect=0;slow=0
    for n,lv,b in B:
        costs=[ch[u]["cost"] for u in b];pool=[u for u in ch if u not in b and min(costs)<=ch[u]["cost"]<=sorted(costs)[-2]]
        more=random.sample(pool,min(extra,len(pool)));t=time.time();team,_=L.best(st,{u:1 for u in b+more},lv,{});slow=max(slow,time.time()-t)
        hit+=len(team&set(b));tot+=lv;perfect+=team==set(b)
    return hit/tot,perfect/len(B),slow
if __name__=="__main__":
    base=sum(lv/(lv+4) for _,lv,_ in B)/len(B)
    for tr in(.3,.45,.62,.8,1.0,1.3):
        for fr in(.5,1.5,2.5):
            L.TRAIT,L.FRONT=(tr,tr*1.4,tr*1.9),fr;r=[run(s) for s in range(3)];print(tr,fr,"champions right %.0f%%  whole board %.0f%%  slowest %.2fs"%(100*sum(x[0] for x in r)/3,100*sum(x[1] for x in r)/3,max(x[2] for x in r)))
    print("by chance %.0f%%"%(100*base),len(B),"boards")
