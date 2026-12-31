files={n:open(n,encoding='utf-8').read() for n in ('tft_helper.py','watcher.py','set19.py','meta.py','coach.py','icons.py','lineup.py','augments.py','fit.py','suits.py','pros.py','recorder.py','faces.py','looks.py','pro_path.py','pro_path.json','ui.html','requirements.txt')}
head='@(for %%p in (py.exe python.exe) do @if not "%%~$PATH:p"=="" (("%%p" -x "%~f0" %* || pause) & exit /b)) & echo Python was not found. Install it from python.org, then run this again. & pause & exit /b\n'
body='''# TFT Item Helper: installs itself to a private folder, then starts.
import os, subprocess, sys, venv
FILES = {
%s}

def main():
    if sys.version_info < (3, 10):
        return "Python 3.10 or newer is needed. Get it from python.org."
    base = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "TFTItemHelper")
    os.makedirs(base, exist_ok=True)
    for name, text in FILES.items():
        with open(os.path.join(base, name), "w", encoding="utf-8") as f:
            f.write(text)
    env = os.path.join(base, ".venv")
    py = os.path.join(env, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    ready = os.path.join(env, "ready")
    if not os.path.exists(ready):
        print("First start: installing, takes a few minutes...", flush=True)
        venv.create(env, with_pip=True, clear=True)
        r = subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                            "-r", os.path.join(base, "requirements.txt")])
        if r.returncode:
            return "Install failed, see the message above."
        open(ready, "w").close()
    try:
        return subprocess.run([py, os.path.join(base, "tft_helper.py"), *sys.argv[1:]], cwd=base).returncode
    except KeyboardInterrupt:
        pass

sys.exit(main())
''' % ''.join(f'    {k!r}: {ascii(v)},\n' for k,v in files.items())
open('out/TFT-Item-Helper.bat','w',encoding='ascii',newline='\r\n').write(head+body)
