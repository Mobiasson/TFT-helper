"""Records a match: pictures of the TFT window plus what the helper read and
said at that moment, so that a whole game can be replayed to find mistakes.

Everything stays on this computer, in the folder "TFT recordings" in the
user's home folder, one zip file per match. Nothing is ever sent anywhere.
Only the TFT window is pictured, and only while TFT or the helper is in front.
"""
import json
import os
import re
import shutil
import sys
import threading
import time
import zipfile

import cv2
import numpy as np

EVERY = 5            # seconds between pictures when nothing special happens
GAP = 1              # never more often than this
WIDTH = 1600         # enough to read everything
LIMIT = 150e6        # bytes per match; from half of it on, fewer pictures
FREE = 3e9           # bytes left on the disk: below that nothing more is recorded. No match is ever deleted
QUIET = 60           # a match folder nobody wrote to for this long was cut off
OVER = 120           # seconds without a board: the match is over
NAME = re.compile(r"match \d{4}-\d\d-\d\d \d{4}(?: \d)?")


class Recorder:
    def __init__(self, watcher, snapshot, extras=(), folder=None, version=None):
        """snapshot() returns the state the window shows. extras: files or
        folders worth having along when replaying (icons, augment names)."""
        self.version = version
        self.watcher, self.snapshot, self.extras = watcher, snapshot, extras
        self.folder = folder or os.path.join(os.path.expanduser("~"), "TFT recordings")
        self.off = os.path.join(os.path.dirname(watcher.debug_dir), "recording-off")
        self.on = True                           # the window has no switch for it any more
        self.lock = threading.RLock()
        self.dir, self.saved, self.last_key, self.stage = None, None, None, None
        self.count = self.bytes = 0
        self.last = self.alive = self.swept = self.weighed = 0.0
        self.full = False                        # the disk, nearly
        self.total = self.tally()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def state(self):
        return {"on": self.on, "now": self.dir is not None, "saved": self.saved, "pictures": self.count, "full": self.full, **self.total}

    def space(self):
        """Bytes left on the disk the recordings are on."""
        path = os.path.abspath(self.folder)
        while not os.path.isdir(path) and os.path.dirname(path) != path:
            path = os.path.dirname(path)
        try:
            return shutil.disk_usage(path).free
        except OSError:
            return FREE                          # can't tell: go on

    def zips(self):
        try:
            return [os.path.join(self.folder, f) for f in os.listdir(self.folder) if f.endswith(".zip") and NAME.fullmatch(f[:-4])]
        except OSError:
            return []

    def tally(self, new=0):
        """How many matches were recorded in all, and what is still kept."""
        kept, file, before = self.zips(), os.path.join(self.folder, "matches.json"), 0
        try:
            with open(file, encoding="utf-8") as f:
                before = int(json.load(f)["matches"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
        matches = max(before + new, len(kept))
        if matches != before:
            try:
                with open(file, "w", encoding="utf-8") as f:
                    json.dump({"matches": matches}, f)
            except OSError:                      # no folder yet, or not writable
                pass
        size = 0
        for f in kept:
            try:
                size += os.path.getsize(f)
            except OSError:
                pass
        return {"matches": matches, "kept": len(kept), "mb": round(size / 1e6)}

    def toggle(self):
        self.on = not self.on
        os.makedirs(os.path.dirname(self.off), exist_ok=True)
        if self.on:
            if os.path.exists(self.off):
                os.remove(self.off)
        else:
            open(self.off, "w").close()
            threading.Thread(target=self.finish, daemon=True).start()

    def show(self):
        os.makedirs(self.folder, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(self.folder)

    def _run(self):
        while True:
            t = time.time()
            try:
                if t - self.swept > QUIET:
                    self.swept = t
                    self.leftovers()
                if t - self.weighed > 10:
                    self.weighed, self.full = t, self.space() < FREE
                self.tick(t)
            except Exception as e:               # full disk, folder gone: never stop the helper
                print(f"Recorder: {e}")
                time.sleep(10)
            time.sleep(max(.1, .4 - (time.time() - t)))

    def leftovers(self):
        """Matches that were cut off, for example by closing the console. A
        folder still in use, maybe by an older copy that is closing, is left
        alone until it has been quiet for a while."""
        if not os.path.isdir(self.folder):
            return
        for name in sorted(os.listdir(self.folder)):
            path = os.path.join(self.folder, name)
            if not NAME.fullmatch(name) or not os.path.isdir(path) or path == self.dir:
                continue
            files = [path, *(os.path.join(path, f) for f in os.listdir(path)), path + ".part"]
            if time.time() - max(os.path.getmtime(f) for f in files if os.path.exists(f)) > QUIET:
                with self.lock:
                    self.pack(path)

    def tick(self, now):
        w, g = self.watcher, self.watcher.game
        if not self.on or self.full:
            if self.full and self.dir:           # what there is of this match is kept
                self.finish()
            return
        img = w.now
        if img is None or not w.reading:
            if self.dir and now - self.alive > OVER:
                self.finish()
            return
        self.alive = now
        with g.lock:
            stage = g.stage
            key = (g.owner, stage, g.level, tuple(g.augments), g.unsure, tuple(sorted(g.my_traits.items())))
        if stage and self.stage and stage[0] == 1 and self.stage[0] > 1:
            self.finish()                        # the next match has begun
        self.stage = stage or self.stage
        if not w.front or (not stage and not self.dir) or self.bytes > LIMIT:
            return
        wait = EVERY * (1 if self.bytes < LIMIT / 2 else 3)
        if now - self.last < GAP or (key == self.last_key and now - self.last < wait):
            return
        why, self.last_key, self.last = "change" if key != self.last_key else "time", key, now
        self.save(img, why, now)

    def save(self, img, why, now):
        v = self.snapshot()
        v["comps"] = v["comps"][:3]
        g = self.watcher.game
        with g.lock:
            raw = {"traits": self.watcher.traits, "more": self.watcher.more, "names": g.names, "shop": g.shop, "stage": g.stage,
                   "level": g.level, "xp": g.xp, "gold": g.gold, "streak": g.streak, "emblems": list(g.emblems), "collab": sorted(g.collab or ()), "health": g.health, "bench": g.bench_try,
                   "equipped": g.equipped_try, "marks": g.marks_try, "augments": g.augments, "taken": g.taken.names, "bias": g.taken.bias, "blue": g.taken.blue, "away": self.watcher.away,
                   "team": sorted(g.team or []), "units": {k: {**u, "miss": g.misses[k]} for k, u in g.units.items()}}
        took, self.watcher.took = self.watcher.took, {}
        speed = {k: [round(x, 2) for x in v] for k, v in sorted(took.items())}      # [last, longest], in seconds
        speed.update(version=self.version, cores=os.cpu_count(), age=round(time.time() - getattr(img, "at", now), 2))
        a = np.asarray(img)[:, :, ::-1]
        if a.shape[1] > WIDTH:
            a = cv2.resize(a, (WIDTH, round(a.shape[0] * WIDTH / a.shape[1])), interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, 75])
        with self.lock:
            if not self.on or not ok:
                return
            if not self.dir:
                os.makedirs(self.folder, exist_ok=True)
                base = path = os.path.join(self.folder, time.strftime("match %Y-%m-%d %H%M"))
                for n in range(2, 10):
                    if not os.path.exists(path) and not os.path.exists(path + ".zip"):
                        break
                    path = f"{base} {n}"
                os.makedirs(path)
                self.dir, self.count, self.bytes, self.saved = path, 0, 0, None
            with open(os.path.join(self.dir, f"{self.count:05}.jpg"), "wb") as f:
                f.write(jpg.tobytes())
            row = {"n": self.count, "t": round(now, 2), "why": why, "size": img.size, "raw": raw, "speed": speed, "view": v}
            with open(os.path.join(self.dir, "log.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, default=str) + "\n")
            self.count += 1
            self.bytes += len(jpg) + 9000

    def finish(self):
        with self.lock:
            path, self.dir, self.last_key, self.stage = self.dir, None, None, None
            self.count = self.bytes = 0
            if path:
                self.pack(path)

    def pack(self, path):
        """Turn a match folder into one zip file, then remove the folder."""
        files = sorted(os.listdir(path))
        fresh = 0
        if len(files) > 5:                       # less is not a match
            with zipfile.ZipFile(path + ".part", "w") as z:
                for name in files:
                    z.write(os.path.join(path, name), name, zipfile.ZIP_STORED
                            if name.endswith(".jpg") else zipfile.ZIP_DEFLATED)
                for extra in self.extras:
                    if os.path.isdir(extra):
                        for name in os.listdir(extra):
                            z.write(os.path.join(extra, name), f"extra/{os.path.basename(extra)}/{name}")
                    elif os.path.exists(extra):
                        z.write(extra, "extra/" + os.path.basename(extra))
            os.replace(path + ".part", path + ".zip")
            self.saved = os.path.basename(path) + ".zip"
            fresh = 1
            print(f"Match saved: {path}.zip")
        shutil.rmtree(path, ignore_errors=True)
        self.total = self.tally(fresh)
