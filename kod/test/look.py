import sys
src=open("/home/claude/test/ui.py").read().split("with sync_playwright()")[0].replace("8851","8852");exec(src)
from PIL import Image
P=["shzle","Jamaal78","XAF","Aldin","Paya El Padré","Rykubo","dictatorwallaby the 3rd"]
see=lambda o,t:(setattr(g,"owner",o),g._store(pan(t),time.time()))
with sync_playwright() as p:
    b=p.chromium.launch();shots={}
    pg=b.new_page(viewport={"width":424,"height":765});er=[];pg.on("pageerror",lambda e:er.append(str(e)))
    pg.route("http://img/**",lambda r:r.fulfill(content_type="image/svg+xml",body='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9" fill="hsl(%d,45%%,45%%)"/></svg>'%(int(r.request.url.split("/")[-1])*47%360)))
    def snap(n):time.sleep(1.4);pg.screenshot(path=f"test/s_{n}.png")
    tap=lambda i:pg.evaluate("i=>i?document.getElementById(i).scrollIntoView():scrollTo(0,0)",i)
    pg.goto("http://127.0.0.1:8852/");w.status="Waiting for the TFT window";snap("empty");tap("lobby");snap("emptylobby")
    w.windows=[{"title":"TFT","id":["TFT","x"],"size":"1"},{"title":"Some other window","id":["b","x"],"size":"1"}];tap("");snap("pick");w.windows=[]
    w.status,w.reading="Reading TFT",True;g.names=list(P);g.level,g.stage,g.xp,g.gold,g.health=6,(3,4),(2,36),44,71
    g.shop=["Jax","Nasus","Seraphine","Lillia","K'Sante"]
    see("XAF",["Yasuo","Yone","Kayn","Camille","Qiyana","Ekko"]);see("Aldin",["Jax","Nasus","Vi","Leona","K'Sante","Kennen"]);see(P[6],["Jax","Nasus","Lillia","Kennen"])
    see("me",["Kennen","Lillia","Nasus","Jax","Samira"]);g.see_augments(["Rich","K/DA Crest","Sniper's Nest"]);snap("busy")
    tap("others");snap("comps");tap("lobby");snap("lobby")
    g.augments=[];g.health=15;g.stage=(4,6);g.gold=22;g.locked="Jax Reroll";tap("");snap("low")
    g.unsure=True;pg.click("#fix summary");tap("fix");g.components={"B":1,"L":1,"V":1};snap("more")
    assert not er,er;b.close()
n=["empty","emptylobby","pick","busy","comps","lobby","low","more"];a=[Image.open(f"test/s_{i}.png") for i in n]
o=Image.new("RGB",(4*434,2*775),"white")
for i,x in enumerate(a):o.paste(x,(i%4*434,i//4*775))
o.save("test/look.png")
import os;os._exit(0)
