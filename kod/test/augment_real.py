import sys;sys.path.insert(0,"/home/claude")
exec(open("/home/claude/test/scout_real.py").read().split("for n,i,want")[0])
G=win("60b4ad54-image.png",656,36,2576,1116)
st["augments"].update({n:{"desc":"","traits":["Rock"] if n=="Rock All Nite" else []} for n in("Cooking Pot","Rock All Nite","Armor Stand")});rd=W.Reader(st)
for s in(1,.7,.5):
    j=G.resize((int(G.width*s),int(G.height*s)),Image.LANCZOS);assert W.viewing(np.asarray(j))==(False,None);assert len(rd.read_augments(j))==3,s
for lock in(None,"Malzahar Reroll"):
    g=W.Game(st);w=W.Watcher(g,"/tmp/x/debug");g.gold=8;g.level=3;g.locked=lock
    for k in range(9):w.step(G,rd,k)
    v=T.view(st,g,w);n=lambda i:st["items"][i]["name"];print(v["comps"][0]["name"],v["play"]["steps"],v["play"]["gold"])
    assert [s["do"] for s in v["play"]["steps"]]==["Pick Armor Stand" if lock else "Pick Rock All Nite"] and "Then" not in v["play"]["steps"][0]["why"]
    for b in v["board"]:print("  ",b["id"],"tank" if b["tank"] else "",[n(p["item"]) for p in v["units"].get(b["id"],[])])
    assert [b["id"] for b in v["board"] if b["tank"]]==["Gragas"] and [n(p["item"]) for p in v["units"]["Gragas"]][0]=="Gargoyle Stoneplate"
g.augments=[];g.stage=(2,1);assert T.view(st,g,w)["play"]["steps"][0]["do"]!="Pick Armor Stand"
print("AUGMENT REAL OK")
