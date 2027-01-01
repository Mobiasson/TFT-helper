"""Every recorded moment of every match through the window: errors, sideways overflow, cut tips, and boxes that move.
window_all.py WIDTH ... (700 is Mikael's window, 440 the one it opens with)"""
import json,zipfile,glob,sys,collections,os
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));D=json.load(open(HERE+'/static.json'));html=open(HERE+'/../ui.html').read();M={}
OLD=dict(second={},stores={},holds={},roles={},took=[],rec=None,early=False,rivals={},artifacts={},pros=dict(games=0,players=0,date='',wanted=False),threat=None)
for z in sorted(glob.glob('/mnt/project-files/recordings/*.zip')):
    vs=[v for l in zipfile.ZipFile(z).read('log.jsonl').decode().splitlines() if (v:=json.loads(l).get('view')) and 'play' in v]
    M[z[-19:-4]]=[{**OLD,**v} for v in vs]
JS="""vs=>{const places={},bad=[];vs.forEach((v,n)=>{V=v;if(v.crowded)v.crowded=v.crowded.map(c=>typeof c==="string"?[c,2]:c);try{draw()}catch(e){bad.push([n,'ERR '+e.message]);return}
 if(document.documentElement.scrollWidth>innerWidth)bad.push([n,'too wide']);if($('now').hidden)return;
 const k=['play','board','items','goal','room','others'].map(i=>$(i).offsetTop).join(' ');places[k]=(places[k]||0)+1;
 for(const d of document.querySelectorAll('#steps .do'))if(d.scrollWidth>d.clientWidth+1)bad.push([n,'tip cut: '+d.textContent]);
 for(const d of document.querySelectorAll('#steps .dim'))if(d.scrollHeight>d.clientHeight+1)bad.push([n,'reason cut: '+d.textContent])});return[places,bad]}"""
fail=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for wd in [int(a) for a in sys.argv[1:]] or [700,440]:
        pg=b.new_page(viewport={'width':wd,'height':1060});pg.route('**/*',lambda r:r.fulfill(content_type='text/html',body=html) if r.request.url=='http://h/' else r.fulfill(json=D) if 'static' in r.request.url else r.abort())
        pg.goto('http://h/');pg.evaluate('s=>{D=s}',D);places,bad=collections.Counter(),collections.Counter()
        for m,vs in M.items():
            a,x=pg.evaluate(JS,vs);places.update(a);bad.update(t for _,t in x)
        n=sum(places.values());top=places.most_common(1)[0][1];print(wd,sum(map(len,M.values())),'moments,',len(places),'places for the boxes, the usual one in',top,'of',n,'| bad',len(bad),bad.most_common(5),flush=True);fail|=bool(bad) or top<.99*n;pg.close()
print('WINDOW FAILED' if fail else 'WINDOW OK',flush=True);os._exit(fail)
