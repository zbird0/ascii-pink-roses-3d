"""glyphcanvas — a small, dependency-light toolkit for rendering coloured character grids to images and video.

It provides everything roses.py needs:
  Grid        a character grid with per-cell colour and depth
  Camera      a look-at pinhole camera that projects 3D points onto the grid
  ramp/edges  brightness → glyph and slope → outline glyph mapping
  Renderer    glyph atlas, glow, motion trail, PNG / MP4 output
  main()      the command line used by roses.py (--stage, --final, --check, --set, --out)
"""
import argparse
import math
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- grid ----


class Grid:
    """cols × rows cells. ch: code point (0 = empty), rgb: colour, z: depth (inf = empty)."""

    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.ch = np.zeros((rows, cols), np.uint32)
        self.rgb = np.zeros((rows, cols, 3), np.uint8)
        self.z = np.full((rows, cols), np.inf)

    def put_z(self, x, y, z, char, rgb):
        """Write one glyph if it is inside the grid and nearer than what is already there."""
        if 0 <= x < self.cols and 0 <= y < self.rows and z < self.z[y, x]:
            self.ch[y, x] = ord(char) if isinstance(char, str) else int(char)
            self.rgb[y, x] = rgb
            self.z[y, x] = z

    def copy_from(self, other):
        self.ch[:], self.rgb[:], self.z[:] = other.ch, other.rgb, other.z


def codes_of(chars):
    return np.array([ord(c) for c in chars], np.uint32)


def cell_hash(x, y, seed=0):
    """Stable pseudo-random value in [0, 1) per integer cell."""
    h = (np.asarray(x, np.int64) * 374761393 + np.asarray(y, np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(1 << 24)


def ramp_chars(lum, ramp, cut=0.0, gamma=1.0, dither=0.0, xx=0, yy=0, seed=0):
    """Brightness (0..1) → glyph code from a ramp ordered dark → bright, with a fixed per-cell dither."""
    codes = codes_of(ramp)
    n = len(codes)
    v = np.clip(np.asarray(lum, np.float64), 0, 1) ** gamma
    jitter = (cell_hash(xx, yy, seed) - 0.5) * dither if dither else 0.0
    idx = np.clip(np.floor(v * (n - 1) + 0.5 + jitter), 0, n - 1).astype(int)
    out = codes[idx]
    return np.where(v < cut, codes[0], out)


_EDGE = codes_of("-\\|/")


def edge_chars(dx, dy):
    """Screen-space slope (dx, dy; y down) → one of - \\ | / following the direction of the edge."""
    ang = (np.degrees(np.arctan2(dy, dx)) + 90.0) % 180.0          # edge runs perpendicular to the gradient
    return _EDGE[((ang + 22.5) // 45).astype(int) % 4]


# -------------------------------------------------------------- camera ----


def _unit(v):
    v = np.asarray(v, np.float64)
    return v / max(np.linalg.norm(v), 1e-12)


class Camera:
    """Look-at pinhole camera. fov is the vertical field of view in degrees; screen height spans −1..1."""

    def __init__(self, position, target=(0, 0, 0), up=(0, 1, 0), fov=45.0):
        self.position = np.asarray(position, np.float64)
        self.forward = _unit(np.asarray(target, np.float64) - self.position)
        self.right = _unit(np.cross(np.asarray(up, np.float64), self.forward))
        self.up = np.cross(self.forward, self.right)
        self.focal = 1.0 / math.tan(math.radians(fov) / 2)

    def project(self, pts, cols, rows, cell_aspect, near=1e-3):
        """(N, 3) points → (column, row, depth, visible). Columns / rows are fractional cell coordinates."""
        rel = np.asarray(pts, np.float64) - self.position
        depth = rel @ self.forward
        d = np.maximum(depth, near)
        sx = (rel @ self.right) * self.focal / d
        sy = (rel @ self.up) * self.focal / d
        half_w = cols * cell_aspect / rows                            # screen half-width in screen-height units
        col = (sx / half_w + 1) * 0.5 * cols
        row = (1 - sy) * 0.5 * rows
        return col, row, depth, depth > near


# ------------------------------------------------------------ renderer ----

FONT_CANDIDATES = ("DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf",
                   "/System/Library/Fonts/Menlo.ttc", "/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf")


def find_font(name=None):
    for f in ([name] if name else []) + list(FONT_CANDIDATES):
        if f and os.path.exists(f):
            return f
        try:
            ImageFont.truetype(f, 12)
            return f
        except (OSError, TypeError):
            pass
    raise SystemExit("No monospaced font found. Set FONT to a .ttf/.ttc path (e.g. DejaVu Sans Mono, Consolas, Menlo).")


class Renderer:
    """Turns a Grid into an RGB image on a fixed-size canvas, with optional glow and motion trail."""

    def __init__(self, cols, rows, font_px, cell_aspect, size, background=(0, 0, 0), font=None,
                 glow=0.0, glow_radius=1.0, trail=0.0):
        self.cols, self.rows = cols, rows
        self.ch_h = max(1, int(round(font_px * 7 / 6)))
        self.ch_w = max(1, int(round(self.ch_h * cell_aspect)))
        self.W, self.H = size
        self.bg = np.array(background, np.float32)
        self.font = ImageFont.truetype(find_font(font), font_px)
        self.glow, self.glow_sigma, self.trail = glow, glow_radius * self.ch_h, trail
        self.tiles = {}
        self.prev = None
        ref = self.font.getbbox("M")                                   # centre capitals vertically in the cell
        self.y_off = int(round((self.ch_h - (ref[3] - ref[1])) / 2 - ref[1]))
        gw, gh = cols * self.ch_w, rows * self.ch_h
        self.ox, self.oy = (self.W - gw) // 2, (self.H - gh) // 2

    def _tile(self, code):
        t = self.tiles.get(code)
        if t is None:
            img = Image.new("L", (self.ch_w, self.ch_h), 0)
            d = ImageDraw.Draw(img)
            c = chr(code)
            box = d.textbbox((0, 0), c, font=self.font)
            x = int(round((self.ch_w - (box[2] - box[0])) / 2 - box[0]))
            d.text((x, self.y_off), c, fill=255, font=self.font)
            t = np.asarray(img, np.float32) / 255.0
            self.tiles[code] = t
        return t

    def image(self, grid):
        codes = np.unique(grid.ch)
        lut = {int(c): i for i, c in enumerate(codes)}
        atlas = np.stack([self._tile(int(c)) if c else np.zeros((self.ch_h, self.ch_w), np.float32) for c in codes])
        idx = np.vectorize(lut.get, otypes=[np.int64])(grid.ch) if len(codes) > 1 else np.zeros(grid.ch.shape, np.int64)
        cov = atlas[idx]                                                # rows, cols, ch_h, ch_w
        cov = cov.transpose(0, 2, 1, 3).reshape(grid.rows * self.ch_h, grid.cols * self.ch_w)
        col = np.repeat(np.repeat(grid.rgb.astype(np.float32), self.ch_h, 0), self.ch_w, 1)
        layer = col * cov[..., None]
        out = np.empty((self.H, self.W, 3), np.float32)
        out[:] = self.bg
        h, w = layer.shape[:2]
        region = out[self.oy:self.oy + h, self.ox:self.ox + w]
        region[:] = region * (1 - cov[..., None]) + layer
        if self.glow > 0:
            small = cv2.resize(out, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), max(self.glow_sigma / 4, 0.5))
            out = out + self.glow * cv2.resize(small, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        if self.trail > 0 and self.prev is not None:
            out = np.maximum(out, self.prev * self.trail)
        self.prev = out
        return np.clip(out, 0, 255).astype(np.uint8)

    def reset(self):
        self.prev = None


class VideoWriter:
    def __init__(self, path, size, fps):
        if not shutil.which("ffmpeg"):
            raise SystemExit("ffmpeg not found. Install it to render MP4 files.")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % size,
                                   "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)

    def write(self, rgb):
        self.p.stdin.write(np.ascontiguousarray(rgb).tobytes())

    def close(self):
        self.p.stdin.close()
        self.p.wait()


# ----------------------------------------------------------------- CLI ----


def _coerce(text):
    try:
        return eval(text, {"__builtins__": {}}, {})
    except Exception:
        return text


def main(ns):
    """Command line for a piece module whose globals are `ns` (settings + setup/scene/intro/motion)."""
    ap = argparse.ArgumentParser(description=(ns.get("__doc__") or "").strip().split("\n")[0])
    ap.add_argument("--stage", type=int, choices=(1, 2, 3), help="1 = finished scene PNG, 2 = intro MP4, 3 = motion loop MP4")
    ap.add_argument("--final", action="store_true", help="intro + motion loops as one MP4, plus a cover PNG")
    ap.add_argument("--check", action="store_true", help="verify ① scene = ② intro end = ③ loop start = ③ loop end")
    ap.add_argument("--loops", type=int, help="loops for --stage 3 (default 1)")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="override a setting, e.g. --set WIND=0.1")
    ap.add_argument("--out", help="output file path")
    a = ap.parse_args()
    for kv in a.set:
        k, v = kv.split("=", 1)
        if k not in ns or not k.isupper():
            raise SystemExit("Unknown setting: %s" % k)
        ns[k] = _coerce(v)
    here = os.path.dirname(os.path.abspath(ns["__file__"]))
    outdir = os.path.join(here, "out")
    os.makedirs(outdir, exist_ok=True)
    cols, rows, fps = ns["COLS"], ns["ROWS"], ns["FPS"]
    size = tuple(ns.get("CANVAS", (1080, 1920)))
    s = ns["setup"]()

    def renderer():
        return Renderer(cols, rows, ns["FONT_PX"], ns["CELL_ASPECT"], size, ns["BACKGROUND"], ns.get("FONT_FILE"),
                        ns.get("GLOW", 0), ns.get("GLOW_RADIUS", 1), ns.get("TRAIL", 0))

    def grid_of(fn, *args):
        g = Grid(cols, rows)
        fn(s, *args, g)
        return g

    if a.check:
        ref = grid_of(ns["scene"])
        tests = [("② intro end (p=1)", grid_of(ns["intro"], 1.0)),
                 ("③ motion start (phase=0)", grid_of(ns["motion"], 0.0, 0.0)),
                 ("③ motion end (phase=1)", grid_of(ns["motion"], ns["LOOP_SECONDS"], 1.0))]
        bad = 0
        for name, g in tests:
            diff = int(((g.ch != ref.ch) | np.any(g.rgb != ref.rgb, -1)).sum())
            print(("  ✓ " if diff == 0 else "  ✗ ") + name + ("" if diff == 0 else "  (%d cells differ)" % diff))
            bad += diff > 0
        sys.exit(1 if bad else 0)

    if a.stage == 1:
        path = a.out or os.path.join(outdir, "stage1.png")
        Image.fromarray(renderer().image(grid_of(ns["scene"]))).save(path)
        print("saved:", path)
        return

    def frames_intro():
        n = int(round(ns["INTRO_SECONDS"] * fps))
        for i in range(n):
            yield grid_of(ns["intro"], i / n)

    def frames_loop(loops):
        n = int(round(ns["LOOP_SECONDS"] * fps))
        for k in range(loops * n):
            t = k / fps
            yield grid_of(ns["motion"], t, (k % n) / n)

    def write(path, gens):
        r = renderer()
        vw = VideoWriter(path, size, fps)
        count = 0
        for gen in gens:
            for g in gen:
                vw.write(r.image(g))
                count += 1
        vw.close()
        print("saved: %s  (%dx%d, %d frames, %.2f s, %d fps)" % (path, size[0], size[1], count, count / fps, fps))

    if a.stage == 2:
        hold = int(round(ns.get("INTRO_HOLD", 0) * fps))
        write(a.out or os.path.join(outdir, "stage2.mp4"),
              [frames_intro(), (grid_of(ns["scene"]) for _ in range(hold))])
    elif a.stage == 3:
        write(a.out or os.path.join(outdir, "stage3.mp4"), [frames_loop(a.loops or 1)])
    elif a.final:
        path = a.out or os.path.join(outdir, "final.mp4")
        write(path, [frames_intro(), frames_loop(ns["FINAL_LOOPS"])])
        cover = os.path.splitext(path)[0] + "_cover.png"
        Image.fromarray(renderer().image(grid_of(ns["scene"]))).save(cover)
        print("saved:", cover)
    else:
        ap.print_help()
