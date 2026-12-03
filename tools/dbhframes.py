#!/usr/bin/env python3
"""dbhframes - pick what the model should see from the recorder's frame ring.

The recorder drops ~10 JPEG frames per second. Showing all of them is too much, showing a fixed
few misses short-lived things (a subtitle line, a clue popup, an objective that fades in and out).
So for a run window this builds:

  keyframe sheet   frames where the picture changed: globally (camera cut, movement) or in one
                   region of an 8x6 grid (a popup, a highlighted object); first and last always.
  subtitle strip   every distinct subtitle line, cropped from the bottom-centre band where the
                   game draws subtitles and stacked at readable size, each with its time offset.

Stdlib + Pillow only. Test on any folder of frames named <epoch seconds>.jpg:
  python3 tools/dbhframes.py DIR [--out DIR]
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

SMALL = (96, 54)          # change detection size
GRID = (8, 6)             # regions for local changes
T_GLOBAL = 6.0            # mean abs difference (0-255) of the whole small frame
T_LOCAL = 22.0            # mean abs difference of the most-changed grid cell
SUB_BAND = (0.10, 0.76, 0.90, 1.00)   # x0, y0, x1, y1 fractions: Detroit's subtitles (1-3 lines,
                                      # bottom-aligned, so they move down as lines are added)
SUB_BRIGHT = 215          # subtitle text is white with a dark outline
SUB_MIN_TEXT = 0.0015     # share of bright pixels for "there is text in the band"
SUB_T_CHANGE = 0.35       # changed text pixels / text pixels that counts as a new subtitle


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def _small(path):
    im = Image.open(path)
    im.draft("L", (SMALL[0] * 4, SMALL[1] * 4))  # fast JPEG decode at reduced size
    return im.convert("L").resize(SMALL, Image.BILINEAR)


def _change(a, b):
    d = ImageChops.difference(a, b)
    glob = ImageStat.Stat(d).mean[0]
    cells = d.resize(GRID, Image.BOX)
    local = max(cells.get_flattened_data() if hasattr(cells, "get_flattened_data") else cells.getdata())
    return glob, local


def keyframes(frames, cap=9):
    """frames: [(t, path)] sorted. Returns the chosen [(t, path, score)] in time order."""
    if not frames:
        return []
    smalls = [_small(p) for _, p in frames]
    chosen, ref = [(0, 0.0)], 0
    for i in range(1, len(frames)):
        g, l = _change(smalls[i], smalls[ref])
        if g > T_GLOBAL or l > T_LOCAL:
            chosen.append((i, max(g / T_GLOBAL, l / T_LOCAL)))
            ref = i
    if chosen[-1][0] != len(frames) - 1:
        chosen.append((len(frames) - 1, 0.0))
    if len(chosen) > cap:
        # Keep first + last; spread the rest over equal time slices (the biggest change in each),
        # so one camera move can't use up every slot. Leftover slots go to the candidates
        # farthest in time from the frames already picked.
        t0, t1 = frames[0][0], frames[-1][0]
        middle, slots = chosen[1:-1], max(0, cap - 2)
        span = (t1 - t0) / max(1, slots)
        pick = {}
        for c in middle:
            k = min(slots - 1, int((frames[c[0]][0] - t0) / span)) if span > 0 else 0
            if k not in pick or c[1] > pick[k][1]:
                pick[k] = c
        sel = list(pick.values())
        rest = [c for c in middle if c not in sel]
        times = [frames[0][0], frames[-1][0]] + [frames[c[0]][0] for c in sel]
        while len(sel) < slots and rest:  # leftover slots: the candidate farthest from the others
            c = max(rest, key=lambda c: (min(abs(frames[c[0]][0] - t) for t in times), c[1]))
            rest.remove(c)
            sel.append(c)
            times.append(frames[c[0]][0])
        middle = sorted(sel)
        chosen = [chosen[0]] + middle + [chosen[-1]]
    return [(frames[i][0], frames[i][1], s) for i, s in chosen]


def _band(im):
    W, H = im.size
    x0, y0, x1, y1 = SUB_BAND
    return im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))


def subtitle_lines(frames, cap=16):
    """Distinct subtitle bands in the window: [(t, band image)], plus how many were dropped."""
    out, last_mask = [], None
    for t, p in frames:
        band = _band(Image.open(p).convert("RGB"))
        gray = band.convert("L")
        mask = gray.point(lambda v: 255 if v >= SUB_BRIGHT else 0)
        if ImageStat.Stat(mask).mean[0] / 255 < SUB_MIN_TEXT:
            last_mask = None  # band empty: the next text is a new line
            continue
        m = mask.resize((mask.size[0] // 4, mask.size[1] // 4), Image.BOX)
        if last_mask is None:
            new = True
        else:  # relative to the amount of text, so one added line counts as much as a new pair
            text = max(ImageStat.Stat(m).mean[0], ImageStat.Stat(last_mask).mean[0], 1e-6)
            new = ImageStat.Stat(ImageChops.difference(m, last_mask)).mean[0] / text > SUB_T_CHANGE
        if new:
            out.append((t, band))
        last_mask = m
    dropped = max(0, len(out) - cap)
    if dropped:  # keep the first and the latest lines, drop from the middle
        out = out[:cap // 2] + out[-(cap - cap // 2):]
    return out, dropped


def _label(im, text, size=26):
    d = ImageDraw.Draw(im)
    f = _font(size)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, x1 - x0 + 12, y1 - y0 + 10), fill=(0, 0, 0))
    d.text((6, 4 - y0), text, fill=(255, 220, 0), font=f)


def sheet_image(chosen, t0, tile=(640, 360)):
    n = len(chosen)
    cols = 3 if n > 4 else 2 if n > 1 else 1
    rows = (n + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile[0], rows * tile[1]))
    for i, (t, p, _) in enumerate(chosen):
        im = Image.open(p).convert("RGB").resize(tile, Image.BILINEAR)
        _label(im, f"+{t - t0:.1f}s")
        canvas.paste(im, ((i % cols) * tile[0], (i // cols) * tile[1]))
    return canvas


def strip_image(lines, t0, width=1280):
    bands = []
    for t, band in lines:
        b = band.resize((width, int(band.size[1] * width / band.size[0])), Image.BILINEAR)
        _label(b, f"+{t - t0:.1f}s", size=22)
        bands.append(b)
    canvas = Image.new("RGB", (width, sum(b.size[1] + 4 for b in bands)), (40, 40, 40))
    y = 0
    for b in bands:
        canvas.paste(b, (0, y))
        y += b.size[1] + 4
    return canvas


def frames_in(folder, t0=None, t1=None):
    out = []
    for f in os.listdir(folder):
        if f.endswith(".jpg"):
            t = float(f[:-4])
            if (t0 is None or t >= t0) and (t1 is None or t <= t1):
                out.append((t, os.path.join(folder, f)))
    return sorted(out)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out", default=".")
    ap.add_argument("--sheet", type=int, default=9)
    a = ap.parse_args()
    fr = frames_in(a.folder)
    if not fr:
        sys.exit("no frames")
    kf = keyframes(fr, a.sheet)
    sheet_image(kf, fr[0][0]).save(os.path.join(a.out, "sheet.jpg"), quality=88)
    lines, dropped = subtitle_lines(fr)
    print(f"{len(fr)} frames -> {len(kf)} keyframes, {len(lines)} subtitle lines (+{dropped} dropped)")
    if lines:
        strip_image(lines, fr[0][0]).save(os.path.join(a.out, "subs.jpg"), quality=88)
