#!/usr/bin/env python3
"""dbhd - the "hands" daemon for Claude-plays-Detroit.

Holds three persistent uinput devices (so the game never sees hot-plug churn):
  * a virtual Xbox 360 pad      (what the game is played with)
  * a virtual keyboard          (Esc / Enter for launchers, dialogs)
  * a virtual absolute pointer  (clicking desktop dialogs, e.g. the screencast portal)

It also owns "time": freeze/thaw the game process with SIGSTOP/SIGCONT so the
model can look at a frame and think without the game clock running, and it keeps
a timestamped event log (actions, freezes, commentary) used to build subtitles.

Protocol: newline-delimited JSON over a unix socket. One request -> one reply.
"""
import json
import math
import os
import signal
import socket
import subprocess
import threading
import time

from evdev import AbsInfo, UInput, ecodes as e

STATE_DIR = os.environ.get("DBH_STATE", os.path.expanduser("~/.cache/dbh"))
SOCK = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "dbhd.sock")
EVENTS = os.path.join(STATE_DIR, "events.jsonl")
GAME_COMM = "DetroitBecomeHu"

# ---------------------------------------------------------------- devices
STICK = AbsInfo(value=0, min=-32768, max=32767, fuzz=16, flat=128, resolution=0)
TRIG = AbsInfo(value=0, min=0, max=255, fuzz=0, flat=0, resolution=0)
HAT = AbsInfo(value=0, min=-1, max=1, fuzz=0, flat=0, resolution=0)

BUTTONS = {
    "A": e.BTN_A, "B": e.BTN_B, "X": e.BTN_X, "Y": e.BTN_Y,
    "LB": e.BTN_TL, "RB": e.BTN_TR, "BACK": e.BTN_SELECT, "START": e.BTN_START,
    "GUIDE": e.BTN_MODE, "LS": e.BTN_THUMBL, "RS": e.BTN_THUMBR,
}
# PlayStation aliases, because Detroit's community docs speak DualShock
BUTTONS.update({"CROSS": e.BTN_A, "CIRCLE": e.BTN_B, "SQUARE": e.BTN_X,
                "TRIANGLE": e.BTN_Y, "L1": e.BTN_TL, "R1": e.BTN_TR,
                "OPTIONS": e.BTN_START, "L3": e.BTN_THUMBL, "R3": e.BTN_THUMBR})
TRIGGERS = {"LT": e.ABS_Z, "RT": e.ABS_RZ, "L2": e.ABS_Z, "R2": e.ABS_RZ}
DPAD = {"DUP": (e.ABS_HAT0Y, -1), "DDOWN": (e.ABS_HAT0Y, 1),
        "DLEFT": (e.ABS_HAT0X, -1), "DRIGHT": (e.ABS_HAT0X, 1)}
DIRS = {"up": 90, "down": 270, "left": 180, "right": 0, "upright": 45, "ur": 45,
        "upleft": 135, "ul": 135, "downright": 315, "dr": 315, "downleft": 225, "dl": 225}

pad = UInput(
    {e.EV_KEY: sorted(set(BUTTONS.values())),
     e.EV_ABS: [(e.ABS_X, STICK), (e.ABS_Y, STICK), (e.ABS_RX, STICK), (e.ABS_RY, STICK),
                (e.ABS_Z, TRIG), (e.ABS_RZ, TRIG), (e.ABS_HAT0X, HAT), (e.ABS_HAT0Y, HAT)],
     e.EV_FF: [e.FF_RUMBLE]},
    name="Microsoft X-Box 360 pad", vendor=0x045E, product=0x028E, version=0x110,
    bustype=e.BUS_USB, max_effects=16)

kbd = UInput({e.EV_KEY: [k for k in range(1, 249)]}, name="dbh virtual keyboard",
             vendor=0x1209, product=0xDB01, bustype=e.BUS_USB)

SCREEN_W, SCREEN_H = 65535, 65535
mouse = UInput(
    {e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
     e.EV_ABS: [(e.ABS_X, AbsInfo(0, 0, SCREEN_W, 0, 0, 0)),
                (e.ABS_Y, AbsInfo(0, 0, SCREEN_H, 0, 0, 0))],
     e.EV_REL: [e.REL_WHEEL]},
    name="dbh virtual tablet", vendor=0x1209, product=0xDB02, bustype=e.BUS_USB)

lock = threading.Lock()


def ff_service():
    """Answer force-feedback requests from the game.

    The kernel parks any process that uploads a rumble effect to a uinput device until
    the device owner acknowledges it (timeout 30 s). Without this thread, Proton's
    winedevice.exe blocks on every rumble and the game crawls in slow motion.
    """
    for ev in pad.read_loop():
        if ev.type == e.EV_UINPUT:
            if ev.code == e.UI_FF_UPLOAD:
                up = pad.begin_upload(ev.value)
                up.retval = 0
                pad.end_upload(up)
            elif ev.code == e.UI_FF_ERASE:
                er = pad.begin_erase(ev.value)
                er.retval = 0
                pad.end_erase(er)
        elif ev.type == e.EV_FF and ev.value:
            pass  # rumble started; nothing to shake


threading.Thread(target=ff_service, daemon=True).start()


def log(kind, **kw):
    rec = {"t": time.time(), "kind": kind, **kw}
    with open(EVENTS, "a") as f:
        f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- freeze
frozen = False


def game_pids():
    """Only the Wine process that actually runs the game (comm is truncated to 15 chars).
    Steam's reaper / pressure-vessel / proton wrappers are left alone."""
    out = subprocess.run(["pgrep", "-x", GAME_COMM], capture_output=True, text=True).stdout
    return [int(p) for p in out.split()]


def set_frozen(want):
    global frozen
    pids = game_pids()
    sig = signal.SIGSTOP if want else signal.SIGCONT
    for p in pids:
        try:
            os.kill(p, sig)
        except ProcessLookupError:
            pass
    frozen = want and bool(pids)
    log("freeze" if want else "thaw", pids=pids)
    return pids


# ---------------------------------------------------------------- input primitives
def syn(dev):
    dev.syn()


def stick_xy(angle_deg, mag):
    mag = max(0.0, min(1.0, mag))
    x = math.cos(math.radians(angle_deg)) * mag
    y = -math.sin(math.radians(angle_deg)) * mag  # evdev: up is negative
    return int(x * 32767), int(y * 32767)


def press(name, ms):
    name = name.upper()
    if name in BUTTONS:
        pad.write(e.EV_KEY, BUTTONS[name], 1); syn(pad)
        time.sleep(ms / 1000)
        pad.write(e.EV_KEY, BUTTONS[name], 0); syn(pad)
    elif name in TRIGGERS:
        pad.write(e.EV_ABS, TRIGGERS[name], 255); syn(pad)
        time.sleep(ms / 1000)
        pad.write(e.EV_ABS, TRIGGERS[name], 0); syn(pad)
    elif name in DPAD:
        axis, v = DPAD[name]
        pad.write(e.EV_ABS, axis, v); syn(pad)
        time.sleep(ms / 1000)
        pad.write(e.EV_ABS, axis, 0); syn(pad)
    else:
        raise ValueError(f"unknown button {name}")


def set_button(name, down):
    name = name.upper()
    if name in BUTTONS:
        pad.write(e.EV_KEY, BUTTONS[name], 1 if down else 0)
    elif name in TRIGGERS:
        pad.write(e.EV_ABS, TRIGGERS[name], 255 if down else 0)
    elif name in DPAD:
        axis, v = DPAD[name]
        pad.write(e.EV_ABS, axis, v if down else 0)
    else:
        raise ValueError(f"unknown button {name}")
    syn(pad)


def set_stick(which, angle, mag):
    ax, ay = (e.ABS_X, e.ABS_Y) if which.upper() in ("L", "LS") else (e.ABS_RX, e.ABS_RY)
    x, y = stick_xy(angle, mag) if mag > 0 else (0, 0)
    pad.write(e.EV_ABS, ax, x); pad.write(e.EV_ABS, ay, y); syn(pad)


def parse_angle(tok):
    tok = tok.lower()
    if tok in DIRS:
        return DIRS[tok]
    return float(tok)


def key(name, ms=60):
    code = e.ecodes.get("KEY_" + name.upper())
    if code is None:
        raise ValueError(f"unknown key {name}")
    kbd.write(e.EV_KEY, code, 1); kbd.syn()
    time.sleep(ms / 1000)
    kbd.write(e.EV_KEY, code, 0); kbd.syn()


def click(fx, fy, button="left"):
    """fx, fy are fractions of the full desktop (0..1)."""
    mouse.write(e.EV_ABS, e.ABS_X, int(fx * SCREEN_W))
    mouse.write(e.EV_ABS, e.ABS_Y, int(fy * SCREEN_H)); mouse.syn()
    time.sleep(0.08)
    if button == "move":
        return
    b = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT, "middle": e.BTN_MIDDLE}[button]
    mouse.write(e.EV_KEY, b, 1); mouse.syn(); time.sleep(0.06)
    mouse.write(e.EV_KEY, b, 0); mouse.syn()


# ---------------------------------------------------------------- script language
HELP = """script = steps separated by ';'
  A | B | X | Y | LB | RB | LT | RT | START | BACK | LS | RS | DUP...   tap (90ms)
  A:400                     hold A 400 ms
  hold A                    press and keep A down    | release A
  mash A 12                 tap A 12 times quickly
  L up 1500 [mag]           left stick toward up/down/left/right/ul/ur/dl/dr or angle deg (0=right,90=up) for ms
  R 200 800 0.6             right stick at 200 deg for 800 ms, 60%
  Lhold up [mag] | Lrel     keep left stick pushed (while other steps run) / release
  swipe R up                fast right-stick flick (gesture prompts)
  arc R 90 270 600          rotate right stick from 90 to 270 deg over 600 ms (rotation gestures)
  wait 500                  sleep ms (game running)
  key ESCAPE | key RETURN   keyboard
  click 0.5 0.5 [left|right|move]   absolute pointer, fractions of desktop
"""


def run_script(script):
    done = []
    for raw in script.split(";"):
        step = raw.strip()
        if not step:
            continue
        t = step.split()
        op = t[0]
        opu = op.upper()
        if opu == "WAIT":
            time.sleep(float(t[1]) / 1000)
        elif opu == "HOLD":
            set_button(t[1], True)
        elif opu == "RELEASE":
            set_button(t[1], False)
        elif opu == "MASH":
            n = int(t[2]) if len(t) > 2 else 10
            for _ in range(n):
                press(t[1], 45); time.sleep(0.045)
        elif opu in ("L", "R"):
            ang = parse_angle(t[1]); ms = float(t[2]) if len(t) > 2 else 300
            mag = float(t[3]) if len(t) > 3 else 1.0
            set_stick(opu, ang, mag); time.sleep(ms / 1000); set_stick(opu, 0, 0)
        elif opu in ("LHOLD", "RHOLD"):
            mag = float(t[2]) if len(t) > 2 else 1.0
            set_stick(opu[0], parse_angle(t[1]), mag)
        elif opu in ("LREL", "RREL"):
            set_stick(opu[0], 0, 0)
        elif opu == "SWIPE":
            ang = parse_angle(t[2])
            set_stick(t[1], ang, 1.0); time.sleep(0.12); set_stick(t[1], 0, 0)
        elif opu == "ARC":
            which, a0, a1 = t[1], float(t[2]), float(t[3])
            ms = float(t[4]) if len(t) > 4 else 600
            steps = max(8, int(ms / 16))
            for i in range(steps + 1):
                set_stick(which, a0 + (a1 - a0) * i / steps, 1.0); time.sleep(ms / 1000 / steps)
            set_stick(which, 0, 0)
        elif opu == "KEY":
            key(t[1], float(t[2]) if len(t) > 2 else 60)
        elif opu == "CLICK":
            click(float(t[1]), float(t[2]), t[3] if len(t) > 3 else "left")
        elif ":" in op:
            b, ms = op.split(":")
            press(b, float(ms))
        else:
            press(op, 90)
        done.append(step)
    return done


def handle(req):
    cmd = req.get("cmd")
    if cmd == "ping":
        return {"ok": True, "frozen": frozen, "game_pids": game_pids()}
    if cmd == "freeze":
        return {"ok": True, "pids": set_frozen(True)}
    if cmd == "thaw":
        return {"ok": True, "pids": set_frozen(False)}
    if cmd == "do":
        # thaw -> act -> let the world run -> freeze (unless told to stay live)
        script = req.get("script", "")
        run_s = float(req.get("run", 0))
        keep_frozen = req.get("freeze", True)
        t0 = time.time()
        if req.get("thaw", True):
            set_frozen(False)
            time.sleep(float(req.get("settle", 0.05)))
        log("do", script=script, run=run_s)
        try:
            done = run_script(script)
        finally:
            # never leave sticks/buttons stuck
            for ax in (e.ABS_X, e.ABS_Y, e.ABS_RX, e.ABS_RY, e.ABS_Z, e.ABS_RZ, e.ABS_HAT0X, e.ABS_HAT0Y):
                pad.write(e.EV_ABS, ax, 0)
            for b in set(BUTTONS.values()):
                pad.write(e.EV_KEY, b, 0)
            pad.syn()
        time.sleep(run_s)
        t1 = time.time()
        if keep_frozen:
            set_frozen(True)
        return {"ok": True, "done": done, "t0": t0, "t1": t1, "frozen": frozen}
    if cmd == "say":
        log("say", text=req["text"], tag=req.get("tag"))
        return {"ok": True}
    if cmd == "help":
        return {"ok": True, "help": HELP}
    return {"ok": False, "error": f"unknown cmd {cmd}"}


def serve():
    os.makedirs(STATE_DIR, exist_ok=True)
    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(SOCK)
    srv.listen(4)
    log("daemon_start")
    print(f"dbhd ready on {SOCK}", flush=True)

    def shutdown(*_):
        set_frozen(False)  # never leave the game stopped
        log("daemon_stop")
        os._exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    while True:
        conn, _ = srv.accept()
        with conn:
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = conn.recv(65536)
                if not chunk:
                    break
                buf += chunk
            try:
                with lock:
                    resp = handle(json.loads(buf))
            except Exception as ex:  # report, keep serving
                resp = {"ok": False, "error": repr(ex)}
            conn.sendall((json.dumps(resp) + "\n").encode())


if __name__ == "__main__":
    serve()
