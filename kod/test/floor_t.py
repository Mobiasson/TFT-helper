"""No stored face may look like the empty floor of the board: it would then be named wherever nobody or somebody unknown stands."""
import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import numpy as np
from faces import *
import faces as M
fs=Faces(None).faces
rng=np.random.default_rng(1)
floor=np.broadcast_to(STONE,(HEIGHT,711,3)).astype(np.float32)+rng.normal(0,4,(HEIGHT,711,3)).astype(np.float32)
F=Faces(None);bad=[(round(d,2),n) for x,y in ((-.36,.55),(0,.35),(.4,.45)) for d,n in F.rank(floor,x,y,None)[:3] if d<SURE]
assert not bad,bad
again=unpack(pack(fs));assert all(abs(a.floor-b.floor)<.002 and a.name==b.name for a,b in zip(fs,again))
assert sum(f.floor>1 for f in fs)>10
print("floor ok",len(fs),"faces")
