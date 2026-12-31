import sys,time,threading;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W
from collections import Counter
W.GRACE=0
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
T.CACHE="/tmp/none_ui.json"
names=[l.split("|")[0] for l in T.set19.CHAMPIONS.strip().splitlines()]+[v[0] for v in T.ITEMS.values()]+[v[1] for v in T.COMPONENTS.values()]
T.fetch_riot=lambda:{"img":{n:"http://img/"+str(i) for i,n in enumerate(names)},"augments":{"K/DA Crest":"Gain a K/DA Emblem","Sniper's Nest":"gain attack damage","Rich":"Gain gold"}}
st=T.load_static();ch=st["champions"];g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug")
srv=ThreadingHTTPServer(("127.0.0.1",8851),T.make_handler(st,g,w,8851));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
pan=lambda t:dict(Counter(x for k in t for x in ch[k]["traits"]))
P=["shzle","Jamaal78","XAF","Aldin","Paya El Padré","Rykubo","dictatorwallaby the 3rd"]
see=lambda o,t:(setattr(g,"owner",o),g._store(pan(t),time.time()))
from PIL import Image
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={"width":424,"height":765});er=[];n=[0]
    pg.on("pageerror",lambda e:er.append(str(e)))
    pg.route("http://img/**",lambda r:r.fulfill(content_type="image/svg+xml",body='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9" fill="hsl(%d,45%%,45%%)"/></svg>'%(int(r.request.url.split("/")[-1])*47%360)))
    def snap(x):time.sleep(1.4);pg.screenshot(path=f"test/a{len(shots)}.png");shots.append(x)
    shots=[];vis=lambda i:pg.locator("#"+i).is_visible()
    pg.goto("http://127.0.0.1:8851/");pg.wait_for_selector("text=Current play")
    w.status,w.reading="Reading TFT",True;g.names=list(P);g.level,g.stage,g.xp,g.gold,g.health=5,(2,3),(6,20),18,92
    see("me",["Kennen","Nasus"]);snap("early");assert vis("room") and pg.locator("#goal .alt .lock").count()==1
    # scouting: the view changes by itself, and back
    see("XAF",["Yasuo","Yone","Kayn","Camille","Qiyana","Ekko"]);see("Aldin",["Jax","Nasus","Vi","Leona","K'Sante","Kennen"])
    pg.wait_for_selector("#scout",state="visible");print("scout view:",pg.inner_text("#them").split("\n")[:3],"goal:",g.goal);assert not vis("now") and vis("mine");snap("scouting")
    see("me",["Kennen","Lillia","Nasus","Jax","Samira"]);pg.wait_for_selector("#now",state="visible");assert not vis("scout") and not vis("mine")
    # components and equipped items arrive without a click
    g.level,g.stage,g.gold,g.health=6,(3,5),44,71
    for u in g.units.values():u["auto"]=False    # seen, not only guessed from the traits: those get no item tips
    sl=["cW","cV",None,"?"]+[None]*6
    for _ in"ab":g.see_bench(sl,{"W":1,"V":1})
    T.view(st,g,w);time.sleep(.1)
    for _ in"ab":g.see_equipped([["VN","RG","VG"],["BN"]],st["itemValues"],st["best"])
    assert ["BN"] in(g.units["Jax"]["items"],g.units["Samira"]["items"]),{k:u["items"] for k,u in g.units.items()};print({k:u["items"] for k,u in g.units.items()})
    pg.wait_for_selector("#items .slot.held");order=pg.eval_on_selector_all("#items :is(.unit[data-job='carry now'],.unit[data-job='end-game carry']) .slot","e=>e.map(x=>x.getAttribute('aria-label').split(',')[0])")[:3];print(order);assert pg.inner_text("#items").replace("\u2713","").strip()=="";assert set(order)=={"Titan's Resolve","Spear of Shojin","Bloodthirster"};pg.wait_for_selector(".do:has-text('Build Titan')");snap("auto items")
    g.see_augments(["Rich","K/DA Crest","Sniper's Nest"]);pg.wait_for_selector(".do:has-text('Pick')");snap("augment")
    # a gone player is marked by itself, and comes back
    for _ in range(9):g.see_alive(set(P)-{"shzle"},set())
    assert g.opponents["shzle"]["dead"];g.see_alive(set(P),set());assert not g.opponents["shzle"]["dead"]
    for _ in range(2):g.see_alive(set(P),{"Rykubo"})
    assert g.opponents["Rykubo"]["dead"];g.see_alive(set(),set())
    # every comp can be locked with one click, on the same page
    snap("before lock");pg.click("[aria-label='Lock in Jax Reroll']");time.sleep(.6);assert g.locked=="Jax Reroll";assert "Locked in: Jax Reroll" in pg.inner_text("#goal")
    see("me",["Yasuo","Yone","Kayn","Camille","Qiyana","Ekko"]);time.sleep(1);assert g.locked=="Jax Reroll" and "Locked in: Jax Reroll" in pg.inner_text("#goal"),"the lock did not hold"
    # the other comps are folded away, one click opens them, and they stay open after a restart
    assert not vis("list");pg.click("#fold summary");assert vis("list");time.sleep(.3);pg.reload();pg.wait_for_selector("#list .lock");assert vis("list")
    pg.click("#fold summary");time.sleep(.3);pg.reload();pg.wait_for_selector("#items .unit");assert not vis("list");pg.click("#fold summary")
    # the search finds a comp by name, champion or trait, also while the list is folded, and a choice clears it
    hits=lambda q:(pg.fill("#seek",q),pg.eval_on_selector_all("#hits .p b","e=>e.map(x=>x.textContent)"))[1]
    with_=lambda f:{m["name"] for m in T.view(st,g,w)["comps"] if m["tier"] and f(m)}
    pg.click("#fold summary");assert not vis("list") and not vis("hits")
    assert "K/DA Reroll" in hits("kda"),hits("kda")
    assert "Ashe Reroll" in hits("reroll ash") and vis("hits") and not vis("list")
    assert set(hits("kaisa"))==with_(lambda m:any(u["id"]=="Kai'Sa" for u in m["units"])),hits("kaisa")
    assert set(hits("heartsteel"))>=with_(lambda m:any("Heartsteel" in ch[u["id"]]["traits"] for u in m["units"]))
    assert "Collab" in (hits("collab") and pg.inner_text("#hits") or pg.inner_text("#hits"));assert "group" in pg.inner_text("#hits")
    hits("tango");assert pg.locator("#hits .p >> nth=0").locator("img").count()==sum("Tango" in c["traits"] for c in ch.values())
    for word in ("ahri","heartsteel","reroll"):      # the highest win rate first, comps without one last
        hits(word);wins=pg.eval_on_selector_all("#hits .row:has(.lock)","e=>e.map(r=>{const p=/Win rate (\\d+)%/.exec(r.textContent);return p?+p[1]:-1})");print(word,wins);assert wins and wins==sorted(wins,reverse=True),(word,wins)
    wins=pg.evaluate("()=>{const o=V.collab;V.collab=['Jinx','Ezreal','Sona','Gnar','Elise','Qiyana','Gragas'];document.querySelector('#seek').value='collab';drawHits();const w=[...document.querySelectorAll('#hits .row:has(.lock)')].map(r=>{const p=/Win rate (\\d+)%/.exec(r.textContent);return p?+p[1]:-1});V.collab=o;return w}")
    print("collab",wins);assert len(wins)>1 and wins==sorted(wins,reverse=True),wins
    assert hits("zzz")==[] and "No comp" in pg.inner_text("#hits")
    pg.fill("#seek","jazz ahri");time.sleep(1);assert pg.input_value("#seek")=="jazz ahri";pg.click("#hits .lock");time.sleep(.6)
    assert g.locked=="Jazz Ahri" and pg.input_value("#seek")=="" and not vis("hits");pg.click("#fold summary")
    pg.click("#list .lock >> nth=0");time.sleep(.6);assert g.locked and g.locked!="Jazz Ahri","one click did not switch"
    pg.click("[aria-label='Unlock "+g.locked+"']");time.sleep(.6);assert g.locked is None
    # a list stands still while the mouse is in it, and catches up afterwards
    pg.hover("#list .lock >> nth=3");was=pg.inner_text("#list");see("me",["Ashe","Lulu","Annie","Taric","Ziggs"]);time.sleep(1);assert pg.inner_text("#list")==was
    pg.mouse.move(5,5);time.sleep(.6);assert pg.inner_text("#list")!=was
    see("me",["Kennen","Lillia","Nasus","Jax","Samira"])
    # other players are all shown, without folds
    assert "XAF" in pg.inner_text("#opps") and pg.locator("#opps .small img").count()>5 and pg.locator("#lobby button, #lobby summary").count()==0
    pg.click("#fix summary");assert not vis("craft");pg.fill("#q","ahri");pg.press("#q","Enter");time.sleep(1.2);assert "Ahri" in g.units
    pg.click("#outs button:has-text('Aldin')");time.sleep(.5);assert g.opponents["Aldin"]["dead"];pg.click("#outs button:has-text('Aldin')");time.sleep(.5);assert not g.opponents["Aldin"]["dead"]
    assert pg.evaluate("scrollY")>0;pg.evaluate("touched=0");time.sleep(2.5);assert pg.evaluate("scrollY")==0 and not pg.locator("#q").is_visible(),"does not go back to the top by itself"
    g.unsure=True;time.sleep(1.3);assert "Finding out" in pg.inner_text("#status");pg.click("#mine");time.sleep(.6);assert not g.unsure and not vis("mine")
    see("me",["Kennen","Lillia","Nasus","Jax","Samira"])
    # waiting for TFT asks for nothing; the list of windows is there if it is needed
    w.windows=[{"title":"Some window","id":["b","x"],"size":"1"}];time.sleep(.6);assert vis("pick") and not pg.locator("#pick button").is_visible();w.windows=[];time.sleep(.6);assert not vis("pick")
    g.auto_bench=False;time.sleep(1.2);pg.click("#fix summary");assert vis("craft");pg.click(".c >> nth=0");time.sleep(.4);assert g.components.get("B")==1
    for wd in(340,424,900):
        pg.set_viewport_size({"width":wd,"height":765});assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),wd
    pg.click("#reset");time.sleep(1.2);assert not g.units
    assert not er,er;b.close()
a=[Image.open(f"test/a{i}.png") for i in range(len(shots))];o=Image.new("RGB",(3*434,2*775),"white")
for i,x in enumerate(a[:6]):o.paste(x,(i%3*434,i//3*775))
o.save("test/look.png");print(shots,"\nUI OK",flush=True)
import os;os._exit(0)
