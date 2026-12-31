"""If Python is turned away, the window reads the pro games and hands them over."""
import sys,json,time,threading,random;sys.path.insert(0,"/home/claude")
import tft_helper as T,watcher as W,pros as P
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
T.CACHE="/tmp/none19.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
import tempfile
st=T.load_static();g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");w.learner=P.Learner(st,tempfile.mkdtemp(),19);w.learner.wants_window=True
names=list(st["champions"]);it=[v["name"] for v in st["items"].values()];rq=[]
def site(r):
    u=r.request.url;rq.append(u);h={"access-control-allow-origin":"*"}
    if "pro_players" in u:b={"data":[{"aliases":[{"region":"euw1","riot_id":f"a b{i}#x/{i}"},{"region":"LOLTMNT01","riot_id":"q#q"}]} for i in range(3)]}
    elif "lookups" in u:b={"units":[{"name":n,"apiName":"U"+str(i)} for i,n in enumerate(names)],"items":[{"name":n,"apiName":"I"+str(i)} for i,n in enumerate(it)]}
    else:b={"matches":[{"queue_id":1100,"riot_match_id":str(random.random()),"placement":1+k%8,"patch":"19.2","summary":{"units":[{"character_id":"U"+str(j),"tier":2,"itemNames":["I1","I2","I3"]} for j in random.sample(range(len(names)),8)]}} for k in range(700)]}
    r.fulfill(status=200,headers=h,content_type="application/json",body=json.dumps(b))
srv=ThreadingHTTPServer(("127.0.0.1",8871),T.make_handler(st,g,w,8871));srv.polled=srv.opened=False;threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={"width":424,"height":765});er=[];pg.on("pageerror",lambda e:er.append(str(e)));pg.route("**://*.metatft.com/**",site);pg.goto("http://127.0.0.1:8871/")
    t=time.time()
    while not st["pros"]["live"] and time.time()-t<40:pg.wait_for_timeout(300)
    pg.wait_for_timeout(600);print(st["pros"]["games"],st["pros"]["players"],len(rq),er,pg.inner_text("#ver") if pg.locator("#ver").count() else "");assert st["pros"]["live"] and st["pros"]["games"]==2100 and not er and len(rq)==5 and not w.learner.wants_window
    print(len(json.dumps(T.view(st,g,w))),"bytes a state");print("PROS UI OK")
