#!/usr/bin/env python3
"""A Boxer game window in a HELD desktop reaches a display as pixels (ADR 0050, "Pictures, by hold"): the desktop runs inside
hold, the game in a process of its own hands its frames to hold's server, and a stand-in Blit (hibr's frameserve.py) on a
display with a cell size receives them as frames while the display's terminal is told to place them. An unheld session
draws half blocks by design; this is the one that matters for a person on Blit. Modelled on hibr's tests/hostpix.py."""
import os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIBR_TREE = os.environ.get("HIBR_TREE", os.path.join(ROOT, "..", "hibr"))
sys.path.insert(0, os.path.join(HIBR_TREE, "tests"))
os.environ["HIBR_MODPATH"] = HIBR_TREE + "/build/mods:" + ROOT + "/build"
import screen
from screen import Term, check, report, load

src = open(os.path.join(HIBR_TREE, "tests", "frames.py")).read()
exec(compile(src[:src.index("# Nothing between")], "frames.py", "exec"))   # D, SLOW, blit(), lines(), wait()

FRAMESRV = os.path.join(HIBR_TREE, "tests", "frameserve.py")
CORE = ROOT + "/build/testcore.so"
RETRO = ROOT + "/build/retro.so"
DESK = HIBR_TREE + "/programs/desktop/desktop.hibr"
if not (os.path.exists(CORE) and os.path.exists(RETRO)):
    sys.exit("run make first")

BXDATA = screen.install(["boxer"], os.path.join(D, "bxdata"), local={
    "apps/Games/boxer.hibr": ROOT + "/apps/Games/boxer.hibr",
    "apps/boxerplay.hibr": ROOT + "/apps/boxerplay.hibr",
    "control-panel/boxerset.hibr": ROOT + "/control-panel/boxerset.hibr"})

box = os.path.join(D, "Held Game.boxer")
os.makedirs(box + "/engine")
os.makedirs(box + "/drives/c/GAME")
open(box + "/drives/c/GAME/RUN.EXE", "w").write("x")
open(box + "/engine/dosbox.conf", "w").write("[cpu]\ncycles=max\n")
open(box + "/boxer.json", "w").write('{"boxer":1,"title":"Held Game","engine":"dosbox","launch":{"program":"C:\\\\GAME\\\\RUN.EXE"},'
                                     '"display":{"aspect":"4:3"}}')

desk = os.path.join(D, "desk.hibr")
open(desk, "w").write("%s. %s\ndt_apps\ndt_open\nBID := dt_launch boxerplay \"%s\"\ndt_run\ndt_close\n"
                      % (load("console", RETRO), DESK, box))

ENV = {"HIBR_GFX": "kitty", "TMPDIR": D, "XDG_DATA_HOME": BXDATA, "BP_CORE": CORE, "BP_SYS": D + "/sys",
       "HIBR_RETRO_AUDIO": "none", "BX_CAPTURE": "seamless", "BX_CONFIRM": "off", "XDG_STATE_HOME": D + "/state",
       "XDG_CACHE_HOME": D + "/cache"}

pa, la, ea = blit("bx")
nm = "bxheld-%d" % os.getpid()
a0 = os.path.join(D, "a0.hibr")
open(a0, "w").write(load("hold") + 'hold new -d %s "$HIBR" %s\nsleep 0.8\nhold attach -m -n top %s 0 0\n' % (nm, desk, nm))
t0 = Term(a0, rows=30, cols=100, settle=1.0, cellw=8, cellh=16, env=dict(ENV, **ea), caps=["kitty"])
t0.collect(8.0 * SLOW)

frames_seen = [x for x in lines(la) if x["kind"] == "frame"]
sizes = sorted({(x.get("w"), x.get("h")) for x in frames_seen})
tx = t0.screen().text()
check("a Boxer game in a held desktop shows its window on the display", "Held Game" in tx, tx[:300])
check("and its picture reaches the display's Blit as frames, as pixels, many of them (the test core's 320x200, drawn 4:3)",
      sum(1 for x in frames_seen if (x.get("w"), x.get("h")) == (320, 240)) >= 20, (len(frames_seen), sizes[:5]))
placements = t0.out.count(b"a=p")
check("and the display's terminal is told to place pictures", placements > 0, placements)

# Full screen, the desktop's own key: no bar and no frame, and the picture is placed again to fill the display (4:3, so as tall
# as the display is).
import re


def placements(o):
    return [(int(m.group(1)), int(m.group(2))) for m in re.finditer(rb"\x1b_Ga=p[^;\x1b]*?,c=(\d+),r=(\d+)", o)]


before = placements(t0.out)
mark = len(t0.out)
t0.send(b"\x1b\r")
t0.collect(4.0 * SLOW)
tx = t0.screen().text()
after = placements(t0.out[mark:])
check("Alt+Enter on a held display takes the whole display: no menu bar", "File  Edit" not in tx, tx[:200])
check("and the game's picture is placed again to fill it: %s then %s (cells wide, tall)" % (before[-1:], after[-1:]),
      bool(before) and bool(after) and after[-1][1] > before[-1][1], (before[-2:], after[-2:]))

t0.quit(None, 0.3)
subprocess.run([screen.HIBR, "-c", load("hold") + "hold kill %s" % nm], env=dict(os.environ, **ENV), capture_output=True)
pa.kill()
shutil.rmtree(D, True)
report()
