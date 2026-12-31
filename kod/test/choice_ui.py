"""Choosing a comp in the window: what the first augment suits, the comp to go for with a backup, and locking it in with one click.
The helper is played by a recorded moment, so this runs without the program. choice_ui.py [ui.html]"""
import json,glob,os,sys,zipfile,copy
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));html=open(sys.argv[1] if len(sys.argv)>1 else HERE+'/../ui.html').read();D=json.load(open(HERE+'/static.json'))
def moments():
    for z in sorted(glob.glob('/mnt/project-files/recordings/*.zip')):
        for l in zipfile.ZipFile(z).read('log.jsonl').decode().splitlines():
            v=json.loads(l).get('view')
            if v and 'second' in v and v['reading'] and v['owner']=='me' and not v['unsure']:yield v
base=next(v for v in moments() if v['play']['steps'] and v['play']['steps'][0]['do'].startswith('Save') and sum(bool(c['tier']) for c in v['comps'])>1 and len(v['board'])>3)
A,B=[c for c in base['comps'] if c['tier']][:2];base.update(locked=None,better=None,augments=[],shop=[])
why=[{"kind":"augment","ids":["Star Power"],"n":1,"text":"Star Power suits it"},{"kind":"owned","ids":[],"n":2,"text":"You own 2 of its champions"},{"kind":"rivals","ids":[A['carry']],"n":0,"text":"Nobody seen plays it"}]
base['choice']={"name":A['name'],"carry":A['carry'],"backup":B['name'],"backupCarry":B['carry'],"why":why,"lock":False,"early":True}
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':440,'height':800});now=[base];sent=[];er=[];pg.on('pageerror',lambda e:er.append(str(e)))
    def answer(r):
        u=r.request.url
        if u.endswith('static'):return r.fulfill(json=D)
        if u.endswith('act'):sent.append(r.request.post_data_json)
        if '/api/' in u:return r.fulfill(json=now[0])
        r.fulfill(content_type='text/html',body=html) if u=='http://h/' else r.fulfill(content_type='image/svg+xml',body='<svg xmlns="http://www.w3.org/2000/svg"/>')
    pg.route('**/*',answer);pg.goto('http://h/');pg.wait_for_selector('#goal .lock');goal=lambda:pg.inner_text('#goal')
    def show(**k):now[0]={**copy.deepcopy(base),**k};pg.wait_for_timeout(1300);assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
    # one comp to go for, that can still change, and one backup
    assert A['name'] in goal() and B['name'] in goal() and 'Best so far' in goal() and pg.locator('#goal .lock').count()==2,goal()
    show(choice={**base['choice'],'early':False,'backup':None,'backupCarry':None});assert 'Go for: '+A['name'] in goal()
    # time to lock in: the big tip, and one click does it
    show(choice={**base['choice'],'early':False,'lock':True});assert pg.get_attribute('#steps .do','title')=='Lock in '+A['name'] and 'Time to lock in' in goal()
    pg.click('#steps .lock');assert sent==[{'do':'lock','name':A['name']}],sent
    # but something to buy first stays the big tip, and lock in is the next one, also one click
    s=[{'do':'Buy '+D['champions'][base['board'][0]['id']]['name'],'why':'2 stars'}]
    show(choice={**base['choice'],'lock':True},play={**base['play'],'steps':s});assert pg.get_attribute('#steps .do','title')==s[0]['do'];pg.click('#steps li:nth-child(2) .lock');assert len(sent)==2 and sent[1]==sent[0]
    # locked: the ordinary card
    show(choice=None,locked=A['name']);assert 'Locked in: '+A['name'] in goal() and pg.locator('#steps .lock').count()==0 and pg.locator('#goal .lock.on').count()==1
    # the first augment: what each of the three suits
    au=[dict(name='One',score=3,why='S tier',suits='some',comps=[dict(name=A['name'],carry=A['carry'])]),dict(name='Two',score=2,why='',suits='any',comps=[]),dict(name='Three',score=1,why='',suits='none',comps=[])]
    show(augments=au,play={**base['play'],'steps':[{'do':'Pick One','why':'S tier'}]});assert 'Good for '+A['name'] in pg.inner_text('#play')
    t=pg.eval_on_selector_all('#steps li','e=>e.map(x=>x.innerText)');assert t[1].startswith('Two') and 'any comp' in t[1] and t[2].startswith('Three') and 'No pro comp' in t[2],t
    # later augments say nothing about comps
    show(augments=[{k:x[k] for k in('name','score','why')} for x in au],play={**base['play'],'steps':[{'do':'Pick One','why':'S tier'}]});assert 'Two' not in pg.inner_text('#play') and 'Good for' not in pg.inner_text('#play')
    # a roll shows whom it is for, with the chance to find each
    show(play={**base['play'],'steps':[{'do':'Roll down to 20 gold','why':'For two of them: 71% to find at least one with 30 gold. More','aims':{base['board'][0]['id']:.62,base['board'][1]['id']:.18}}]});assert pg.inner_text('.aims').split()==['62%','18%'] and 'For two of them: 71%' in pg.inner_text('#play')
    # the item rows as the helper gives them: everybody who wears items, and the planned one last and faint
    ids=[u['id'] for u in base['board']][:3];new=next(k for k in D['champions'] if k not in {u['id'] for u in base['board']})
    show(ready=None,rows={'carry':[dict(id=ids[0],later=False,**{'for':new}),dict(id=ids[1],later=False,**{'for':None}),dict(id=new,later=True,**{'for':None})],'tank':[dict(id=ids[2],later=False,**{'for':None})]})
    got=pg.eval_on_selector_all('#items .unit','e=>e.map(x=>[x.querySelector("img").alt.split(",")[0],x.classList.contains("gone"),!!x.querySelector(".later")])');nm=lambda k:D['champions'][k]['name']
    assert got==[[nm(ids[0]),False,True],[nm(ids[1]),False,False],[nm(new),True,False],[nm(ids[2]),False,False]],got
    # best board: marks only for what the helper says to do, no mark for somebody it hasn't seen yet
    I=[u['id'] for u in base['board']][:3];N=[k for k in D['champions'] if k not in {u['id'] for u in base['board']}][:3]
    rd=lambda **k:{**dict(team=I+N[:1],field=I,put=[],out=[],buy=[],cards=[],dark=0,exact=True,gain=[],lose=[],near=None,weighed=[0,0],spare=[],cross=[]),**k};board=lambda:(pg.eval_on_selector_all('#board .now div','e=>e.map(x=>x.className)'),pg.inner_text('#board'))
    show(ready=rd());c,t=board();assert c==['','','','new'] and 'Add' not in t and 'You are playing it' not in t,(c,t)
    show(ready=rd(put=N[:1]));c,t=board();assert c==['','','','put'] and 'Add the green' in t,(c,t)
    show(ready=rd(cards=N[:1]));c,t=board();assert c==['','','','buy'] and 'Buy the gold' in t,(c,t)
    show(ready=rd(team=I));c,t=board();assert c==['','',''] and 'You are playing it' in t,(c,t)
    # nothing moves, whatever stands in the boxes
    tops=lambda:pg.evaluate("['board','items','goal','room','others'].map(i=>document.getElementById(i).offsetTop)");a=tops()
    for k in (dict(play={**base['play'],'steps':[]}),dict(play={**base['play'],'steps':[dict(do='Save',why='x '*200,urgent=True)]*4}),dict(ready=None),dict(rows=dict(carry=[],tank=[])),dict(choice=None,crowded=[])):show(**k);assert tops()==a,(k,tops(),a)
    # a full disk is said at the top
    show(rec=dict(now=False,on=True,full=True,matches=3,kept=3,mb=9,pictures=0,saved=None));assert 'Disk nearly full' in pg.inner_text('#status')
    assert 'last 10' not in html
    assert not er,er
print('CHOICE UI OK',flush=True);os._exit(0)
