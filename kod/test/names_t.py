"""Version 31: Vi has a face of her own, an item keeps its champion into the next round, and a spare copy is named."""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,looks,coach,inspect
import faces
f=faces.Faces();assert f.knows("Vi") and f.knows("Locke") and f.knows("Zeri") and not f.knows("Pyke")
class G:build_shown=None;build_since={};leaving=set()
g=G();board=[{"id":u,"items":[]} for u in("K'Sante","Sett")];C={"G":1,"T":1};may=lambda p:True
p=lambda u:[{"unit":u,"item":"GT"}]
assert T.steady_build(g,p("K'Sante"),board,C,((("G",1),("T",1)),(4,5),None),may)[0]["unit"]=="K'Sante"
assert T.steady_build(g,p("Sett"),board,C,((("G",1),("T",1)),(4,6),None),may)[0]["unit"]=="K'Sante"
board[1]["carry"]=True
assert T.steady_build(g,p("Sett"),board,C,((("G",1),("T",1)),(5,1),None),may)[0]["unit"]=="Sett"
assert "Olaf" in coach.from_bench({"who":None,"again":"Olaf"})[0]
print("NAMES31 OK")
