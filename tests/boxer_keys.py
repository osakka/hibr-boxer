#!/usr/bin/env python3
"""Real key releases in a Boxer game window (hibr 0.99.466 and a terminal that reports them): the terminal here is a Term that
answers the kitty keyboard protocol's query and sends press, repeat and release events. The test core draws a red square for
every key that is down, so the red on the screen counts the keys held in the core. A tap first (a key pressed and released) is
how the window learns the terminal reports releases (the desktop's DT_PHASEWIN does not reach an app's process); after it two
keys pressed are two keys down and stay down past the hold time, and lifting one leaves the other down. A window that has seen
no release holds a press for Key Held ms, and so does a terminal that sends no key events."""
import os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIBR_TREE = os.environ.get("HIBR_TREE", os.path.join(ROOT, "..", "hibr"))
sys.path.insert(0, os.path.join(HIBR_TREE, "tests"))
os.environ["HIBR_MODPATH"] = HIBR_TREE + "/build/mods:" + ROOT + "/build"
import screen as sx
from screen import Term, check, report, load

D = tempfile.mkdtemp(prefix="hibr-boxer-keys-")
import atexit
atexit.register(lambda d=D: shutil.rmtree(d, True))
CORE = ROOT + "/build/testcore.so"
RETRO = ROOT + "/build/retro.so"
DESK = HIBR_TREE + "/programs/desktop/desktop.hibr"
if not (os.path.exists(CORE) and os.path.exists(RETRO)):
    sys.exit("run make first")

BXDATA = sx.install(["boxer"], os.path.join(D, "bxdata"), local={
    "apps/Games/boxer.hibr": ROOT + "/apps/Games/boxer.hibr",
    "apps/boxerplay.hibr": ROOT + "/apps/boxerplay.hibr",
    "control-panel/boxerset.hibr": ROOT + "/control-panel/boxerset.hibr"})
box = os.path.join(D, "Test Game.boxer")
os.makedirs(box + "/engine")
os.makedirs(box + "/drives/c/GAME")
open(box + "/drives/c/GAME/RUN.EXE", "w").write("x")
open(box + "/engine/dosbox.conf", "w").write("[cpu]\ncycles=max\n")
open(box + "/boxer.json", "w").write('{"boxer":1,"title":"Test Game","engine":"dosbox","launch":{"program":"C:\\\\GAME\\\\RUN.EXE"},'
                                     '"display":{"aspect":"4:3"}}')
ENV = {"XDG_RUNTIME_DIR": D, "HIBR_RETRO_AUDIO": "none", "BP_CORE": CORE, "BP_SYS": D + "/sys", "BX_CAPTURE": "seamless",
       "BX_CONFIRM": "off", "BX_MOUSE": "direct", "BX_MOUSEV": "2", "XDG_CACHE_HOME": D + "/cache", "XDG_DATA_HOME": BXDATA,
       "HIBR_MODPATH": os.environ["HIBR_MODPATH"]}


def session(caps):
    p = sx.scratch("boxer-keys.hibr")
    open(p, "w").write("%s. %s\ndt_apps\ndt_open\nBID := dt_launch boxerplay \"%s\"\ndt_run\ndt_close\n" % (load("console", RETRO), DESK, box))
    kw = dict(cellw=8, cellh=16, caps=caps) if caps else {}
    t = Term(p, rows=26, cols=82, settle=1.0, env=ENV, **kw)
    for _ in range(40):
        t.collect(0.25)
        if "\u2580" in t.screen().text():
            break
    t.collect(3.0)
    return t


def reds(sc):
    n = 0
    for r in range(3, 14):
        for c in range(3, 40):
            st = sc.style(r, c)
            for v in (st.get("fg"), st.get("bg")):
                if v and int(v[1:3], 16) > 150 and int(v[3:5], 16) < 90 and int(v[5:7], 16) < 120:
                    n += 1
    return n


t = session(["kbd"])
t.send(b"\x1b[97;1:1u")
t.collect(0.3)
t.send(b"\x1b[97;1:3u")
t.collect(0.8)
t.send(b"\x1b[1;1:1D")
t.collect(1.0)
one = reds(t.screen())
t.send(b"\x1b[1;1:1C")
t.collect(1.0)
two = reds(t.screen())
t.send(b"\x1b[1;1:3D")
t.collect(1.0)
left_up = reds(t.screen())
t.send(b"\x1b[1;1:3C")
t.collect(1.0)
none = reds(t.screen())
t.close()
check("with key releases a key pressed stays down past the hold time", one > 0, (one, two, left_up, none))
check("two keys pressed are two keys down", one > 0 and two == 2 * one, (one, two))
check("lifting one of them leaves the other down", one > 0 and left_up == one, (one, left_up))
check("and lifting that one lets all go", none == 0, none)

t = session(["kbd"])
t.send(b"\x1b[1;1:1D")
t.collect(0.8)
t.send(b"\x1b[1;1:3D")
t.collect(0.8)
check("a press before any release has been seen is held for the hold time and then let go (a window's first key)", reds(t.screen()) == 0, reds(t.screen()))
t.close()

t = session(None)
t.send(b"\x1b[D")
t.collect(1.0)
check("a terminal with no key events holds a press for the hold time and then lets go", reds(t.screen()) == 0, reds(t.screen()))
t.close()

shutil.rmtree(D, True)
report()
