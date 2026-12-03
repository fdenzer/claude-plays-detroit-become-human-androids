#!/usr/bin/env python3
"""recorder - screen recording + "eyes" for Claude-plays-Detroit.

* Opens a ScreenCast session via xdg-desktop-portal (KDE shows a one-time chooser;
  with persist_mode=2 a restore token is saved so later sessions skip the dialog).
* GStreamer pipeline: PipeWire screen -> NVENC H.264  +  desktop audio -> AAC  -> MPEG-TS
* A tee branch delivers ~10 fps 1080p frames to an appsink that writes JPEGs into a
  ring directory. These are the frames the model "looks" at (dbh picks keyframes and
  subtitle lines from them, so short-lived subtitles and popups aren't missed).

Stop with SIGINT/SIGTERM: sends EOS so the file is finalised.
"""
import argparse
import json
import os
import signal
import sys
import time

import dbus
from dbus.mainloop.glib import DBusGMainLoop
import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, GLibUnix, Gst  # noqa: E402
from PIL import Image  # noqa: E402

STATE_DIR = os.environ.get("DBH_STATE", os.path.expanduser("~/.cache/dbh"))
TOKEN_FILE = os.path.join(STATE_DIR, "portal_restore_token")
FRAMES = os.path.join(STATE_DIR, "frames")
EVENTS = os.path.join(STATE_DIR, "events.jsonl")

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--bitrate", type=int, default=30000, help="kbit/s")
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--frame-fps", type=float, default=10.0)
ap.add_argument("--frame-width", type=int, default=1920)
ap.add_argument("--keep-frames", type=int, default=3000, help="ring size (3000 = 5 min at 10 fps)")
ap.add_argument("--no-audio", action="store_true")
args = ap.parse_args()

os.makedirs(FRAMES, exist_ok=True)
DBusGMainLoop(set_as_default=True)
Gst.init(None)
loop = GLib.MainLoop()
bus = dbus.SessionBus()
portal = bus.get_object("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
sc = dbus.Interface(portal, "org.freedesktop.portal.ScreenCast")
sender = bus.get_unique_name()[1:].replace(".", "_")
_tok = [0]
pipeline = None
session = None


def log(kind, **kw):
    with open(EVENTS, "a") as f:
        f.write(json.dumps({"t": time.time(), "kind": kind, **kw}) + "\n")


def request(method, *a, options=None):
    """Call a portal method that answers via a Request object's Response signal."""
    _tok[0] += 1
    token = f"dbh{os.getpid()}_{_tok[0]}"
    options = dict(options or {})
    options["handle_token"] = token
    path = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    result = {}

    def on_response(code, res):
        result["code"], result["res"] = int(code), res
        loop.quit()

    m = bus.add_signal_receiver(on_response, "Response", "org.freedesktop.portal.Request",
                                "org.freedesktop.portal.Desktop", path)
    getattr(sc, method)(*a, dbus.Dictionary(options, signature="sv"))
    loop.run()
    m.remove()
    if result["code"] != 0:
        sys.exit(f"portal {method} failed/cancelled: code {result['code']}")
    return result["res"]


def open_portal():
    global session
    res = request("CreateSession", options={"session_handle_token": f"dbhs{os.getpid()}"})
    session = res["session_handle"]
    opts = {"types": dbus.UInt32(1), "multiple": False,
            "cursor_mode": dbus.UInt32(1),  # hidden: the game has no pointer anyway
            "persist_mode": dbus.UInt32(2)}
    if os.path.exists(TOKEN_FILE):
        opts["restore_token"] = open(TOKEN_FILE).read().strip()
    request("SelectSources", session, options=opts)
    print("portal: waiting for Start (a chooser dialog may be on screen)", flush=True)
    res = request("Start", session, "", options={})
    if "restore_token" in res:
        with open(TOKEN_FILE, "w") as f:
            f.write(str(res["restore_token"]))
    node, props = res["streams"][0]
    fd = sc.OpenPipeWireRemote(session, dbus.Dictionary({}, signature="sv"))
    return fd.take(), int(node), dict(props)


def default_sink_monitor():
    import subprocess
    sink = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
    return sink


frame_n = [0]
last_frame_t = [0.0]


def on_frame(sink):
    sample = sink.emit("pull-sample")
    now = time.monotonic()
    if now - last_frame_t[0] < 1.0 / args.frame_fps:
        return Gst.FlowReturn.OK
    last_frame_t[0] = now
    buf = sample.get_buffer()
    s = sample.get_caps().get_structure(0)
    w, h = s.get_value("width"), s.get_value("height")
    ok, mi = buf.map(Gst.MapFlags.READ)
    if ok:
        try:
            img = Image.frombuffer("RGBX", (w, h), mi.data, "raw", "BGRX", 0, 1).convert("RGB")
            frame_n[0] += 1
            name = os.path.join(FRAMES, f"{time.time():.3f}.jpg")
            tmp = name + ".tmp"
            img.save(tmp, "JPEG", quality=85)
            os.replace(tmp, name)
            if frame_n[0] % 50 == 0:
                files = sorted(f for f in os.listdir(FRAMES) if f.endswith(".jpg"))
                for f in files[:-args.keep_frames]:
                    os.unlink(os.path.join(FRAMES, f))
        finally:
            buf.unmap(mi)
    return Gst.FlowReturn.OK


def main():
    global pipeline
    fd, node, props = open_portal()
    size = props.get("size", (0, 0))
    print(f"portal: node {node} size {tuple(size)}", flush=True)
    fh = int(args.frame_width * 9 / 16)
    desc = (
        f"pipewiresrc fd={fd} path={node} do-timestamp=true keepalive-time=500 always-copy=true "
        f"! video/x-raw,max-framerate={args.fps}/1 ! queue max-size-buffers=4 leaky=downstream ! tee name=t "
        f"t. ! queue max-size-buffers=8 max-size-time=0 max-size-bytes=0 "
        f"! nvh264enc bitrate={args.bitrate} rc-mode=vbr gop-size={args.fps * 2} zerolatency=true ! video/x-h264,profile=high "
        f"! h264parse config-interval=-1 ! queue ! mux. "
        f"t. ! queue max-size-buffers=1 leaky=downstream ! videorate drop-only=true max-rate={int(args.frame_fps)} "
        f"! videoscale ! videoconvert ! video/x-raw,format=BGRx,width={args.frame_width},height={fh} "
        f"! appsink name=frames emit-signals=true max-buffers=1 drop=true sync=false "
    )
    if not args.no_audio:
        sink = default_sink_monitor()
        desc += (
            f'pipewiresrc target-object="{sink}" do-timestamp=true '
            f'stream-properties="props,stream.capture.sink=true" '
            f"! audio/x-raw ! queue max-size-time=3000000000 ! audioconvert ! audioresample "
            f"! audio/x-raw,rate=48000,channels=2 ! avenc_aac bitrate=192000 ! queue ! mux. "
        )
    desc += f"mpegtsmux name=mux ! filesink location={args.out} sync=false"
    print(desc, flush=True)
    pipeline = Gst.parse_launch(desc)
    pipeline.get_by_name("frames").connect("new-sample", on_frame)

    gbus = pipeline.get_bus()
    gbus.add_signal_watch()

    def on_msg(_b, msg):
        if msg.type == Gst.MessageType.EOS:
            print("recorder: EOS, file finalised", flush=True)
            loop.quit()
        elif msg.type == Gst.MessageType.ERROR:
            err, dbg = msg.parse_error()
            print(f"recorder ERROR: {err} {dbg}", flush=True)
            loop.quit()
        elif msg.type == Gst.MessageType.STATE_CHANGED and msg.src == pipeline:
            old, new, _ = msg.parse_state_changed()
            if new == Gst.State.PLAYING:
                log("record_start", out=os.path.abspath(args.out))
                print("recorder: PLAYING", flush=True)

    gbus.connect("message", on_msg)

    def stop(*_):
        print("recorder: stopping...", flush=True)
        log("record_stop", out=os.path.abspath(args.out))
        pipeline.send_event(Gst.Event.new_eos())
        GLib.timeout_add_seconds(10, lambda: (loop.quit(), False)[1])
        return GLib.SOURCE_REMOVE

    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, stop)
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, stop)
    pipeline.set_state(Gst.State.PLAYING)
    loop.run()
    pipeline.set_state(Gst.State.NULL)


if __name__ == "__main__":
    main()
