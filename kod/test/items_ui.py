"""Item card: no carry yet, two carries, someone holding items, narrow window."""
import sys,time,threading;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from PIL import Image
T.CACHE="/tmp/none_ui2.json"
names=[l.split("|")[0] for l in T.set19.CHAMPIONS.strip().splitlines()]+[v[0] for v in T.ITEMS.values()]+[v[1] for v in T.COMPONENTS.values()]+["Dawncore","Manazane","Blighting Jewel","Titanic Hydra","Eternal Pact"]
T.fetch_riot=lambda:{"img":{n:"http://img/"+str(i) for i,n in enumerate(names)},"augments":{}}
st=T.load_static();g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.status,w.reading="Reading TFT",True
srv=ThreadingHTTPServer(("127.0.0.1",8853),T.make_handler(st,g,w,8853));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={"width":424,"height":765});er=[];pg.on("pageerror",lambda e:er.append(str(e)))
    pg.route("http://img/**",lambda r:r.fulfill(content_type="image/svg+xml",body='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9" fill="hsl(%d,45%%,45%%)"/></svg>'%(int(r.request.url.split("/")[-1])*47%360)))
    pg.goto("http://127.0.0.1:8853/");pg.wait_for_selector("text=Current play");ims=[];H=[]
    def show(comp,team,items={},wd=424):
        with g.lock:
            g.units.clear();g.removed.clear();g.picks={};g.locked=comp;g.level,g.stage,g.xp,g.gold,g.health=7,(4,2),(8,60),44,64
        for t in team:g.add_unit(t,True)
        for k,v in items.items():g.units[k]["items"]=v
        pg.set_viewport_size({"width":wd,"height":765});time.sleep(1.6);t=pg.eval_on_selector_all("#items .unit","e=>[...e].filter(u=>u.dataset.job).sort((a,b)=>['carry now','end-game carry','main tank','main tank later','second carry','second tank','also wears items','planned'].indexOf(a.dataset.job)-['carry now','end-game carry','main tank','main tank later','second carry','second tank','also wears items','planned'].indexOf(b.dataset.job)).map(u=>u.querySelector('img').alt+': '+[...u.querySelectorAll('.slot')].map(x=>x.getAttribute('aria-label').replace(/, (?!built).*/,'')).join(' + ')).join(' | ')");print(comp,"->",t)
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth");pg.screenshot(path="/tmp/s.png");H.append((comp,int(pg.evaluate("document.getElementById('goal').getBoundingClientRect().bottom"))));ims.append(Image.open("/tmp/s.png").convert("RGB"));return t
    class Rec:
        on,now=True,True
        def state(s):return {"on":s.on,"now":s.now,"saved":None if s.now else "match.zip"}
        def toggle(s):s.on=not s.on;s.now=s.on
        def show(s):s.opened=True
    w.recorder=rc=Rec();time.sleep(.5);assert pg.locator("#rec").is_visible()
    pg.click("#fix summary");assert pg.inner_text("#recon")=="Recording is on";pg.click("#recopen");time.sleep(.3);assert rc.opened;pg.screenshot(path="/home/claude/test/recfix.png",full_page=True)
    pg.click("#recon");time.sleep(.5);assert pg.inner_text("#recon")=="Recording is off" and not pg.locator("#rec").is_visible();pg.click("#recon");time.sleep(.5)
    rc.now=False;w.reading=False;w.status="Waiting";time.sleep(.5);assert "Match saved" in pg.inner_text("#status");w.reading=True;rc.now=True;pg.click("#fix summary");pg.evaluate("scrollTo(0,0)")
    assert "not on the board yet" in show("Jazz Ahri",[])
    t=show("Ashe Reroll",["Ashe","Lulu","Annie","Taric","Ziggs"],{"Ashe":["BL"]});assert "Infinity Edge, built" in t and "Annie, main tank" in t and "Lulu, second carry" in t and "Taric, second tank" in t
    t=show("Jazz Ahri",["Neeko","Leona","Galio","Lucian"]);assert "Lucian" not in t and "Ahri, end-game carry, not on the board yet" in t and "Leona, main tank" in t
    t=show("Swiftstriker Kayle",["Kayle","Bard","Yorick","Olaf"],{},340);assert "Bard, second carry" in t and "Yorick, main tank" in t
    for n in st["plans"]:
        t=show(n,[u for u in next(c for c in st["meta"] if c["name"]==n)["units"]]);assert "carry" in t and "main tank" in t and "not on" not in t,(n,t)
    print("bottom of the comp card, window is 765:",sorted(H,key=lambda x:-x[1])[:8]);assert not er,er;b.close()
o=Image.new("RGB",(4*434,775),"white")
for i,x in enumerate(ims[:4]):o.paste(x,(i*434,0))
o.save("test/items.png");print("ITEMS UI OK",flush=True)
import os;os._exit(0)
