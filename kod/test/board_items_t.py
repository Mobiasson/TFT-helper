"""Every champion has a build, a locked comp's builds don't move with my components, and who
pros fill second is the second carry, not whoever happens to wear an item."""
import sys;sys.path.insert(0,__file__.rsplit("/",2)[0])
import tft_helper as T,watcher as W
T.CACHE="/tmp/none_board.json"
names=[l.split("|")[0] for l in T.set19.CHAMPIONS.strip().splitlines()]
T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static()
def game(team,items,comps,locked):
    g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug")
    g.locked,g.level,g.stage,g.xp,g.gold,g.health=locked,6,(4,1),(10,36),49,78
    for u in team:g.add_unit(u,True)
    for u,k in items.items():g.units[u]["items"]=list(k)
    g.components.update(comps);return g,w
g,w=game(["Ziggs","Lulu","Seraphine","Kobuko","Amumu","Tristana"],{"Lulu":["BT"],"Ziggs":["WR"]},{},"Hyperpop Reroll")
g.main["carry"]="Ziggs"
v=T.view(st,g,w)
assert set(v["full"])>={"Ziggs","Lulu","Seraphine","Kobuko","Amumu","Tristana"} and all(v["full"].values()),v["full"]
assert v["second"].get("carry")=="Seraphine",v["second"]
first={u:list(k) for u,k in v["full"].items()}
for comps in ({"BF":2,"Rod":1},{"Tear":3,"Bow":2},{"Glove":2,"Cloak":2,"Belt":2}):
    g.components.clear();g.components.update({c:n for c,n in zip(T.COMPONENTS,comps.values())})
    assert T.view(st,g,w)["full"]==first,"builds moved with the components"
# Seraphine: the same three from the moment they are here, also with two of them worn and after other components
g.units["Seraphine"]["items"]=["RG","BT"] if "RG" in first["Seraphine"] else first["Seraphine"][:2];g.components.clear();g.components.update({"R":2,"G":2})
assert T.view(st,g,w)["full"]["Seraphine"]==first["Seraphine"]
print("Seraphine",[st["items"][k]["name"] for k in first["Seraphine"]])
g,w=game(["Ziggs","Lulu","Kobuko"],{"Lulu":["BT"]},{},"Hyperpop Reroll")
assert T.view(st,g,w)["second"].get("carry")!="Lulu"
print("BOARD ITEMS OK")
# the window: everybody on the board, the list follows a swap, a worn best item is marked, another stands beside
import time,threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
g,w=game(["Ziggs","Lulu","Seraphine","Kobuko","Amumu","Tristana"],{},{"BF":2,"Rod":2},"Hyperpop Reroll");w.status,w.reading="Reading TFT",True
v=T.view(st,g,w);assert not [s for s in v["play"]["steps"] if s["do"].startswith(("Build","Keep the","Move"))],v["play"]["steps"]
good=v["full"]["Lulu"][0];other=next(k for k in T.ITEMS if k not in v["full"]["Lulu"] and k!="LL");g.units["Lulu"]["items"]=[good,other]
srv=ThreadingHTTPServer(("127.0.0.1",8874),T.make_handler(st,g,w,8874));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome");pg=b.new_page(viewport={"width":700,"height":1060});er=[];pg.on("pageerror",lambda e:er.append(str(e)));pg.goto("http://127.0.0.1:8874/")
    pg.wait_for_selector("#items .unit");time.sleep(1)
    rows=lambda:pg.eval_on_selector_all("#items .unit","e=>Object.fromEntries(e.map(x=>[x.querySelector('img').alt.split(/[,.] (?=Click|not|end|main|second|your)|, /)[0],[x.querySelectorAll('.slot').length,x.querySelectorAll('.slot.held').length,x.querySelectorAll('.extra img').length]]))")
    r=rows();print(r);assert set(r)>={"Ziggs","Lulu","Seraphine","Kobuko","Amumu","Tristana"} and r["Lulu"]==[3,1,1],r
    h=pg.eval_on_selector("#items","e=>e.offsetHeight")
    with g.lock:g.units.pop("Amumu");g.add_unit("Annie",True);g.team=None
    time.sleep(1.5);r=rows();assert "Annie" in r and "Amumu" not in r,r
    assert pg.eval_on_selector("#items","e=>e.offsetHeight")==h and pg.evaluate("document.documentElement.scrollWidth<=innerWidth") and not er,er
    assert set(r)=={"Ziggs","Lulu","Seraphine","Kobuko","Tristana","Annie",T.view(st,g,w)["comps"][0]["carry"]},r      # my board and the carry of the locked comp
    with g.lock:g.main["carry"]="Teemo"
    time.sleep(1.5);assert "Teemo" in rows(),rows()      # but who I clicked stays
    b.close()
print("BOARD WINDOW OK");import os;os._exit(0)
