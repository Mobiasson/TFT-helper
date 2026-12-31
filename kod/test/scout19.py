import sys,time;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
sys.path.insert(0,"/home/claude/test")
from mark import mark
from PIL import Image,ImageDraw,ImageFont
T.fetch_riot=lambda:{"img":{},"augments":{}};T.CACHE="/tmp/none19.json"
st=T.load_static();rd=W.Reader(st)
real=Image.open("/tmp/ref1/r/docs/images/live-diagnostic-set18.png").convert("RGB").resize((1856,1044),Image.LANCZOS)
P=["shzle","Jamaal78","XAF","Aldin","Paya El Padré","Rykubo","Melvinrules"]
def fr(tr,shop,who):
    im=real.copy();d=ImageDraw.Draw(im);F=lambda z:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",z)
    d.rectangle((60,240,235,790),fill=(60,70,75))
    for i,(t,n) in enumerate(tr.items()):
        y=258+i*51.4;d.text((112,y+4),str(n),font=F(18),fill="white");d.text((133,y-2),t,font=F(15),fill="white");d.text((133,y+18),"2 > 4 > 6",font=F(12),fill="gray")
    for i,n in enumerate(shop):
        x=(.2885+.1052*i)*1856;d.rectangle((x,1005,x+183,1040),fill=(30,50,45));d.text((x+5,1012),n,font=F(16),fill="white");d.text((x+160,1012),"2",font=F(16),fill="white") if n else 0
    d.rectangle((1640,160,1795,780),fill=(40,45,50));k=0
    for i in range(8):
        if i==5:continue
        d.text((1752,183+i*77),P[k],font=F(15),fill="white",anchor="ra");d.text((1770,183+i*77),"63",font=F(13),fill="white");k+=1
    d.rectangle((1100,105,1240,135),fill=(90,100,110));d.text((1108,112),who,font=F(16),fill="white")
    if who in P:j=P.index(who);mark(im,(191+(j+(j>=5))*77)/1044)
    return im
g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");k=0
def show(tr,shop,who,n=5):
    global k
    for _ in range(n):
        if not w.step(fr(tr,shop,who),rd,k):k+=1
S=["Ahri","Kai'Sa","Dr. Mundo","Lux","Vi"]
me={"K/DA":3,"R&B":1,"EDM":2,"Bodyguard":2};a={"True Damage":3,"Slayer":4,"8-Bit":1};b={"Heartsteel":5,"Jazz":2,"Prodigy":2}
show(me,S,"Gravidjoakim");print("mine",g.my_traits,g.names,g.shop);assert g.my_traits==me and set(g.names)==set(P)
show(me,["",*S[1:]],"Gravidjoakim");assert "Ahri" in g.units and not g.units["Ahri"].get("auto")
t=time.time();show(a,S,"XAF");print("scouted in %.1fs"%(time.time()-t),g.owner);assert g.opponents["XAF"]["traits"]==a
show(b,S,"Paya El Padré");assert g.opponents["Paya El Padré"]["traits"]==b,(g.owner,g.opponents)
show(me,S,"Gravidjoakim");assert g.owner=="me" and g.my_traits==me
w.players_at=time.time();y=[p[1] for p in w.players if p[0]=="Rykubo"][0];w.on_click(.97,y);time.sleep(.7);show({"Rock":4,"Encore":2},S,"Rykubo")
assert g.opponents["Rykubo"]["traits"]=={"Rock":4,"Encore":2};show(me,S,"Gravidjoakim");assert g.owner=="me"
v=T.view(st,g,w)
for o in v["opponents"]:print(o["name"],[(x["count"],x["name"]) for x in o["traits"]])
for c in v["comps"]:print(c["name"],c["clash"],c["score"])
print("SCOUTING OK")
