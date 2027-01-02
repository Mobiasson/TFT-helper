"""The carry's items follow the locked comp at once, and built items stay with
the champion who holds them. From the match of 2026-12-26 13:49, round 4-1 to 5-1."""
import sys,time,threading;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/home/claude")
import tft_helper as T,watcher as W
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
T.CACHE="/tmp/none_carry.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.status,w.reading="Reading TFT",True;V,B=st["itemValues"],st["best"]
# no pro comp is carried by Graves any more, and this match was: the test brings its own
rg=next(c for c in st["meta"] if c["name"]=="Juggernaut Vayne")
st["meta"].append({**rg,"name":"Renegade Graves","carry":"Graves","carry2":None,"units":"Graves,Zac,Taric,Braum,Evelynn,Aurora,Yorick,Pyke".split(","),"builds":{"Graves":["BV","GL","BG"],"Zac":["VN","RV","GG"]}})
st["plans"]["Renegade Graves"]=st["plans"]["Juggernaut Vayne"]
srv=ThreadingHTTPServer(("127.0.0.1",8861),T.make_handler(st,g,w,8861));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
def board(t):
    with g.lock:g.units.clear();g.picks={};g.level,g.stage,g.xp,g.gold,g.health=7,(4,2),(8,60),44,64
    for k,n in t.items():
        g.add_unit(k,True);g.units[k].update(count=n,manual=False)
    g.team=set(t)
seen=lambda gr,m:[g.see_equipped(gr,V,B,0,m) for _ in"ab"]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome");pg=b.new_page(viewport={"width":424,"height":765});pg.goto("http://127.0.0.1:8861/");pg.wait_for_selector("text=Current play")
    row=lambda:pg.eval_on_selector_all("#items .unit","e=>e.filter(u=>u.dataset.job).sort((a,b)=>['carry now','end-game carry','main tank','main tank later','second carry','second tank','also wears items','planned'].indexOf(a.dataset.job)-['carry now','end-game carry','main tank','main tank later','second carry','second tank','also wears items','planned'].indexOf(b.dataset.job)).map(u=>u.querySelector('img').alt+': '+[...u.querySelectorAll('.slot')].map(x=>x.getAttribute('aria-label').replace(/, (?!built).*/,'')).join(' + '))")
    def lock(n):
        t=time.time();pg.evaluate("n=>act({do:'lock',name:n})",n);pg.wait_for_function("n=>document.querySelector('#goal').innerText.includes('Locked in: '+n)",arg=n,polling=5);return row(),time.time()-t
    # the list shows my board, and the carry of the locked comp
    board({"Taric":4,"Viego":1,"Renata Glasc":1});a,_=lock("Juggernaut Vayne");c,_=lock("Renegade Graves");assert [x.split(",")[0] for x in a+c if "not on" in x]==["Vayne","Graves"],(a,c)   # besides my board only the carry of the comp I locked in
    # his own carry is there, and built items are his, not a cheaper champion's who could use them too
    board({"Taric":4,"Ashe":3,"Graves":1,"Zoe":1,"Annie":1,"Zac":1,"Syndra":2});g.rank_gap={2:0,3:0}
    time.sleep(.5);seen([["NG","TV","TV"]],[2]);seen([["BB"],["NG","TV","TV"]],[1,2]);seen([["BB","WL"],["NG","TV","TV"]],[1,2]);T.view(st,g,w)
    assert sorted(g.units["Graves"]["items"])==["BB","WL"] and g.units["Taric"]["items"],{k:u["items"] for k,u in g.units.items()}
    # moved to a champion with one star
    seen([["BB","WL"],["NG","TV","TV"]],[1,1]);assert len(g.units["Zac"]["items"])==3 and not g.units["Taric"]["items"]
    # nothing to see for a moment: they are still his
    seen([],[]);assert len(g.units["Graves"]["items"])==2
    # a purchase too many was counted, and the stars over her items say so: they stay hers, even when another carry is locked in
    board({"Ashe":2,"Graves":1,"Yunara":1,"Taric":4});g.carry_now="Ashe";P=[(.487,.542)]
    see2=lambda gr,m,p:[g.see_equipped(gr,V,B,0,m,p) for _ in"ab"]
    see2([["WR"]],[1],P);assert g.units["Ashe"]["items"]==["WR"];g.units["Ashe"]["count"]=3;g.locked="Renegade Graves";g.carry_now="Graves"
    see2([["WR"]],[1],P);assert g.units["Ashe"]["items"]==["WR"],{k:u["items"] for k,u in g.units.items()}
    # then she is the second carry, with items of her own
    v=T.view(st,g,w);assert v["second"]["carry"]=="Ashe",v["second"]
    # the board is misread for a moment, without her: the items stay hers
    g.team={"Graves","Yunara","Taric"};see2([["WL","WR"]],[1],P);assert sorted(g.units["Ashe"]["items"])==["WL","WR"],{k:u["items"] for k,u in g.units.items()}
    # items under no readable bar are an enemy's or part of a fight
    see2([["BB","BL"],["WL","WR"]],[None,1],[(1.05,.154),P[0]]);assert not any("BL" in u["items"] for u in g.units.values())
    # no second one of what he wears
    v=T.suggest(st,[{"id":"Graves","carry":True,"items":["BB"]}],{"B":2},[]);assert not v["plan"],v["plan"]
    board({"Taric":4,"Ashe":3,"Graves":1,"Zoe":1,"Annie":1,"Zac":1,"Syndra":2});slow=[]
    for n,who in [("Ashe Reroll","Ashe"),("Renegade Graves","Graves")]*5:
        r,t=lock(n);slow.append(t);assert r[0].startswith((who+", carry now",who+", end-game carry")),(n,r)
    print(r,"slowest switch %.2f s"%max(slow));assert max(slow)<.5;b.close()
# All his items under another name for a moment, on the move, stay his. When it lasts they have moved
real=time.time;clk=[real()+1000];W.time.time=lambda:clk[0]
board({"Zac":1,"Zoe":3,"Ashe":3});G=[["NG","TV","TV"]];P=[(.626,.396)]
def named(k,n):
    for _ in range(n):clk[0]+=2;g.see_equipped(G,V,B,0,[1],P,[k])
named("Zac",3);assert len(g.units["Zac"]["items"])==3
named("Zoe",2);assert len(g.units["Zac"]["items"])==3 and not g.units["Zoe"]["items"],{k:u["items"] for k,u in g.units.items()}
named("Zac",1);named("Zoe",9);assert len(g.units["Zoe"]["items"])==3 and not g.units["Zac"]["items"],{k:u["items"] for k,u in g.units.items()}
W.time.time=real
# Guinsoo's has a number on it that covers its lower part
import os,glob,cv2
if os.path.exists("/home/claude/m2/00168.jpg"):
    from icons import Icons
    ic=Icons({os.path.basename(f)[:-4]:cv2.imread(f,-1) for f in glob.glob("/home/claude/m2/extra/icons/*.png")})
    r=ic.equipped(cv2.imread("/home/claude/m2/00168.jpg"))[0];print(r);assert ["WR"] in r and ["VG","VN"] in r
# An item in a gold frame shows a smaller picture
if os.path.exists("/home/claude/m5/00282.jpg"):
    ic=Icons({os.path.basename(f)[:-4]:cv2.imread(f,-1) for f in glob.glob("/home/claude/m5/extra/icons/*.png")})
    r=ic.equipped(cv2.imread("/home/claude/m5/00282.jpg"))[0];print(r);assert ["BB","BL","BT"] in r
print("CARRY ITEMS OK",flush=True)
import os;os._exit(0)
