"""Code-scroll Reels edit: the animation on top, a header bar below and the code of the stage that is playing (roses.py) scrolling in sync."""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import argparse
_ap = argparse.ArgumentParser(description="Builds a 9:16 Reels edit with the code of the running stage scrolling under the animation.")
_ap.add_argument("video", help="final.mp4 produced by src/roses.py --final")
_ap.add_argument("-o", "--out", default="out/reel", help="output folder")
_ap.add_argument("--intro", type=float, default=3.5, help="intro (code knitting) length, seconds")
_ap.add_argument("--loop", type=float, default=8.5, help="length of one loop, seconds")
_ap.add_argument("--loops", type=int, default=1, help="number of loops")
_args = _ap.parse_args()
SRC = _args.video
OUT = os.path.join(_args.out, "")
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 30
TOTAL = _args.intro + _args.loop * _args.loops
NF = int(round(TOTAL * FPS))
TOP, CROP_Y = 1290, 170

CODE = '''import numpy as np

def knit(p, y):
    # code climbs the vase and knits the roses
    front = p * 1.12
    return y < front, front - y < 0.12

def rose(layer, k):
    # 25 petals on a golden-angle spiral
    theta = k * 2.39996
    opens = 0.44 * layer / 4
    curl = -0.2 + 1.25 * layer / 4
    return theta, opens, curl

def orbit(phase):
    # one full turn around the bouquet
    az = 0.6 + 2 * np.pi * phase
    elev = 0.32 + 0.06 * np.sin(2 * np.pi * phase)
    return az, elev

def light(n, view, key):
    diffuse = max(0, n @ key)
    spec = max(0, n @ (key + view)) ** 16
    rim = (1 - abs(n @ view)) ** 2
    return 0.3 + 0.95 * diffuse, spec, rim

def sweep(y, phase):
    # a band of light climbs the roses
    pos = -0.3 + 3.0 * (phase - 0.08) / 0.22
    return max(0, 1 - abs(y - pos) / 0.16)

def wind(h, x, phase):
    gust = np.sin(4 * 2 * np.pi * phase - 2.5 * x)
    bend = h ** 1.6
    return 0.075 * bend * gust

def petals(t, spin=3):
    # torn petals tumble downwind
    drift = 1.6 * t * t
    fall = -1.4 * t * t + 0.25 * np.sin(np.pi * t)
    face = abs(np.cos(2 * np.pi * spin * t))
    return drift, fall, "-~=oO@"[int(face * 5)]

def scatter(q, speed):
    # the wind turns every point into code
    glyph = "01/|<>{}#*+"[hash(q) % 11]
    return speed * q ** 1.6, glyph

def reform(q):
    # code flies back, the vase first
    return -3.2 * q ** 1.6, 1 - q * q
'''.split("\n")


def find(name):
    for i, l in enumerate(CODE):
        if l.startswith("def " + name):
            return i
    return 0


# (start time, function name) — the panel scrolls to the function that is playing
STAGES = [(0.0, "knit"), (_args.intro * 0.46, "rose")]
for _L in range(_args.loops):
    for _ph, _name in ((0.0, "orbit"), (0.08, "sweep"), (0.2, "light"), (0.32, "wind"), (0.5, "petals"), (0.7, "scatter"), (0.85, "reform")):
        STAGES.append((_args.intro + _args.loop * (_L + _ph), _name))



def _font():
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf",
              "/System/Library/Fonts/Menlo.ttc", "/Library/Fonts/Menlo.ttc"):
        if os.path.exists(f):
            return f
    raise SystemExit("No monospaced font found (DejaVu Sans Mono / Consolas / Menlo).")


FONT_PATH = _font()
F_CODE = ImageFont.truetype(FONT_PATH, 25)
F_HEAD = ImageFont.truetype(FONT_PATH, 22)
LH = 38
KW = {"def", "return", "import", "as", "for", "in", "if", "max", "min", "int", "abs", "hash"}
C_TXT, C_KW, C_NUM, C_COM, C_STR, C_LN = (222, 214, 220), (255, 130, 195), (255, 196, 150), (120, 104, 116), (190, 230, 160), (92, 76, 88)


def colour_tokens(line):
    if line.strip().startswith("#"):
        return [(line, C_COM)]
    out, word = [], ""
    for ch in line + " ":
        if ch.isalnum() or ch in "_.":
            word += ch
            continue
        if word:
            c = C_KW if word in KW else C_NUM if word.replace(".", "").isdigit() else C_TXT
            out.append((word, c)); word = ""
        out.append((ch, C_STR if ch == '"' else C_TXT))
    return out


def panel(t):
    img = Image.new("RGB", (W, H - TOP), (10, 6, 10))
    d = ImageDraw.Draw(img)
    # header bar (as in the reference)
    d.rectangle([0, 0, W, 58], fill=(7, 4, 7))
    d.text((28, 16), "pink roses 3d", fill=(200, 210, 215), font=F_HEAD)
    right = "ascii / %02d" % int(t + 1)
    d.text((W - 28 - d.textlength(right, font=F_HEAD), 16), right, fill=(120, 135, 140), font=F_HEAD)
    d.line([0, 58, W, 58], fill=(40, 24, 36), width=2)
    d.text((28, 72), "roses.py", fill=(150, 165, 170), font=F_HEAD)
    # which function is playing; smooth scroll so it sits near the top
    k = max(i for i, (ts, _) in enumerate(STAGES) if ts <= t)
    line0 = find(STAGES[k][1])
    prev = find(STAGES[k - 1][1]) if k > 0 else line0
    a = min(1.0, (t - STAGES[k][0]) / 0.45)
    a = a * a * (3 - 2 * a)
    top_line = (prev + (line0 - prev) * a) - 1.0
    y0 = 118
    n_vis = (H - TOP - y0) // LH + 2
    first = int(np.floor(top_line))
    frac = top_line - first
    # active line steps through the function body
    end = next((i for i in range(line0 + 1, len(CODE)) if CODE[i].startswith("def ")), len(CODE)) - 1
    dur = (STAGES[k + 1][0] if k + 1 < len(STAGES) else TOTAL) - STAGES[k][0]
    active = line0 + min(end - line0, int((t - STAGES[k][0]) / max(dur, 1e-3) * (end - line0 + 1)))
    for r in range(-1, n_vis):
        li = first + r
        y = y0 + (r - frac) * LH
        if li < 0 or li >= len(CODE) or y < y0 - LH or y > H - TOP:
            continue
        if li == active:
            d.rectangle([0, y - 4, W, y + LH - 8], fill=(34, 14, 28))
            d.rectangle([0, y - 4, 4, y + LH - 8], fill=(255, 110, 185))
        d.text((28, y), "%02d" % (li + 1), fill=C_LN if li != active else (255, 185, 220), font=F_CODE)
        x = 92
        for tok, c in colour_tokens(CODE[li]):
            d.text((x, y), tok, fill=c, font=F_CODE)
            x += d.textlength(tok, font=F_CODE)
        if li == active and int(t * 2.4) % 2 == 0:                   # blinking cursor
            d.rectangle([x + 4, y + 2, x + 16, y + 28], fill=(255, 140, 200))
    d.rectangle([0, 60, W, y0 - 6], fill=(10, 6, 10))                 # keep the tab label clear of scrolled lines
    d.text((28, 72), "roses.py", fill=(150, 165, 170), font=F_HEAD)
    # fade top/bottom edges of the code window
    a_img = np.asarray(img).astype(np.float64)
    for yy in range(y0, y0 + 30):
        a_img[yy] *= (yy - y0) / 30
    for yy in range(H - TOP - 50, H - TOP):
        a_img[yy] *= (H - TOP - yy) / 50
    return Image.fromarray(a_img.astype(np.uint8))


import cv2
cap = cv2.VideoCapture(SRC)
SRC_H = 1600
scale = TOP / SRC_H
sw = int(round(W * scale))
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                       "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                       OUT + "pink_roses_code_reel.mp4"], stdin=subprocess.PIPE)
for i in range(NF):
    ok, bgr = cap.read()
    if not ok:
        break
    t = i / FPS
    crop = cv2.cvtColor(bgr[CROP_Y:CROP_Y + SRC_H], cv2.COLOR_BGR2RGB)
    crop = cv2.resize(crop, (sw, TOP), interpolation=cv2.INTER_AREA)
    ramp = np.minimum(1, np.minimum(np.arange(sw), sw - 1 - np.arange(sw)) / 70.0)[None, :, None]
    crop = (crop * ramp).astype(np.uint8)
    canvas = np.zeros((H, W, 3), np.uint8)
    x0 = (W - sw) // 2
    canvas[:TOP, x0:x0 + sw] = crop
    canvas[TOP:] = np.asarray(panel(t))
    ff.stdin.write(canvas.tobytes())
ff.stdin.close(); ff.wait()
print("done:", OUT + "pink_roses_code_reel.mp4")
