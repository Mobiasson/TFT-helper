"""A new shop shows at once, but purchases wait until it is sure. No pictures needed."""
import os,sys,time,json
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,watcher as W
import numpy as np
from PIL import Image
st=T.load_static();bad=[]
def ok(what,yes):
    if not yes:bad.append(what);print("FAILED",what)
class R:
    shop_row=None;cards={};asked=0;shop=[]
    def read_shop(s,i):return s.shop
    def read_round(s,i):return (3,2)
    def quick_money(s,i):return (6,(0,36),30)
    def read_augments(s,i):s.asked+=1;return []
g=W.Game(st);w=W.Watcher(g,"/tmp/x_shelf/debug");w.split=True;r=R();im=Image.new("RGB",(1600,900))
w.cached=lambda img,box,read:read(img)
def see(shop,at):r.shop=shop;im.at=at;w.quick(im,r)
A=["Ahri","Yorick","Gnar","Nasus","Zeri"];B=["Mel","Garen","Briar","Bard","Amumu"];C=["Nasus",None,"Vi","Vi","Renekton"]
t=time.time()
for k in range(6):see(A,t+k*.2)
ok("the first shop is sure",g.shop==A and g.shelf is None)
see(B,t+2);ok("a new shop shows at once",g.for_sale()==B);ok("but isn't sure yet",g.shop==A)
for k in range(1,6):see(B,t+2+k*.2)
ok("sure a moment later",g.shop==B and g.shelf is None)
see(["Mel",None,"Briar","Bard","Amumu"],t+4);ok("one card gone isn't a new shop",g.for_sale()==B)
see(["Mel","?","Briar","Bard","Amumu"],t+4.1);ok("nor is a covered one",g.for_sale()==B)
see(C,t+4.2);ok("a new shop with a card already bought shows at once",g.for_sale()==C)
see([None]*5,t+4.3);see(B,t+4.4);ok("back to the old shop",g.for_sale()==B and g.shop==B)
w.reading=True
print("\n".join(bad) if bad else "SHELF OK");sys.exit(bool(bad))
