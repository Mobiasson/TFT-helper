import sys,time
sys.path.insert(0,"/home/claude")
import watcher as W
from PIL import Image
im=Image.open("/mnt/user-data/uploads/f740f3ed-image.png").convert("RGB");print(im.size)
k=im.width/2576
im=im.crop((int(706*k),0,int(2562*k),int(1046*k)))
st={"traits":{"Riftbeast":[2]},"champions":{"a":{"name":"Diana","traits":["Riftbeast"]}},"augments":{}}
rd=W.Reader(st)
for w in (im.width,1280,960):
    f=im.resize((w,w*im.height//im.width));g=W.Game(st);wt=W.Watcher(g,"/tmp/x/debug");wt.players=[]
    for i in (0,3):wt.step(f,rd,i)
    print(w,g.names)
    wt.on_click(.97,424/1046);print(" click Aldin ->",g.hint[0]);wt.on_click(.97,585/1046);print(" click own ->",g.hint[0])
    assert len(g.names)==7 and g.hint[0]=="me"
print("REAL NAMES OK")
