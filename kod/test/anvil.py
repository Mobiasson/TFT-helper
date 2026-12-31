"""Anvils: seen and read on every recorded one, and the pick fits the comp, the components and who will wear it."""
import os,sys;sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import tft_helper as T,watcher as W
import numpy as np
from PIL import Image
T.CACHE="/tmp/none_anvil.json";T.fetch_riot=lambda:{"img":{},"augments":{}}
st=T.load_static();bad=[]
def ok(what,yes):
    if not yes:bad.append(what);print("FAILED",what)
HOME="/home/claude";pic=lambda a:Image.open(f"{HOME}/m{a.split('/')[0]}/{int(a.split('/')[1]):05}.jpg").convert("RGB")
if os.path.exists(HOME+"/m8/00030.jpg"):
    rd=W.Reader(st)
    for a,want in {"1/56":"Giant's Belt|Needlessly Large Rod|B.F. Sword|Recurve Bow","2/139":"Negatron Cloak|Needlessly Large Rod|Chain Vest",
            "4/23":"Infinity Force|Lightshield Crest|Zhonya's Paradox|Wit's End","6/386":"Quicksilver|Bramble Vest|Kraken's Fury|Archangel's Staff|Crownguard",
            "5/208":"Radiant Infinity Edge|Radiant Archangel's Staff|Radiant Steadfast Heart|Radiant Jeweled Gauntlet|Radiant Titan's Resolve",
            "8/31":"Recurve Bow|Sparring Gloves|Needlessly Large Rod|Giant's Belt"}.items():
        for size in (None,(1152,648),(2560,1440)):
            i=pic(a) if not size else pic(a).resize(size)
            ok(f"{a} {size} is an anvil",W.choosing(np.asarray(i)));got=rd.read_choice(i);ok(f"{a} {size} {got}",got==want.split("|"))
    for a in ("8/29","8/33","2/136","5/207","9/117","4/25","1/58","6/200"):ok(a+" is no anvil",not W.choosing(np.asarray(pic(a))))
# what the panel says goes at once, and never touches the augment cards
g=W.Game(st);w=W.Watcher(g,"/tmp/x_anvil/debug");w.status,w.reading="Reading TFT",True
g.see_anvil(["Chain Vest","Recurve Bow"]);ok("shown at once",g.augments==["Chain Vest","Recurve Bow"]);g.see_anvil(None);ok("gone at once",g.augments==[])
g.see_augments(["Time Skip","Portable Forge"]);g.see_anvil(None);ok("augment cards stay",len(g.augments)==2)
def pick(offered,comp,units,parts,bench=(),stage=(3,2)):
    with g.lock:
        g.units.clear();g.picks={};g.second={};g.locked=comp;g.level,g.stage,g.xp,g.gold,g.health=6,stage,(6,36),30,80;g.build_shown=None;g.bench_try=list(bench)
    for k,(n,i) in units.items():g.add_unit(k,True);g.units[k].update(count=n,items=list(i),manual=False)
    g.team=set(units);g.components=dict(parts);g.see_anvil(offered);v=T.view(st,g,w);s=v["play"]["steps"][0];ok("the pick is the one step",s["do"]=="Pick "+v["augments"][0]["name"])
    print(s["do"],"|",s["why"]);return s["do"][5:],s["why"],v
V="Viego Slayer Reroll";U={"Viego":(3,["BL"]),"Sett":(3,["VN"]),"Kayn":(3,[])};C=["Chain Vest","Sparring Gloves","Needlessly Large Rod","Tear of the Goddess"]
a,y,_=pick(C,V,U,{"T":1});ok("finishes the carry's item",a=="Sparring Gloves" and "Finishes Hand of Justice for Viego, with your Tear" in y)
a,y,_=pick(C,V,U,{"T":1,"L":1});ok("not the half of what he can already build",a!="Sparring Gloves")
a,y,_=pick(["Hand of Justice","Rabadon's Deathcap","Dragon's Claw"],V,U,{});ok("a finished item for the carry",a=="Hand of Justice" and "For Viego" in y)
a,y,_=pick(["Hand of Justice","Warmog's Armor","Rabadon's Deathcap"],V,U,{},["TL"]);ok("not the one that lies on his bench",a!="Hand of Justice")
a,y,v=pick(["Ionic Spark","Rabadon's Deathcap","Edge of Night"],V,U,{"B":1});ok("no Ionic Spark without a magic damage carry",a=="Edge of Night" and v["augments"][-1]["name"]=="Ionic Spark")
a,y,_=pick(["Slayer Emblem","Rock Emblem","Jazz Emblem"],V,U,{});ok("the emblem of his comp",a=="Slayer Emblem")
a,y,_=pick(["Hellfire Hatchet","Eternal Pact","Horizon Focus"],"Renegade Graves",{"Graves":(3,["BG"]),"Taric":(3,["NG"])},{});ok("the artifact pros put on Graves",a=="Hellfire Hatchet" and "Graves" in y)
a,y,_=pick(["Hand of Justice","Edge of Night","Warmog's Armor"],V,{"Viego":(3,["BL","TL","BV"]),"Sett":(3,["VN"])},{});ok("never for somebody who is full",a=="Warmog's Armor" and "Viego" not in y)
import random
random.seed(1);names=[*(x["name"] for x in st["items"].values()),*(x["name"] for x in st["components"].values()),*st["specials"]]
for n in range(300):
    c=random.choice(st["meta"]);us=random.sample([u["id"] if isinstance(u,dict) else u for u in c["units"]],min(4,len(c["units"])))+random.sample(list(st["champions"]),2)
    k=random.choice([[x["name"] for x in st["components"].values()],[x["name"] for x in st["items"].values()],*[[s["name"] for s in st["specials"].values() if s["kind"]==q] for q in("artifact","radiant","emblem")]])
    sys.stdout=open(os.devnull,"w");a,y,v=pick(random.sample(k,min(4,len(k))),random.choice([c["name"],None]),{u:(random.choice([1,3]),random.sample(list(st["items"]),random.randint(0,3))) for u in us},{q:random.randint(0,2) for q in random.sample(list(st["components"]),3)});sys.stdout=sys.__stdout__
    for u,b in {b["id"]:b for b in v["board"]}.items():
        if len(b["items"])>=3 and " for "+u+"," in y+",":bad.append(("full",u,y));print("FAILED full",u,b["items"],a,y)
print("\n".join(map(str,bad)) if bad else "ANVIL OK");os._exit(bool(bad))
