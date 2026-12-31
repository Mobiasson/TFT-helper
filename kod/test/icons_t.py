import sys,time,random;sys.path.insert(0,"/home/claude")
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from icons_try import *
    import icons as I
c=cv2.imread("/mnt/user-data/uploads/69ad1a5b-image.png")
art={"c"+k:c[327:363,x+4:x+39] for k,x in zip("BWRTVNGL",[3,53,102,152,201,251,301,350])}
art.update({names[n]:t for n,t in tp.items()})
ic=I.Icons(art)
if __name__=="__main__":
    assert ic.ready and len(ic.keys)==44
    for s,im in shots.items():
        for W in(2560,1856,1400,1200,960):
            j=cv2.resize(im,(W,W*im.shape[0]//im.shape[1]),interpolation=cv2.INTER_AREA)
            t=time.time();b=ic.bench(j);t1=time.time();e=ic.equipped(j);e=e[0];print(s,W,b[:4],e,"%.2fs %.2fs"%(t1-t,time.time()-t1))
            if s=="user":assert b==["?"]+[None]*9
            if s=="ref":assert b[2]=="cN" and I.components(b)=={"N":1}
    f=cv2.imread("/mnt/user-data/uploads/f740f3ed-image.png");k=f.shape[1]/2576;f=f[:int(1046*k),int(706*k):int(2562*k)]
    print("carousel:",ic.bench(f),ic.equipped(f))
    # all 44 icons drawn into the real bench at real size, with noise
    random.seed(1);bad=0;n=0
    for W in(2560,1856,1200):
        base=cv2.resize(shots["user"],(W,W*9//16),interpolation=cv2.INTER_AREA)
        for r in range(6):
            j=base.copy();want=random.sample(list(art),8)+[None]*2
            for q,kk in enumerate(want):
                if not kk:continue
                h,w=j.shape[:2];x,y=I.SLOT[0]*w,(I.SLOT[2]+q*I.SLOT_STEP)*h;sx,sy=int((I.SLOT[1]-I.SLOT[0])*w),int((I.SLOT[3]-I.SLOT[2])*h)
                m=max(1,round(sx*.07));j[int(y)+m:int(y)+sy-m,int(x)+m:int(x)+sx-m]=cv2.resize(ic.art[kk],(sx-2*m,sy-2*m),interpolation=cv2.INTER_AREA)
            j=cv2.GaussianBlur(j,(3,3),.5);got=ic.bench(j);n+=8;bad+=sum(a!=b for a,b in zip(want,got))
            if want!=got:print(W,[(a,b) for a,b in zip(want,got) if a!=b])
    print("bench icons wrong:",bad,"of",n);assert bad==0;print("ICONS OK")
