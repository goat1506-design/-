"""Afternoon reel (rebuilt): ivory card, typed big/small text, bobbing, name 리치리치.
Usage: TEXT_JSON='{"big":[...],"small":[...]}' python3 make_reel.py OUT.mp4 MUSIC.m4a
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

OUT, MUSIC = sys.argv[1], sys.argv[2]
T = json.loads(os.environ["TEXT_JSON"])
BIG, SMALL = T["big"], T["small"]
NAME = "리치리치"
W, H, FPS, DUR = 1080, 1920, 30, 15
BG, LINE, INK, NAME_COL = (245, 242, 235), (207, 200, 184), (43, 42, 39), (110, 104, 92)
BIG_START, BIG_END, SMALL_START, SMALL_END, BOB_START = 0.0, 3.0, 4.5, 10.5, 10.5
NAME_START = SMALL_END + 1.0


def load_font(names, size):
    base = "/usr/share/fonts/opentype/noto/"
    for n in names:
        p = base + n
        if not os.path.exists(p):
            continue
        for i in range(0, 8):
            try:
                f = ImageFont.truetype(p, size, index=i)
            except Exception:
                break
            if "KR" in f.getname()[0]:
                return f
    raise SystemExit("Korean serif font not found")


FB = load_font(["NotoSerifCJK-Bold.ttc"], 84)
FS = load_font(["NotoSerifCJK-Regular.ttc", "NotoSerifCJK-Medium.ttc"], 52)
FN = load_font(["NotoSerifCJK-Regular.ttc", "NotoSerifCJK-Medium.ttc"], 46)
BLH, SLH, GAP = 126, 98, 70
group_h = BLH * len(BIG) + GAP + 2 + GAP + SLH * len(SMALL)
Y0 = (H - group_h) // 2
NAME_Y = 1671 - (FN.getbbox(NAME)[1])  # ink top at 1671 before bobbing


def clamp(x):
    return max(0.0, min(1.0, x))


def mix(c, a):
    return tuple(int(BG[k] + (c[k] - BG[k]) * a) for k in range(3))


def typed(lines, p):
    total = sum(len(s) for s in lines)
    n = int(round(total * p))
    out = []
    for s in lines:
        out.append(s[: max(0, min(len(s), n))])
        n -= len(s)
    return out


def frame(t):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([72, 72, W - 73, H - 73], outline=LINE, width=2)
    dy = 0.0
    if t >= BOB_START:
        tt = t - BOB_START
        ramp = clamp(tt / 0.5)
        ramp = ramp * ramp * (3 - 2 * ramp)
        dy = 22 * math.sin(2 * math.pi * tt / 3) * ramp
    y = Y0 + dy
    shown = typed(BIG, clamp((t - BIG_START) / (BIG_END - BIG_START)))
    for full, s in zip(BIG, shown):
        if s:
            d.text(((W - FB.getlength(full)) / 2, y), s, font=FB, fill=INK)
        y += BLH
    y += GAP
    a = clamp((t - BIG_END) / 0.5)
    if a > 0:
        d.rectangle([(W - 64) / 2, y, (W + 64) / 2, y + 1], fill=mix(LINE, a))
    y += 2 + GAP
    shown = typed(SMALL, clamp((t - SMALL_START) / (SMALL_END - SMALL_START)))
    for full, s in zip(SMALL, shown):
        if s:
            d.text(((W - FS.getlength(full)) / 2, y), s, font=FS, fill=INK)
        y += SLH
    a = clamp((t - NAME_START) / 0.6)
    if a > 0:
        d.text(((W - FN.getlength(NAME)) / 2, NAME_Y + dy), NAME, font=FN, fill=mix(NAME_COL, a))
    return im


for s in BIG:
    if FB.getlength(s) > 900:
        print("WARN big too wide:", s, FB.getlength(s))
for s in SMALL:
    if FS.getlength(s) > 900:
        print("WARN small too wide:", s, FS.getlength(s))

p = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-i", MUSIC, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
     "-c:a", "copy", "-t", str(DUR), "-movflags", "+faststart", OUT],
    stdin=subprocess.PIPE)
for i in range(FPS * DUR):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close()
p.wait()
print("saved", OUT)
