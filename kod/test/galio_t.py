"""A champion the locked comp still lacks gets a buy tip when he costs no interest (match 2026-12-27 1627, 2-7)."""
import sys,os,tempfile;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,lineup as L
T.CACHE=tempfile.mkdtemp()+"/r.json";T.fetch_riot=lambda:{"img":{},"augments":{}};st=T.load_static()
goal=["Kayle","Olaf","Bard","Galio","Swain","Locke","Mel","Yorick"]
def buys(gold,aim=L.AIMED,bench={},shop=["Kayn","Ziggs","Kai'Sa","Gragas","Galio"],losing=False):
    r=L.advise({**st,"aim":aim},{"Gnar":3,"Taric":3,"Olaf":2,"Karthus":2,"Samira":1},bench,shop,5,gold,{},goal,["Kayle","Olaf"],2,losing)
    return {b["id"]:b["why"] for b in r["buy"]}
for g in(53,47,58,8):assert "missing" in buys(g).get("Galio",""),(g,buys(g))
assert "missing" not in str(buys(51)) and "missing" not in str(buys(41,losing=True)),"costs interest"
assert "missing" not in str(buys(53,aim=L.AIM)),"no comp locked"
assert "missing" not in str(buys(53,bench={u:1 for u in["Annie","Elise","Ashe","Zoe","Viego","Nasus","Lillia"]})),"bench is full"
print("GALIO OK")
