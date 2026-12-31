import sys;sys.path.insert(0,"/home/claude/test")
from icons_t import *
import watcher as W,tft_helper as T
from PIL import Image
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();rd=W.Reader(st);rd.icons=ic
u=Image.open("/mnt/user-data/uploads/5ae2f8e7-image.png").convert("RGB");k=u.width/2576
u=u.crop((int(466*k),int(38*k),int(2569*k),int(1221*k)))
if __name__=="__main__":
    print(u.size);a=np.asarray(u)[:,:,::-1]
    print("traits",rd.read_traits(u));print("shop",rd.read_shop(u));print("stage",rd.read_stage(u));print("players",rd.read_players(u),rd.health)
    print("names",rd.read_board_names(u));print("bench",ic.bench(a));print("equipped",ic.equipped(a))
    h,w=a.shape[:2]
    for q in range(3):
        y0=int((I.SLOT[2]+q*I.SLOT_STEP)*h);cv2.imwrite(f"/tmp/s{q}.png",cv2.resize(a[y0-6:int(y0+(I.SLOT[3]-I.SLOT[2])*h)+6,0:int(I.SLOT[1]*w)+10],None,fx=4,fy=4))
    cv2.imwrite("/tmp/slots.png",np.vstack([cv2.resize(cv2.imread(f"/tmp/s{q}.png"),(320,280)) for q in range(3)]))
    from collections import Counter
    WANT={'Indie':1,'Hyperpop':4,'Frontman':2,'Hitmaker':2,'Ionic Spark':2,'Arcanist':1,'Choreographer':1,'Swiftstriker':1}
    for W_ in(2561,1856,1300):
        j=u.resize((W_,W_*u.height//u.width),Image.LANCZOS);g=W.Game(st);x=W.Watcher(g,"/tmp/x/debug");rd.shop_row=None;q=0;t=time.time()
        for _ in range(16):
            if not x.step(j,rd,q):q+=1
        v=T.view(st,g,x);nm=lambda l:[st["items"][i]["name"] for i in l]
        print("==",W_,"%.1fs/scan"%((time.time()-t)/16),"traits ok:",g.my_traits==WANT,"names:",g.names,"bench",g.components)
        print("  board",sorted(g.units));print("  items",{k:nm(z["items"]) for k,z in g.units.items() if z["items"]})
        print("  goal",v["comps"][0]["name"],v["comps"][0]["have"],"|",[(s["do"],s["why"]) for s in v["play"]["steps"]])
        assert g.my_traits==WANT,g.my_traits
        assert not g.names and v["comps"][0]["name"]=="Hyperpop Reroll" and sorted(g.units["Kobuko"]["items"])==["TG","VN"]
    print("LIVE OK")
