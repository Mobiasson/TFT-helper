import sys,time;sys.path.insert(0,"/home/claude")
import watcher as W
from PIL import Image
N="Rival Rapidfire Fae Juggernaut Vanguard Primal Elderwood Solar Defender Spellweaver Blossom Inferno Summoner|Bounty Seeker|Emerald Aspect|Greenfather|Old Growth|Executioner|Brawler"
tr=[t for p in N.split("|")[:1] for t in p.split()]+N.split("|")[1:]
ch=["Caitlyn","Alistar","Kobuko","Kayle","Karma","Fiddlesticks","Warwick","Veigar","Teemo"]
st={"traits":{t:[2] for t in tr},"champions":{c:{"name":c,"traits":["Fae"]} for c in ch},"augments":{}}
r=W.Reader(st);B="/tmp/ref1/r/"
for f in ("docs/images/live-diagnostic-set18.png","backend/_debug/diagnose_20260904_020107.png","backend/fixtures/set18_trait_panel_standard.png"):
    im=Image.open(B+f).convert("RGB")
    for w in (2560,1856,1100):
        i=im.resize((w,w*9//16),Image.LANCZOS);r.shop_row=None;t=time.time()
        print(w,r.read_traits(i),r.read_shop(i),r.read_stage(i),[n for n,_ in r.read_players(i)],"%.1fs"%(time.time()-t))
