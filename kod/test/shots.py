import sys;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from PIL import Image
T.fetch_riot=lambda:{"img":{},"augments":{}};T.CACHE="/tmp/none19.json"
st=T.load_static();rd=W.Reader(st)
for f in ("229e971f","5ae2f8e7"):
    im=Image.open(f"/mnt/user-data/uploads/{f}-image.png").convert("RGB");k=im.width/2576
    im=im.crop((int(775*k),int(24*k),int(2569*k),int(1032*k))) if f=="229e971f" else im
    g=W.Game(st);x=W.Watcher(g,"/tmp/x/debug");n=0
    for _ in range(9):
        if not x.step(im,rd,n):n+=1
    v=T.view(st,g,x);p=v["play"]
    print("\n",f,im.size,p["round"],"L",p["level"],p["gold"],"gold",p["health"],"hp |",v["comps"][0]["name"],v["comps"][0]["tier"])
    for s in p["steps"]:print("   -",s["do"],"|",s["why"])
    print("   plan:",p["pro"])
    for b in v["board"]:print("    ",b["id"],"CARRY" if b["carry"] else "TANK" if b["tank"] else "",[st["items"][i]["name"] for i in b["items"]],"->",[st["items"][q["item"]]["name"] for q in v["units"][b["id"]]])
