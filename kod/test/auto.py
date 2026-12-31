"""The whole program on the user's real screenshot, without a single click."""
import sys;sys.path.insert(0,"/home/claude/test")
from icons_t import *
import watcher as W,tft_helper as T,tempfile
from PIL import Image
T.CACHE="/tmp/none19.json"
d=tempfile.mkdtemp()
for k,v in art.items():cv2.imwrite(f"{d}/{k}.png",v)
st=T.load_static() if not setattr(T,"fetch_riot",lambda:{"img":{},"augments":{}}) else 0
for k,c_ in st["components"].items():c_["icon"]=f"file://{d}/c{k}.png"
for k,i in st["items"].items():i["icon"]=f"file://{d}/{k}.png"
got=I.download(st,tempfile.mkdtemp()+"/icons");assert len(got)==44;print("44 icons downloaded and read")
cp=lambda ks:{**st,"components":{k:({"icon":"file:///nope"} if k in ks else c) for k,c in st["components"].items()}}
assert I.Icons(I.download(cp("B"),tempfile.mkdtemp()+"/i")).ready and not I.Icons(I.download(cp("BWR"),tempfile.mkdtemp()+"/i")).ready;print("one missing icon no longer stops the reading")
rd=W.Reader(st);rd.icons=I.Icons(got)
base=shots["user"].copy();h,w=base.shape[:2]
def put(im,q,kk):
    x,y=I.SLOT[0]*w,(I.SLOT[2]+q*I.SLOT_STEP)*h;sx,sy=int((I.SLOT[1]-I.SLOT[0])*w),int((I.SLOT[3]-I.SLOT[2])*h);m=max(1,round(sx*.07))
    im[int(y)+m:int(y)+sy-m,int(x)+m:int(x)+sx-m]=cv2.resize(rd.icons.art[kk],(sx-2*m,sy-2*m),interpolation=cv2.INTER_AREA)
for q,kk in((1,"cW"),(2,"cV"),(3,"cT")):put(base,q,kk)
for W_ in(1856,1200):
    img=Image.fromarray(cv2.cvtColor(cv2.resize(base,(W_,W_*h//w),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB))
    g=W.Game(st);x=W.Watcher(g,"/tmp/x/debug");k=0;t=time.time()
    for _ in range(18):
        if not x.step(img,rd,k):k+=1
    v=T.view(st,g,x)
    print(W_,"components",g.components,"items",{k:[st["items"][i]["name"] for i in u["items"]] for k,u in g.units.items() if u["items"]},"%.1fs/scan"%((time.time()-t)/18))
    print("   ",[s["do"] for s in v["play"]["steps"]])
    assert g.components=={"W":1,"V":1,"T":1} and sorted(g.units["Nasus"]["items"])==["RG","VG","VN"]
    assert any("Build" in s["do"] for s in v["play"]["steps"])
print("AUTO OK")
