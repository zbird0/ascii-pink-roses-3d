"""Pink Roses 3D — a real 3D bouquet of pink roses in a glass vase, built as a dense point cloud and drawn in code glyphs.

Stages: ① scene (finished frame) → ② intro (code knits the bouquet) → ③ motion (orbit, wind, petals, scatter, re-knit)

    python roses.py --stage 1           ① finished scene PNG
    python roses.py --stage 2           ② intro MP4 + frame strip
    python roses.py --stage 3           ③ motion MP4 + frame strip
    python roses.py --final             final MP4 (intro + loops) + cover image
    python roses.py --check             loop continuity check (① = ② end = ③ start = ③ end)

"""
# ===== ① Scene settings: change values here and everything below follows =====
COLS           = 135                    # character columns (16-400)
ROWS           = 137                    # character rows (8-240)
FONT_FILE      = None                   # path to a monospaced .ttf/.ttc (None = auto: DejaVu Sans Mono / Consolas / Menlo)
CANVAS         = (1080, 1920)           # output size in px (9:16 Reels)
FONT_PX        = 12                     # glyph size in px (6-48)
CELL_ASPECT    = 0.6                    # cell width / height (0.35-1.2)
BACKGROUND     = (0, 0, 0)              # background colour — black
SEED           = 5                      # model / randomness seed
# ----- Camera -----
CAM_DIST       = 5.1                    # camera distance (model units)
CAM_ELEV       = 0.32                   # camera elevation (radians)
CAM_TARGET_Y   = 1.3                    # height the camera looks at
CAM_FOV        = 34                     # vertical field of view (degrees)
CAM_AZ0        = 0.6                    # starting azimuth (radians)
ORBITS         = 1                      # camera turns per loop (integer)
ELEV_BOB       = 0.06                   # elevation rise and fall during the orbit (radians)
ZOOM           = 0.06                   # dolly in and out during the orbit (fraction of distance)
# ----- Light -----
KEY_DIR        = (-0.6, 0.75, 0.55)     # key light direction (world, towards the light)
FILL_DIR       = (0.7, 0.1, -0.4)       # fill light direction
AMBIENT        = 0.3                    # shadow brightness (0-1)
DIFFUSE        = 0.95                   # key light strength (0-2)
FILL           = 0.3                    # fill light strength (0-1)
SPECULAR       = 0.45                   # highlight strength (0-2)
SHININESS      = 16                     # highlight sharpness (2-80)
RIM            = 0.5                    # rim light strength (0-1)
SPEC_RGB       = (255, 236, 246)        # highlight colour
RIM_RGB        = (255, 170, 215)        # rim light colour
# ----- Glyphs -----
RAMP           = " .:-=+*#%@"           # glyphs ordered by brightness (first is blank)
GAMMA          = 0.85                   # brightness gamma (0.3-2)
DITHER         = 0.7                    # fixed per-cell dither (0-2)
LUM_FLOOR      = 0.14                   # minimum brightness of covered cells — keeps the forms solid (0-1)
MIN_COLOR      = 0.3                    # minimum glyph colour brightness (0-1)
EDGE_DZ        = 0.03                   # depth jump that triggers an outline glyph (model units)
EDGE_MIX       = 0.45                   # how much outline glyphs are brightened (0-1)
GLASS_FRESNEL  = 0.55                   # only glass at a steeper angle than this is drawn (0-1)
GLASS_GAIN     = 0.9                    # glass brightness (0-2)
GLASS_CHARS    = ".:|!"                 # glass glyphs (dark → bright)
WATER_GAIN     = 0.35                   # water surface brightness (0-1)
WATER_CHARS    = ".~"                   # water glyphs
# ===== ② Intro settings =====
INTRO_SECONDS  = 3.5                    # intro length (seconds)
INTRO_HOLD     = 1.0                    # seconds the finished scene is held at the end of the intro preview
INTRO_SPIN     = 1.4                    # angle the camera swings in during the intro (radians)
CODE_BAND      = 0.12                   # thickness of the knitting code band (height fraction)
CODE_CHARS     = "01/\\|<>{}#*+"        # code glyphs
CODE_RGB       = (255, 170, 215)        # code colour
REVEAL_SOFT    = 0.15                   # jitter of the reveal front (0-0.5)
CODE_FLICKER   = 18                     # code glyph changes per second
# ===== ③ Motion settings =====
LOOP_SECONDS   = 8.5                     # loop length (seconds) — one camera orbit
FPS            = 30                     # frames per second
LOOP           = True                   # repeat the motion
WIND           = 0.075                  # how far the wind pushes the flower tips (model units)
WIND_DIR       = (1.0, 0.0, 0.35)       # wind direction (world)
GUSTS          = 3                      # gusts per loop (integer)
GUST_WAVES     = 2.5                    # waves a gust makes across the bouquet (0-6)
GUST_LEAN      = 0.5                    # lean towards the wind (0-1)
BEND_CURVE     = 1.6                    # bend grows with height (0.5-4)
FLUTTER        = 0.012                  # petal and leaf flutter (model units)
FLUTTER_FREQ   = 9                      # flutters per loop (integer)
# ----- Flying petals -----
PETALS         = 70                     # number of flying petals
PETAL_CYCLES   = (1, 3)                 # flights per loop, range (integer)
PETAL_DRIFT    = 1.6                    # downwind travel (model units)
PETAL_FALL     = 1.4                    # fall distance (model units)
PETAL_LIFT     = 0.25                   # initial lift
PETAL_SPIN     = 3                      # turns per flight (integer)
PETAL_SWIRL    = 0.18                   # swirl radius (model units)
PETAL_FACE     = "-~=oO@"               # edge-on → face-on glyphs
PETAL_RGB      = (255, 125, 185)        # petal colour
PETAL_EDGE_RGB = (255, 210, 232)        # petal edge colour
PETAL_BIG      = 3.4                    # closer than this distance draws two cells wide
PETAL_FADE     = 0.1                    # fade in / out time (fraction of a flight)
# ----- Dust -----
DUST           = 120                    # number of dust motes
DUST_R         = 1.25                   # radius of the dust cloud (model units)
DUST_Y         = (0.2, 2.5)             # dust height range
DUST_CHARS     = ".'+*"                 # dark → bright
DUST_RGB       = (255, 222, 238)        # dust colour
DUST_TWINKLE   = 3                      # twinkles per loop (integer)
# ----- Light sweep -----
SWEEP_AT       = (0.08, 0.3)            # light sweep window (fraction of the loop)
SWEEP_WIDTH    = 0.16                   # light sweep width (model units)
SWEEP_GAIN     = 0.8                    # light sweep strength
SWEEP_TILT     = 0.5                    # light sweep tilt
# ----- Scatter and re-code -----
SCATTER_AT     = (0.7, 0.85)            # scatter window (fraction of the loop)
REFORM_END     = 1.0                    # end of the reform
SCATTER_FLY    = 0.55                   # flight time of one point (fraction of the window)
SCATTER_DIST   = 3.2                    # flight distance (model units)
SCATTER_SPREAD = (0.45, 1.5)            # per-point speed multiplier range
SCATTER_ACCEL  = 1.6                    # acceleration (1-3)
SCATTER_RISE   = 0.6                    # rise height
SCATTER_CURL   = 0.25                   # swirl width
SCATTER_ORDER  = 0.7                    # weight of the directional order
REFORM_GLOW    = 0.55                   # minimum brightness of returning code
# ===== Final output =====
FINAL_LOOPS    = 1                      # motion loops in the final video
# ===== Effects =====
TRAIL          = 0.2                    # motion trail
GLOW           = 0.6                    # glow
GLOW_RADIUS    = 0.9                    # glow spread (cell heights)
# ===== Code =====
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import rosegeo  # noqa: E402
from glyphcanvas import Camera, Grid, cell_hash, codes_of, edge_chars, main, ramp_chars  # noqa: E402

TAU = 2 * math.pi
K = rosegeo.KIND


def unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1e-12)


def camera(az, phase):
    el = CAM_ELEV + ELEV_BOB * math.sin(TAU * phase)
    dist = CAM_DIST * (1 - ZOOM * (0.5 - 0.5 * math.cos(TAU * phase)))
    pos = np.array([math.cos(az) * math.cos(el), math.sin(el), math.sin(az) * math.cos(el)]) * dist
    pos[1] += CAM_TARGET_Y
    return Camera(pos, (0, CAM_TARGET_Y, 0), (0, 1, 0), CAM_FOV)


def wind(s, phase):
    """Wind: gusts travel across the bouquet like a wave and bend the stems (more with height); petals and leaves flutter. Zero at phase 0."""
    m = s["m"]
    hx = s["ox"]
    rest = -GUST_WAVES * hx
    ph = GUSTS * TAU * phase + rest
    g = (np.sin(ph) - np.sin(rest)) + GUST_LEAN * ((np.cos(ph) - np.cos(rest)) ** 2) * 0.5
    bend = np.clip(m["h"], 0, None) ** BEND_CURVE
    d = s["wdir"][None] * (WIND * bend * g)[:, None]
    d[:, 1] -= (WIND * 0.5 * bend * bend * np.abs(g) * 0.5)
    soft = (m["kind"] == K["petal"]) | (m["kind"] == K["leaf"])
    j = TAU * m["hash"]
    fl = (np.sin(FLUTTER_FREQ * TAU * phase + j) - np.sin(j)) * FLUTTER * soft * bend
    return m["pos"] + d + m["nor"] * fl[:, None]


def scatter(s, P, phase):
    """End of the loop: points turn into code and fly downwind, then fly back in and re-knit from the bottom.
    Returns: new positions, how far each point has turned into code (0 = original, 1 = code), brightness."""
    n = len(P)
    q = np.zeros(n); light = np.ones(n)
    a0, a1 = SCATTER_AT
    if phase <= a0 or phase >= REFORM_END:
        return P, q, light
    m = s["m"]
    h1, h2 = m["hash"], m["hash2"]
    speed = SCATTER_DIST * (SCATTER_SPREAD[0] + (SCATTER_SPREAD[1] - SCATTER_SPREAD[0]) * h2)
    w = s["wdir"]
    side = np.cross(w, [0, 1, 0])
    if phase < a1:
        span = a1 - a0
        r = SCATTER_ORDER * s["wnorm"] + (1 - SCATTER_ORDER) * h1
        start = a0 + r * span * (1 - SCATTER_FLY)
        q = np.clip((phase - start) / (span * SCATTER_FLY), 0, 1)
        k = speed * q ** SCATTER_ACCEL
        light = 1 - q * q
        sign = 1
    else:
        span = REFORM_END - a1
        r = SCATTER_ORDER * s["ynorm"] + (1 - SCATTER_ORDER) * h1
        start = a1 + r * span * (1 - SCATTER_FLY)
        q = np.clip(1 - (phase - start) / (span * SCATTER_FLY), 0, 1)
        k = -speed * q ** SCATTER_ACCEL
        light = REFORM_GLOW + (1 - REFORM_GLOW) * (1 - q)
        sign = 0
    curl = SCATTER_CURL * np.sin(TAU * h2 + q * 7) * q
    P = P + w[None] * k[:, None] + side[None] * curl[:, None]
    P[:, 1] += sign * SCATTER_RISE * h2 * q * q + (1 - sign) * curl * 0.5
    return P, q, light


def shade(s, P, cam, idx):
    m = s["m"]
    n = m["nor"][idx]
    view = unit(cam.position[None] - P[idx])
    flip = (n * view).sum(1) < 0
    n = np.where(flip[:, None], -n, n)
    key = unit(np.array(KEY_DIR)); fill = unit(np.array(FILL_DIR))
    half = unit(key[None] + view)
    nl = np.clip(n @ key, 0, 1)
    fl = np.clip(n @ fill, 0, 1)
    sp = np.clip((n * half).sum(1), 0, 1) ** SHININESS * SPECULAR
    rim = (1 - np.clip((n * view).sum(1), 0, 1)) ** 2 * RIM
    sh = AMBIENT + DIFFUSE * nl + FILL * fl
    base = m["col"][idx]
    c = base * sh[:, None] * 255 + np.array(SPEC_RGB) * sp[:, None] + np.array(RIM_RGB) * (rim * 0.6)[:, None]
    lum = np.clip(base.max(1) * sh * 0.85 + sp + rim * 0.4, 0, 1)
    return c, lum, n, view


def zpick(col, row, z, ok):
    """Keep the nearest point per cell (vectorised z-buffer)."""
    x = np.floor(col).astype(np.int64); y = np.floor(row).astype(np.int64)
    ok = ok & (x >= 0) & (y >= 0) & (x < COLS) & (y < ROWS)
    ids = np.nonzero(ok)[0]
    cell = y[ids] * COLS + x[ids]
    order = np.lexsort((z[ids], cell))
    cs = cell[order]
    first = np.ones(len(cs), bool); first[1:] = cs[1:] != cs[:-1]
    pick = ids[order[first]]
    return pick, cs[first]


def render(s, phase, grid, az, reveal=None, t_code=0):
    m = s["m"]
    P = wind(s, phase)
    P, cq, clight = scatter(s, P, phase)
    cam = camera(az, phase)
    col, row, z, vis = cam.project(P, COLS, ROWS, CELL_ASPECT)
    show = np.ones(len(P), bool)
    band = np.zeros(len(P), bool)
    if reveal is not None:
        front = reveal * (1 + CODE_BAND)
        o = s["order"]
        show = o < front
        band = show & (o >= front - CODE_BAND)
    opaque = vis & show & (m["kind"] < K["glass"])
    pick, cells = zpick(col, row, z, opaque)
    flat_ch = grid.ch.reshape(-1); flat_rgb = grid.rgb.reshape(-1, 3); flat_z = grid.z.reshape(-1)
    c, lum, n, view = shade(s, P, cam, pick)
    # light sweep
    a0, a1 = SWEEP_AT
    if a0 < phase < a1:
        q = (phase - a0) / (a1 - a0)
        pos = -0.3 + q * 3.0
        d = P[pick, 1] + SWEEP_TILT * (P[pick] @ unit(np.cross([0, 1, 0], cam.forward)))
        w = np.clip(1 - np.abs(d - pos) / SWEEP_WIDTH, 0, 1) * SWEEP_GAIN
        c = c * (1 - w[:, None]) + 255 * w[:, None]
        lum = np.clip(lum + w * 0.5, 0, 1)
    lum = np.maximum(lum, LUM_FLOOR)
    yy, xx = np.divmod(cells, COLS)
    codes = ramp_chars(lum, RAMP, cut=0, gamma=GAMMA, dither=DITHER, xx=xx, yy=yy, seed=SEED)
    codes = np.where(codes == ord(" "), ord("."), codes)
    peak = c.max(1, keepdims=True)
    c = c * np.where(peak > 0, np.maximum(peak, MIN_COLOR * 255) / np.maximum(peak, 1e-9), 1)
    # points turning into code (scatter / intro band)
    cq_p = cq[pick]
    hsh = m["hash"][pick]
    codeglyph = s["code_codes"][((hsh * 97 + t_code) * len(CODE_CHARS)).astype(int) % len(CODE_CHARS)]
    is_code = (cq_p > CODE_BAND) | band[pick]
    codes = np.where(is_code, codeglyph, codes)
    mix = np.clip(cq_p * 2, 0, 1)[:, None]
    c = c * (1 - mix) + np.array(CODE_RGB) * mix
    c = np.where(band[pick][:, None], np.array(CODE_RGB), c)
    c = c * clight[pick][:, None]
    keep = clight[pick] > 0.05
    flat_ch[cells[keep]] = codes[keep]
    flat_rgb[cells[keep]] = np.clip(c[keep], 0, 255).astype(np.uint8)
    flat_z[cells[keep]] = z[pick][keep]
    # outlines: cells clearly in front of their neighbours
    Z = grid.z.copy()
    finite = np.isfinite(Z)
    Zf = np.where(finite, Z, 1e3)
    gx = np.zeros_like(Zf); gy = np.zeros_like(Zf)
    gx[:, 1:-1] = Zf[:, 2:] - Zf[:, :-2]; gy[1:-1] = Zf[2:] - Zf[:-2]
    jump = np.maximum.reduce([np.abs(np.roll(Zf, 1, 0) - Zf), np.abs(np.roll(Zf, -1, 0) - Zf),
                              np.abs(np.roll(Zf, 1, 1) - Zf), np.abs(np.roll(Zf, -1, 1) - Zf)])
    nearer = finite & (jump > EDGE_DZ) & (np.minimum.reduce([np.roll(Zf, 1, 0), np.roll(Zf, -1, 0), np.roll(Zf, 1, 1), np.roll(Zf, -1, 1)]) >= Zf - 1e-6)
    nearer &= ~np.isin(grid.ch, s["code_codes"])
    if nearer.any():
        ec = edge_chars(gx * CELL_ASPECT, gy)
        grid.ch[nearer] = ec[nearer]
        rgb = grid.rgb.astype(np.float64)
        grid.rgb[nearer] = np.clip(rgb[nearer] * (1 - EDGE_MIX) + 255 * EDGE_MIX * 0.85, 0, 255).astype(np.uint8)
    # glass vase (see-through: only empty cells or grazing edges)
    gl = vis & show & (m["kind"] == K["glass"])
    gp, gcell = zpick(col, row, z, gl)
    if len(gp):
        nn = m["nor"][gp]
        vv = unit(cam.position[None] - P[gp])
        fres = 1 - np.abs((nn * vv).sum(1))
        key = unit(np.array(KEY_DIR))
        spec = np.clip((unit(key[None] + vv) * nn).sum(1), 0, 1) ** 40
        val = np.clip((fres - GLASS_FRESNEL) / (1 - GLASS_FRESNEL), 0, 1) * GLASS_GAIN + spec * 1.2
        empty = flat_ch[gcell] == 0
        front = z[gp] < flat_z[gcell]
        draw = (val > 0.08) & (empty | (front & (val > 0.45)))
        gi = np.minimum((val * len(GLASS_CHARS)).astype(int), len(GLASS_CHARS) - 1)
        gcode = s["glass_codes"][gi]
        gc = m["col"][gp] * 255 * (0.35 + 0.65 * np.clip(val, 0, 1))[:, None]
        gq = cq[gp]
        gcode = np.where(gq > CODE_BAND, codeglyph[:1].repeat(len(gp)) if len(codeglyph) else gcode, gcode)
        gc = gc * clight[gp][:, None]
        gcode = np.where(band[gp], s["code_codes"][(m["hash"][gp] * len(CODE_CHARS)).astype(int) % len(CODE_CHARS)], gcode)
        flat_ch[gcell[draw]] = gcode[draw]
        flat_rgb[gcell[draw]] = np.clip(gc[draw], 0, 255).astype(np.uint8)
    # water
    wt = vis & show & (m["kind"] == K["water"])
    wp, wcell = zpick(col, row, z, wt)
    if len(wp):
        empty = flat_ch[wcell] == 0
        wc = m["col"][wp] * 255 * WATER_GAIN * clight[wp][:, None]
        wi = (m["hash"][wp] * len(WATER_CHARS)).astype(int) % len(WATER_CHARS)
        flat_ch[wcell[empty]] = s["water_codes"][wi][empty]
        flat_rgb[wcell[empty]] = np.clip(wc[empty], 0, 255).astype(np.uint8)
    return cam


def petals(s, phase, grid, cam, alpha=1.0):
    pt = s["petal"]
    t = (phase * pt["cyc"] + pt["off"]) % 1
    sw = TAU * (PETAL_SPIN * t + pt["off"])
    P = pt["p0"] + s["wdir"][None] * (PETAL_DRIFT * t * t)[:, None]
    P[:, 1] += -PETAL_FALL * t * t + PETAL_LIFT * np.sin(math.pi * t)
    P[:, 0] += PETAL_SWIRL * np.sin(sw); P[:, 2] += PETAL_SWIRL * np.cos(sw)
    spin = np.abs(np.cos(sw * 0.5 + pt["off"] * 3))
    fade = np.clip(np.minimum(t, 1 - t) / PETAL_FADE, 0, 1) * alpha
    col, row, z, vis = cam.project(P, COLS, ROWS, CELL_ASPECT)
    near = np.clip((CAM_DIST + 1.2 - z) / 2.4, 0, 1)
    em = (1 - spin)[:, None]
    c = (np.array(PETAL_RGB) * (1 - em) + np.array(PETAL_EDGE_RGB) * em) * (0.35 + 0.65 * near * fade)[:, None]
    for i in np.argsort(-z):
        if not vis[i] or fade[i] <= 0.02:
            continue
        x, y = int(col[i]), int(row[i])
        cc = tuple(int(v) for v in np.clip(c[i], 0, 255))
        g = PETAL_FACE[min(int(spin[i] * len(PETAL_FACE)), len(PETAL_FACE) - 1)]
        grid.put_z(x, y, z[i], g, cc)
        if z[i] < PETAL_BIG:
            grid.put_z(x + 1, y, z[i], g, cc)
            if z[i] < PETAL_BIG - 0.5:
                grid.put_z(x, y + 1, z[i], g, cc); grid.put_z(x + 1, y + 1, z[i], g, cc)


def dust(s, phase, grid, cam, alpha=1.0):
    d = s["dust"]
    tw = (0.5 + 0.5 * np.sin(TAU * (DUST_TWINKLE * phase * d["k"] + d["off"]))) * alpha
    P = d["p"] + np.stack([np.sin(TAU * (phase + d["off"])), np.zeros(len(tw)), np.cos(TAU * (phase + d["off"] * 2))], 1) * 0.08
    col, row, z, vis = cam.project(P, COLS, ROWS, CELL_ASPECT)
    for i in range(len(tw)):
        lvl = int(tw[i] * len(DUST_CHARS))
        if lvl <= 0 or not vis[i]:
            continue
        c = tuple(int(v) for v in np.array(DUST_RGB) * (0.3 + 0.7 * tw[i]) * np.clip(CAM_DIST / z[i], 0.4, 1.2).clip(0, 1))
        grid.put_z(int(col[i]), int(row[i]), z[i], DUST_CHARS[min(lvl, len(DUST_CHARS)) - 1], c)


def frame(s, phase, grid, az=None, reveal=None, t_code=0, extras=1.0):
    phase = phase % 1
    az = CAM_AZ0 + TAU * ORBITS * phase if az is None else az
    cam = render(s, phase, grid, az, reveal, t_code)
    if extras > 0:
        petals(s, phase, grid, cam, extras)
        dust(s, phase, grid, cam, extras)


def setup():
    m = rosegeo.build(rosegeo.DEFAULT, SEED)
    rng = np.random.default_rng(SEED + 1)
    m["hash2"] = rng.random(len(m["pos"]))
    w = unit(np.array(WIND_DIR, float))
    s = {"m": m, "wdir": w, "code_codes": codes_of(CODE_CHARS), "glass_codes": codes_of(GLASS_CHARS),
         "water_codes": codes_of(WATER_CHARS)}
    heads = m["heads"]
    owner = m["owner"]
    ox = np.where(owner >= 0, (heads[np.maximum(owner, 0)] @ w), 0.0)
    s["ox"] = ox
    proj = m["pos"] @ w
    s["wnorm"] = (proj - proj.min()) / (np.ptp(proj) + 1e-9)
    y = m["pos"][:, 1]
    s["ynorm"] = (y - y.min()) / (np.ptp(y) + 1e-9)
    s["order"] = np.clip(s["ynorm"] * (1 - REVEAL_SOFT) + m["hash"] * REVEAL_SOFT, 0, 1)
    k = rng.integers(0, len(heads), PETALS)
    s["petal"] = {"p0": heads[k] + rng.normal(0, 0.08, (PETALS, 3)),
                  "cyc": rng.integers(PETAL_CYCLES[0], PETAL_CYCLES[1] + 1, PETALS), "off": rng.random(PETALS)}
    a = rng.uniform(0, TAU, DUST); r = DUST_R * np.sqrt(rng.uniform(0.15, 1, DUST))
    s["dust"] = {"p": np.stack([np.cos(a) * r, rng.uniform(DUST_Y[0], DUST_Y[1], DUST), np.sin(a) * r], 1),
                 "off": rng.random(DUST), "k": rng.integers(1, DUST_TWINKLE + 1, DUST)}
    return s


def scene(s, grid):
    """① Finished scene = first frame of the motion."""
    frame(s, 0.0, grid)


def intro(s, p, grid):
    """② Code climbs from the bottom of the vase and knits the bouquet while the camera swings in. p=1 equals the scene."""
    if p >= 1:
        frame(s, 0.0, grid)
        return
    e = 1 - (1 - p) ** 3
    frame(s, 0.0, grid, az=CAM_AZ0 - INTRO_SPIN * (1 - e), reveal=p, t_code=int(p * INTRO_SECONDS * CODE_FLICKER),
          extras=max(0.0, p * 2 - 1))


def motion(s, t, phase, grid):
    """③ The camera orbits once, the wind bends the stems and petals fly; at the end it scatters and re-knits as code."""
    frame(s, phase, grid, t_code=int(t * CODE_FLICKER))


if __name__ == "__main__":
    main(globals())
