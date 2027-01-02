"""Lock a comp: its carry's best items show by themselves, also before I own him. What I have of any
items is in full colour with a check, also in a faded row."""
import os,sys,time,threading,json
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,".."))
import tft_helper as T,watcher as W
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
OUT=sys.argv[1] if len(sys.argv)>1 else None
T.CACHE="/tmp/none_ahead.json";RIOT=os.path.join(HERE,"..","riot_data.json")
img=json.load(open(RIOT)) if os.path.exists(RIOT) else {"img":{},"augments":{}};T.fetch_riot=lambda:img
st=T.load_static()
g=W.Game(st);w=W.Watcher(g,"/tmp/x/ahead");w.status,w.reading="Reading TFT",True
g.owner,g.stage,g.level,g.xp,g.gold,g.health="me",(3,3),5,(0,20),30,85
unit=lambda n,*i:{"count":n,"items":list(i),"carry":None,"role":None,"manual":False,"auto":False}
g.units={"Karthus":unit(1),"Gragas":unit(3),"Briar":unit(1),"Yorick":unit(1),"Olaf":unit(3)};g.team=set(g.units)
best=st["pros"]["builds"]["Mordekaiser"]
srv=ThreadingHTTPServer(("127.0.0.1",8854),T.make_handler(st,g,w,8854));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for wide,high in((440,760),(555,1100)):
        g.locked=None;g.bench_try=[];g.units["Olaf"]["items"]=[]
        pg=b.new_page(viewport={"width":wide,"height":high});er=[];pg.on("pageerror",lambda e:er.append(str(e)))
        pg.goto("http://127.0.0.1:8854/");pg.wait_for_selector("#items .unit");time.sleep(.4)
        row=lambda n:pg.locator(f"#items .unit:has(> img[data-champ='{n}'])")
        assert row("Mordekaiser").count()==0                         # nothing locked, not owned
        tops=lambda:pg.evaluate("['play','board','items','goal'].map(i=>$(i).offsetHeight)+''");was=tops()
        g.locked="Pentakill Mordekaiser";row("Mordekaiser").wait_for()
        full=pg.evaluate("bis({id:'Mordekaiser'})");olaf=pg.evaluate("bis({id:'Olaf'})")
        assert row("Mordekaiser").locator(".slot").count()==3 and not row("Mordekaiser").locator(".tick").count()
        assert tops().split(",")[:3]==was.split(",")[:3],(was,tops())
        g.units["Olaf"]["items"]=olaf[1:];g.bench_try=[full[0]]
        pg.wait_for_function("document.querySelectorAll('#items .tick').length==3");time.sleep(.3)
        assert row("Mordekaiser").locator(".held").count()==1 and "item bench" in row("Mordekaiser").locator(".held").get_attribute("title")
        shade=lambda q:pg.evaluate("q=>{let o=1,e=document.querySelector(q);for(;e;e=e.parentElement)o*=getComputedStyle(e).opacity;return o}",q)
        for q in pg.evaluate("[...document.querySelectorAll('#items .held')].map((e,i)=>(e.id='h'+i,'#h'+i))"):assert shade(q+" img")==1==shade(q+" .tick"),q
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if OUT:pg.screenshot(path=f"{OUT}/ahead{wide}.png")
        g.units["Mordekaiser"]=unit(1);g.team=set(g.units);time.sleep(1.2);assert row("Mordekaiser").count()==1          # bought: the same row, once
        del g.units["Mordekaiser"];g.team=set(g.units);assert not er,er;pg.close()
print("CARRY AHEAD OK",flush=True);os._exit(0)
