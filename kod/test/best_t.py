"""Best board and item rules of version 30."""
import sys,os,tempfile;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,lineup as L
T.CACHE=tempfile.mkdtemp()+"/r.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static()
# 16:27, 1-3: a 2-star Kennen isn't swapped for a 1-star Zoe
r=L.advise(st,{"Kennen":3,"Gnar":1,"Taric":1},{},["Zoe"],3,8,{},[],[],2,False)
assert not any("Kennen" in b["why"] for b in r["buy"]),r["buy"]
assert L.worth({"cost":1},3)>L.worth({"cost":1},1)+1.5
# an unowned outsider's spare copy costs no interest
r=L.advise({**st,"aim":L.AIMED},{"Kayn":1,"Leona":3,"Alune":1,"Sett":3},{},["Kayn"],4,20,{},["Leona","Alune","Sett","Aphelios"],[],4,False)
assert not r["buy"],r["buy"]
print("BEST OK")
