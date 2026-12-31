import sys,time
sys.path.insert(0,'/home/claude')
src=open('/home/claude/test/run_test.py').read().split("ids = {r:")[0].replace("from playwright.sync_api import sync_playwright","")
exec(src)
b=[{"Trait1":4,"Class1":2},{"Trait3":4}]
t=time.time();r=T.open_comps(st,{"TFT99_C2":3},b);print("real-size %.2fs"%(time.time()-t))
for c in r:print(c["open"],[(x["count"],x["name"]) for x in c["traits"]],len(c["units"]),c["items"])
assert r[0]["open"]
