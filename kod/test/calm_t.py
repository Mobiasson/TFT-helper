"""Version 26: names I can't have, health, a best board and item tips that stay, no items nobody can use."""
import sys,time,json,threading,urllib.request;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/home/claude")
import tft_helper as T,watcher as W
from http.server import ThreadingHTTPServer
T.CACHE="/tmp/none_calm.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();C=st["champions"]
clock=[1e9];W.time=type("t",(),{"time":staticmethod(lambda:clock[0]),"sleep":time.sleep})
bar=lambda k,seat,far=.5:{"name":k,"stars":1,"seat":seat,"x":.1*(seat or 0),"y":.5,"isnt":set(),"far":far}
# somebody never bought, never for sale: only a clear match counts, and never who has to be unlocked
def believed(k,far,secs=20,sale=()):
    g=W.Game(st);g.stage,g.level=(3,2),5;g.on_sale|=set(sale)
    for i in range(int(secs/.25)):
        clock[0]=1e9+i*.25;out=g._odd([bar(k,0,far)],clock[0])
    return out[0]["name"]==k
free=next(k for k in C if not C[k].get("unlock"));shut=next(k for k in C if C[k].get("unlock"))
assert not believed(free,.9) and believed(free,.5) and believed(free,.9,sale=[free])
assert not believed(shut,.5) and not believed("Ashe",.9);print("NAMES OK")
# a covered digit is no damage, a real loss is
g=W.Game(st);g.stage=(4,1)
for h,want in((66,66),(6,66),(54,54),(4,54),(41,41)):
    for i in range(12):g.see_health(h)
    assert g.health==want,(h,g.health,want)
print("HEALTH OK")
# the best board stays while nothing changes, and moves at once with a new shop or round
a,b,c,d=list(C)[:4];g=W.Game(st)
def R(put,out,field=(a,b),mine=(a,b,c,d)):
    team=sorted(set(field)-set(out)|set(put));return dict(team=team,put=list(put),out=list(out),buy=[],own={},next=[],gain=[],lose=[],near=None,weighed=(2,0),left=10,field=sorted(field),mine=sorted(mine),dark=0,exact=True)
s1=(("x",)*5,5,(3,2));s2=(("y",)*5,5,(3,2));shut_=((None,)*5,5,(3,2));P=lambda new,t,s=s1:T.steady_board(g,new,t,s,st)["put"]
assert P(R([c],[a]),0)==[c];assert P(R([d],[a]),.5)==[c] and P(R([c],[a]),1)==[c] and P(R([d],[a]),1.2)==[c] and P(R([d],[a]),2)==[c]
assert P(R([d],[a]),2.8)==[d],"the better one never came"
assert P(R([c],[a]),3,s2)==[c],"a new shop counts at once"
assert P(R([d],[a]),4,shut_)==[c] and P(R([d],[a]),9,shut_)==[c],"the shop folds away for a fight"
assert P(R([d],[a],(b,c)),10,shut_)!=[c],"he did it: the tip has to go"
# somebody on it can't be named for a moment, or it is no time for a swap: the picture stays, only the tip goes
g=W.Game(st);T.steady_board(g,R([c],[a]),0,s1,st)
for new in({**R([],[]),"held":True},{**R([],[],field=(b,)),"dark":1,"exact":False}):
    x=T.steady_board(g,new,9,s1,st);assert set(x["team"])=={b,c} and x["cross"]==[a] and not x["put"] and not x["out"],x
# whom I no longer see on the bench is gone from the tip at once
g=W.Game(st);T.steady_board(g,R([c],[a]),0,s1,st);assert T.steady_board(g,{**R([],[]),"rest":[d]},.5,s1,st)["put"]==[c]
g.face_gone[c]=0;assert T.steady_board(g,R([],[]),.6,s1,st)["put"]==[]
# whom to buy stays in the picture while the shop is folded away, as a card and not as a tip
g=W.Game(st);n={**R([],[]),"purse":50};T.steady_board(g,{**n,"team":[a,b,"Taric"],"buy":[{"id":"Taric","n":1,"why":"x"}]},0,s1,st)
x=T.steady_board(g,n,30,shut_,st);assert "Taric" in x["team"] and x["cards"]==["Taric"] and not x["buy"],x
x=T.steady_board(g,{**n,"mine":sorted((a,b))},31,shut_,st);assert "Taric" not in x["team"]
print("BOARD OK")
# item tips stay with the same components
g=W.Game(st);B=[{"id":a,"items":[]},{"id":b,"items":[]}];p,q={"item":"BL","unit":a},{"item":"BL","unit":b};ok=lambda x:True;sc=((("B",1),("L",1)),(3,2),None)
sb=lambda plan,parts={"B":1,"L":1},s=sc,may=ok:T.steady_build(g,plan,B,parts,s,may)
assert sb([p])==[p] and sb([q])==[p] and sb([])==[p] and sb([q],may=lambda x:x["unit"]!=a)==[q]
sb([p],s=(sc[0],(3,3),None));assert sb([q],s=(sc[0],(3,5),None))==[q];print("ITEMS STAY OK")
# Evenshroud and Ionic Spark only with a carry of that damage in the comp I locked
goal=lambda u:{"carry":u,"builds":{u:[]}}
ad,ap=(next(k for k in C if C[k]["role"].startswith(r)) for r in("ad","ap"))
assert T.shredders(st,goal(ad),True)=={"RN"} and T.shredders(st,goal(ap),True)=={"NG"} and T.shredders(st,goal(ad),False)=={"NG","RN"}
less=T.without(st,frozenset({"NG","RN"}));assert not any({"NG","RN"}&set(x) for x in less["best"].values()) and T.without(st,frozenset()) is st
# the window can still be loaded afterwards
w=W.Watcher(g,"/tmp/x/debug");T.view(st,g,w);srv=ThreadingHTTPServer(("127.0.0.1",8874),T.make_handler(st,g,w,8874));srv.polled=srv.opened=False
threading.Thread(target=srv.serve_forever,daemon=True).start()
path="/api/static"
assert json.load(urllib.request.urlopen("http://127.0.0.1:8874"+path))["champions"];print("SHREDDERS OK")
print("CALM OK");import os;os._exit(0)
