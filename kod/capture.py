"""Pictures of one window, also when other windows cover it (Windows Graphics
Capture, what OBS uses). Windows draws the picture; nothing goes into the game.

Only an extra way of looking: whenever it has nothing to give, the caller reads
the screen as before."""
import ctypes
import threading
import time

import cv2
import numpy as np
from PIL import Image

EVERY = .07        # seconds between two pictures kept
FIRST = 1.5        # how long a new session may take to give its first one
BLACK = 5          # only black for this long: this way doesn't work here
RETRY = 60         # then try it again this much later
# draw_border=False takes the yellow frame away. Windows 10 can't, so the last try keeps it
TRIES = ({"draw_border": False, "minimum_update_interval": int(EVERY * 1000)},
         {"draw_border": False}, {})


class Picture:
    """One look at the window, shared by everybody who reads it. An Image of PIL makes a copy of all its
    pixels each time somebody looks at them; this is the one array, and only cut pieces become an Image."""

    def __init__(self, a):
        self.a = a
        self.a.flags.writeable = False
        self.height, self.width = a.shape[:2]
        self.size = self.width, self.height

    @property
    def __array_interface__(self):
        return self.a.__array_interface__

    def crop(self, box):
        x0, y0, x1, y1 = box
        if 0 <= x0 < x1 <= self.width and 0 <= y0 < y1 <= self.height:
            return Image.fromarray(self.a[y0:y1, x0:x1])
        return self.convert().crop(box)          # over the edge: black there, as always

    def convert(self, mode="RGB"):
        return Image.fromarray(self.a).convert(mode)

    def save(self, *what, **how):
        self.convert().save(*what, **how)


def picture(bgra):
    """From what Windows gives: blue, green, red and one nobody needs."""
    return Picture(cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGB))


class Behind:
    def __init__(self):
        try:
            from windows_capture import WindowsCapture
        except Exception:            # not installed, or an old Windows
            WindowsCapture = None
        self.lib = WindowsCapture
        self.lock = threading.Lock()
        self.handle = self.control = self.frame = None
        self.at = self.off = 0.0
        self.black = None            # since when the pictures have been black
        self.options = None          # the settings that worked on this computer
        self.error = "" if WindowsCapture else "windows-capture is not installed"

    def start(self, handle):
        self.stop()
        for options in ([self.options] if self.options is not None else TRIES):
            try:
                cap = self.lib(cursor_capture=False, window_hwnd=handle, **options)
                got = threading.Event()

                def on_frame_arrived(frame, control, cap=cap, got=got):
                    now = time.time()
                    if self.handle != handle or now - self.at < EVERY * .8:
                        return
                    picture = frame.frame_buffer.copy()      # only valid in here
                    with self.lock:
                        self.frame, self.at = picture, now
                    got.set()

                def on_closed(cap=cap):
                    self.handle = None

                cap.event(on_frame_arrived)
                cap.event(on_closed)
                self.handle, self.frame, self.at = handle, None, 0.0
                control = cap.start_free_threaded()
                end = time.time() + FIRST
                while not got.wait(.02) and time.time() < end and not control.is_finished():
                    pass
                if got.is_set():
                    self.control, self.options, self.error = control, options, ""
                    return True
                if control.is_finished():
                    control.wait()                           # raises what went wrong
                control.stop()
                self.error = "no picture arrived"
            except Exception as e:
                self.error = str(e)
        self.handle, self.off = None, time.time() + RETRY
        return False

    def stop(self):
        control, self.control, self.handle, self.frame = self.control, None, None, None
        self.black = None
        if control:
            try:
                control.stop()
            except Exception:
                pass

    def grab(self, handle, offset, size):
        """The inside of the window as a picture, or None. offset: where the
        inside starts within what Windows captures (title bar and edge)."""
        if not self.lib or time.time() < self.off:
            return None
        if handle != self.handle and not self.start(handle):
            return None
        with self.lock:
            frame = self.frame
        (x, y), (w, h) = offset, size
        if frame is None or x < 0 or y < 0 or frame.shape[1] < x + w or frame.shape[0] < y + h:
            return None              # in the middle of a change of size
        part = frame[y:y + h, x:x + w, :4]
        if part[::16, ::16, :3].max() < 8:
            self.black = self.black or time.time()
            if time.time() - self.black > BLACK:
                self.stop()
                self.off, self.error = time.time() + RETRY, "only black pictures"
            return None
        self.black = None
        return picture(part)


def inside(u, handle, client_x, client_y):
    """Where the window's inside starts, counted from what Windows captures."""
    from ctypes import wintypes
    r = wintypes.RECT()
    dwm = ctypes.WinDLL("dwmapi")
    dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    if dwm.DwmGetWindowAttribute(handle, 9, ctypes.byref(r), ctypes.sizeof(r)):    # the visible frame
        return None
    return client_x - r.left, client_y - r.top
