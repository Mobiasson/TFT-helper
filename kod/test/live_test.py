import sys,time,threading,json
sys.path.insert(0,"/home/claude")
sys.path.insert(0,"/home/claude/test")
from mark import mark
import legacy,tft_helper as T, watcher as W
from PIL import Image,ImageDraw,ImageFont
src=open("/home/claude/test/run_test.py").read().split("ids = {r:")[0]; exec(src.split("sys.path.insert")[0].replace("from playwright","#")); 
NAMES=["Ahri","Jinx","Garen","Lux","Kai'Sa","Dr. Mundo","Xayah","Neeko","Leona","Zed"]
TR=["Star Guardian","Bruiser","Sniper","Sorcerer","Battle Academia","Juggernaut","Duelist","Wraith"]
roles=["APCaster","ADCarry","ADTank","APCaster","ADCarry","APTank","ADCarry","APTank","APTank","ADReaper"]
ch=[{"apiName":"TFT99_"+n,"name":n,"cost":i%5+1,"role":roles[i],"traits":[TR[i%8],TR[(i+3)%8]],"stats":{},"ability":{}} for i,n in enumerate(NAMES)]
ch+=[{"apiName":f"TFT99_Z{i}","name":f"Zzfiller{i}","cost":1,"role":roles[i],"traits":[TR[i%8]],"stats":{},"ability":{}} for i in range(10)]
items=[{"apiName":"TFT_Item_"+k,"name":v[0],"composition":[T.COMPONENTS[c][0] for c in k]} for k,v in T.ITEMS.items()]
AUG=[("Sorcerer Crest","Gain a Sorcerer Emblem"),("Sniper Crown","Gain a Sniper Emblem"),("Cybernetic Bulk Training Program","Your units gain health"),("Rich Get Richer","Gain gold")]
items+=[{"apiName":"TFT_Augment_%d"%i,"name":n,"desc":d} for i,(n,d) in enumerate(AUG)]
st=T.build_static({"items":items,"setData":[{"number":99,"name":"Mock","mutator":"a","champions":ch,"traits":[{"name":t,"effects":[{"minUnits":2},{"minUnits":4}]} for t in TR]}]})
P=["Mikael","Bobby","Carlos","Daniela","Erikson","Fredrika","Gustav","Hannah"]
def frame(w,traits,shop,who=None):
    h=w*9//16;im=Image.new("RGB",(w,h),(38,52,60));d=ImageDraw.Draw(im);s=h/1080
    F=lambda z:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",max(6,int(z*s)))
    for i,(t,n) in enumerate(traits.items()):
        y=(230+i*62)*s;d.text((78*s,y+4*s),str(n),font=F(20),fill="white");d.text((112*s,y),t,font=F(18),fill="white");d.text((112*s,y+24*s),"2 > 4",font=F(13),fill="gray")
    for i,n in enumerate(shop):
        if n:d.text(((559+i*202)*s,1047*s),n,font=F(18),fill="white");d.text(((730+i*202)*s,1047*s),"3",font=F(18),fill="white")
    for i,n in enumerate(P):d.text((1790*s,(210+i*72)*s),n,font=F(17),fill="white",anchor="ra");d.text((1815*s,(210+i*72)*s),"88",font=F(17),fill="white")
    if who:mark(im,(220+P.index(who)*72)/1080 if who in P else None)
    return im
rd=W.Reader(st)
mine={"Star Guardian":3,"Sorcerer":2,"Battle Academia":1};bob={"Bruiser":4,"Duelist":2,"Wraith":2};car={"Sniper":4,"Juggernaut":2}
for w in (1920,960):
    g=W.Game(st);g.names=P[1:]
    wt=W.Watcher(g,"/home/claude/test/dbg")
    s1=["Ahri","Jinx","Kai'Sa","Dr. Mundo","Lux"];s2=["",*s1[1:]];s3=["Garen","Zed","Leona","Xayah","Neeko"]
    k=0
    def show(tr,sh,n=5,who=None):
        global k
        for _ in range(n):
            while wt.step(frame(w,tr,sh,who),rd,k):pass
            k+=1
    t=time.time();show(mine,s1);print(w,"read:",g.my_traits,g.shop,"%.2fs/scan"%((time.time()-t)/2))
    show(mine,s2);show(mine,s3)
    assert {u for u,x in g.units.items() if not x.get("auto")}=={"TFT99_Ahri"},g.units
    assert g.my_traits==mine,g.my_traits
    wt.on_click(.9,(210+72)/1080+.01);time.sleep(.7);show(bob,s3,who="Bobby")
    assert g.opponents["Bobby"]["traits"]==bob,g.opponents
    show(mine,s3);assert g.owner=="me"
    show(car,s3,who="?");assert g.unsure and "Carlos" not in g.opponents,g.opponents      # nobody known: not saved
    wt.on_click(.9,(210+144)/1080+.01);time.sleep(.7);show(car,s3,who="Carlos")
    assert g.opponents["Carlos"]["traits"]==car and not any(n.startswith("Sc") for n in g.opponents)
    show(mine,s3);assert g.owner=="me"
    show(mine,s3);assert g.owner=="me" and g.my_traits==mine
g.add_unit("TFT99_Garen");g.add_unit("TFT99_Leona")
print("scouting + purchases OK at all sizes")
def af(w,names):
    im=frame(w,mine,s3);d=ImageDraw.Draw(im);s=im.height/1080
    f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",max(6,int(22*s)))
    for i,n in enumerate(names):
        for j,l in enumerate(n.split("\n")):d.text(((410+i*390)*s,(520+j*30)*s),l,font=f,fill="white")
        d.text(((410+i*390)*s,620*s),"Some long description",font=f,fill="gray")
    return im
for w in (1920,960):
    k=0;g.augments=[]
    for k in range(4):
      while wt.step(af(w,["Sniper Crown","Sorcerer Crest","Cybernetic Bulk\nTraining Program"]),rd,k):pass
    assert g.augments==["Sniper Crown","Sorcerer Crest","Cybernetic Bulk Training Program"],g.augments
print("AUGMENT SCREEN OK")
