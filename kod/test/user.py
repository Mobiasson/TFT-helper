import sys,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from PIL import Image
T.fetch_riot=lambda:{"img":{},"augments":{}};T.CACHE="/tmp/none19.json"
st=T.load_static();rd=W.Reader(st)
im=Image.open("/mnt/user-data/uploads/229e971f-image.png").convert("RGB");k=im.width/2576;print(im.size)
im=im.crop((int(775*k),int(24*k),int(2569*k),int(1032*k)))
WANT={"Bodyguard":4,"Classical":2,"K/DA":2,"EDM":1,"Renegade":1,"Swiftstriker":1,"Trickshot":1,"Collab":1,"True Damage":1}
for w in (im.width,1794,1200,960):
    f=im.resize((w,w*im.height//im.width),Image.LANCZOS)
    g=W.Game(st);x=W.Watcher(g,"/tmp/x/debug");k=0;t=time.time()
    for _ in range(9):
        if not x.step(f,rd,k):k+=1
    print(w,g.my_traits,g.shop,g.stage,g.level,g.names,sorted(b["id"] for b in g.board()),"%.1fs/read"%((time.time()-t)/9))
    assert (g.gold,g.xp,g.level,g.stage)==(36,(6,20),5,(3,3)),(g.gold,g.xp,g.level,g.stage,g.health);print("   36 gold, 6/20 XP, level 5, 3-3; health",g.health)
    print("   traits right:",g.my_traits==WANT," owner:",g.owner)
v=T.view(st,g,x)
for b in v["board"]:print("  ",b["id"],"CARRY" if b["carry"] else "",[st["items"][p["item"]]["name"] for p in v["units"][b["id"]]])
