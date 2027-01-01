"""Best items of any champion: found by typing or by a click on a portrait, under the tips, gone with Esc."""
import os,sys,time,threading
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,".."))
import tft_helper as T,watcher as W,json
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
OUT=sys.argv[1] if len(sys.argv)>1 else None
T.CACHE="/tmp/none_lookup.json";RIOT=os.path.join(HERE,"..","riot_data.json")
img=json.load(open(RIOT)) if os.path.exists(RIOT) else {"img":{},"augments":{}};T.fetch_riot=lambda:img
st=T.load_static();ch=st["champions"];L=T.lookup(st)
assert set(L)==set(ch) and all(len(set(x["best"]))==3 and not set(x["best"])&set(x["more"]) for x in L.values())
assert L["Mordekaiser"]["best"]==st["pros"]["builds"]["Mordekaiser"] and L["Mordekaiser"]["games"]>=T.FEW
# nobody has enough games with him: nothing is named
thin={**st,"mtft":{},"pros":{**{k:v for k,v in st["pros"].items() if k not in("likes",)},"worn":{**st["pros"]["worn"],"Zoe":{"":2,"RT":2}}}}
assert T.lookup(thin)["Zoe"]=={"best":[],"games":2,"from":"pros","more":[]}
g=W.Game(st);w=W.Watcher(g,"/tmp/x/lookup");w.status,w.reading="Reading TFT",True;w.recorder=type("R",(),{"state":lambda s:{"on":True,"now":True,"matches":27,"full":False,"saved":False},"toggle":None,"show":None})()
g.owner,g.stage,g.level,g.xp,g.gold,g.health,g.locked="me",(2,3),4,(0,10),30,95,"Pentakill Mordekaiser"
unit=lambda n,*i:{"count":n,"items":list(i),"carry":None,"role":None,"manual":False,"auto":False}
g.units={"Karthus":unit(3),"Gragas":unit(3),"Briar":unit(1),"Yorick":unit(1)};g.team=set(g.units);g.components={"B":1,"V":1,"N":1,"W":1}
srv=ThreadingHTTPServer(("127.0.0.1",8853),T.make_handler(st,g,w,8853));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for wide,high in((440,760),(555,880),(700,1060)):
        pg=b.new_page(viewport={"width":wide,"height":high});er=[];pg.on("pageerror",lambda e:er.append(str(e)))
        pg.goto("http://127.0.0.1:8853/");pg.wait_for_selector("#goal .line img");time.sleep(.5)
        place=lambda:pg.evaluate("['play','board','items','goal'].map(i=>$(i).getBoundingClientRect().top)+''");was=place()
        items=lambda:pg.eval_on_selector_all("#look .g3:not(.also) .n","e=>e.map(x=>x.textContent)")
        names=[st["items"][k]["name"] for k in L["Mordekaiser"]["best"]]
        who=lambda:pg.inner_text("#look .top b")
        pg.fill("#find","mor");assert who()=="Mordekaiser" and set(items())==set(names),items()
        now=place(),pg.evaluate("[$('look').getBoundingClientRect().top,$('play').getBoundingClientRect().bottom]+''");assert now[0]==was,(was,now)
        assert pg.evaluate("$('look').getBoundingClientRect().top>=$('steps').lastElementChild.getBoundingClientRect().bottom")       # the tips stay where they are, and in sight
        assert pg.evaluate("$('status').getClientRects().length==1&&$('status').offsetHeight<30&&$('rec').offsetHeight<30"),wide
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth && $('look').getBoundingClientRect().bottom<=innerHeight")
        half=pg.eval_on_selector_all("#look .g3:not(.also) .s","e=>e.map(x=>x.textContent)");assert "You can build it" in half,half
        if OUT:pg.screenshot(path=f"{OUT}/lookup{wide}.png")
        pg.fill("#find","akali");assert pg.locator("#look .same img").count()==2;a=who();pg.press("#find","ArrowDown");assert who()!=a and "Akali" in who()
        for q,n in(("ksan","K'Sante"),("kda ak","Akali (K/DA)"),("mundo","Dr. Mundo"),("karma","") ,("xyz","")):
            pg.fill("#find",q);assert (who()==n) if n else "No champion" in pg.inner_text("#look"),(q,pg.inner_text("#look"))
        pg.press("#find","Enter");assert pg.evaluate("document.activeElement===document.body")                     # the keys go back
        pg.keyboard.press("Escape");assert pg.locator("#look").is_hidden() and pg.input_value("#find")==""
        m=pg.locator("#goal .line img[data-champ='Mordekaiser']");m.click();assert who()=="Mordekaiser";m.click(force=True);assert pg.locator("#look").is_hidden()
        # on my own board a click still makes him the main carry: the other button looks him up
        f=pg.locator("#board img[data-champ='Karthus']");f.click(button="right");assert who()=="Karthus" and not g.main
        pg.click("#look .x");assert pg.locator("#look").is_hidden();f.click();time.sleep(.5);assert g.main.get("carry")=="Karthus" and pg.locator("#look").is_hidden();f.click();time.sleep(.3)
        # what I get while it is open shows at once
        pg.fill("#find","mordek");g.components={};pg.wait_for_function("!document.querySelector('#look .ok')");g.components={"B":1,"V":1,"N":1,"W":1}
        assert not er,er;pg.close()
print("LOOKUP OK",flush=True);os._exit(0)
