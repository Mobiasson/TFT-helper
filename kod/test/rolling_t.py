"""A roll once begun isn't called off for level 9 out of nowhere, a hidden flame ends no streak, an unclear face gets no tip."""
import sys,os,tempfile;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,watcher as W,coach
T.CACHE=tempfile.mkdtemp()+"/r.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static();clk=[1000.0];W.time.time=lambda:clk[0]
g=W.Game(st)
for n in(2,2):g.see_streak(n)
assert g.streak==2
for _ in range(8):clk[0]+=1;g.see_streak(0)
assert g.streak==2,"a covered flame ended the streak"
g.see_streak(2);clk[0]+=30;g.see_streak(0);g.see_streak(0);assert g.streak==2
for _ in range(14):clk[0]+=1;g.see_streak(0)
assert g.streak==0;g.see_streak(-1);g.see_streak(-1);assert g.streak==-1
# an unclear face: counted, no tip; a clear one or a purchase settles it
def look(far,sec=16):
    for _ in range(sec):
        clk[0]+=1;g.see_faces([{"name":"Sett","stars":1,"seat":None,"x":0,"y":.3,"isnt":set(),"far":.3},{"name":"Viego","stars":1,"seat":0,"x":-.5,"y":.65,"isnt":set(),"far":far}],clk[0])
g=W.Game(st);g.owner="me";g.level=1;g.stage=(4,5);g.seats={0:.65};g.on_sale.add("Viego");g.on_sale.add("Sett")
look(.8);assert "Viego" in g.units and "Viego" in g.unsure_of(clk[0]),(g.units,g.dim)
look(.5);assert "Viego" not in g.unsure_of(clk[0])
g.dim.add("Viego");g.add_unit("Viego");assert not g.dim
print("ROLLING OK")
