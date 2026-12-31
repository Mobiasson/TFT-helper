import sys,ctypes;sys.path.insert(0,"/home/claude")
import watcher as W
W_LIST={11:("Some game","OddClass",1856,1046),12:("TFT Item Helper","Chrome_WidgetWin_1",440,900)}
class F:
    def __init__(s,f):s.f=f
    def __call__(s,*a):return s.f(*a)
class U: pass
u=U()
def text(i):
    def f(h,b,n):b.value=W_LIST[h][i];return 1
    return f
def rect(h,r):r._obj.right,r._obj.bottom=W_LIST[h][2:];return 1
def enum(cb,l):
    for h in W_LIST:
        if not cb(h,l):break
    return 1
for n,f in dict(EnumWindows=enum,GetWindowThreadProcessId=lambda *a:1,IsWindow=lambda h:h in W_LIST,IsWindowVisible=lambda h:1,IsIconic=lambda h:0,GetWindowTextW=text(0),GetClassNameW=text(1),GetClientRect=rect,ClientToScreen=lambda *a:1,GetForegroundWindow=lambda:11,GetAsyncKeyState=lambda k:0).items():setattr(u,n,F(f))
ctypes.WinDLL=lambda *a,**k:u;ctypes.WINFUNCTYPE=ctypes.CFUNCTYPE
W.Window.exe=lambda s,h:{11:EX[0]}.get(h,"msedge.exe")
EX=["odd.exe"]
import mss;mss.MSS=lambda:None
import tempfile,os,time
d=tempfile.mkdtemp();w=W.Watcher(None,d+"/debug");x=W.Window(w)
assert x.find() is None;print(w.windows)
w.choose(w.windows[0]["id"]);assert x.find()==11 and not w.windows
assert W.Window(W.Watcher(None,d+"/debug")).find()==11          # remembered
EX[0]="TFT.exe"
assert W.Window(W.Watcher(None,tempfile.mkdtemp()+"/debug")).find()==11
print("window detection + picker OK")
