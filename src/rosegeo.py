"""Procedural 3D bouquet as a dense oriented point cloud: roses (spiral petals), stems, leaves, glass vase.
World: y up, vase base at y=0. Every point carries: position, normal, base colour (0..1), kind, owner stem, height weight."""
import math
import numpy as np

KIND = {"petal": 0, "sepal": 1, "stem": 2, "leaf": 3, "glass": 4, "water": 5}
GOLD = math.pi * (3 - math.sqrt(5))


def basis(axis):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    h = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 0, 1.0])
    u = np.cross(a, h); u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return u, v, a


def _normals(f, s, t, eps=1e-3):
    p = f(s, t)
    ds = f(s + eps, t) - f(s - eps, t)
    dt = f(s, t + eps) - f(s, t - eps)
    n = np.cross(ds, dt)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    return p, n


def _profile(phi0, curl, L, r0, n=48):
    """petal centre-line in (rho, h): start at ring r0, angle from vertical phi(s) = phi0 + curl*s^2, integrated."""
    ss = np.linspace(0, 1, n)
    phi = phi0 + curl * ss * ss
    ds = L / (n - 1)
    rho = r0 + np.concatenate([[0], np.cumsum(np.sin(phi[:-1]) * ds)])
    h = np.concatenate([[0], np.cumsum(np.cos(phi[:-1]) * ds)])
    return ss, rho, h


def rose(center, axis, size, rng, cfg):
    """Spiral rose head: layers of cupped petals wrapped around a bud; outer petals open and roll back at the tip."""
    u, v, a = basis(axis)
    P, N, C = [], [], []
    th0 = rng.uniform(0, 2 * math.pi)
    k = 0
    nl = len(cfg["layers"])
    base_drop = cfg["base_drop"] * size
    for layer, (count, phi0, curl, length, ring, width) in enumerate(cfg["layers"]):
        for i in range(count):
            th = th0 + k * GOLD + layer * 0.37
            k += 1
            aw = width * math.pi / count
            L = size * length * rng.uniform(0.92, 1.08)
            ss, prho, ph = _profile(phi0 + rng.uniform(-0.05, 0.05), curl, L, size * ring)
            drop = base_drop * layer / max(nl - 1, 1)

            def f(s, t, th=th, aw=aw, ss=ss, prho=prho, ph=ph, L=L, drop=drop):
                s = np.clip(s, 0, 1)
                top = 1 - cfg["round_top"] * t * t                       # rounded petal tip
                se = s * top
                rho = np.interp(se, ss, prho)
                h = np.interp(se, ss, ph) - drop
                shape = np.power(np.clip(s, 1e-4, 1), 0.35)
                al = t * aw * shape
                rho = rho + cfg["cup"] * size * t * t * s * s               # edges flare slightly
                ang = th + al
                return (np.cos(ang)[..., None] * u + np.sin(ang)[..., None] * v) * rho[..., None] + h[..., None] * a + center

            n = int(cfg["petal_pts"] * (0.5 + 0.5 * length / cfg["layers"][-1][3]))
            s = np.sqrt(rng.random(n)); t = rng.uniform(-1, 1, n)
            p, nn = _normals(f, s, t)
            P.append(p); N.append(nn)
            edge = np.clip(np.maximum(np.abs(t) ** 3, s ** 4), 0, 1)
            depth = layer / (nl - 1)
            col = cfg["inner"] * (1 - depth) + cfg["outer"] * depth
            col = col * (cfg["base_dark"] + (1 - cfg["base_dark"]) * s)[:, None]
            col = col * (1 - edge[:, None] * 0.4) + cfg["edge"] * edge[:, None] * 0.4
            C.append(col)
    P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C)
    sp = []
    for i in range(5):
        th = th0 + i * 2 * math.pi / 5
        n = cfg["sepal_pts"]
        s = rng.random(n); t = rng.uniform(-1, 1, n) * (1 - s)
        L = size * 0.7
        rho = size * 0.1 + L * s * 0.8
        h = -base_drop - size * 0.05 - L * s * 0.5 + L * s * s * 0.25
        ang = th + t * 0.22
        sp.append((np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v) * rho[:, None] + h[:, None] * a + center)
    return P, N, C, np.concatenate(sp)


def tube(a, b, ctrl, radius, npts, rng):
    t = rng.random(npts); w = rng.uniform(0, 2 * math.pi, npts)
    p = ((1 - t) ** 2)[:, None] * a + (2 * (1 - t) * t)[:, None] * ctrl + (t * t)[:, None] * b
    d = (2 * (1 - t))[:, None] * (ctrl - a) + (2 * t)[:, None] * (b - ctrl)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    h = np.where(np.abs(d[:, :1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
    e1 = np.cross(d, h); e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
    e2 = np.cross(d, e1)
    n = np.cos(w)[:, None] * e1 + np.sin(w)[:, None] * e2
    return p + n * radius, n, t


def leaf(base, direction, side, length, width, npts, rng):
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    s_ = np.asarray(side, float); s_ = s_ - d * (s_ @ d); s_ /= np.linalg.norm(s_)
    up = np.cross(d, s_)
    u = rng.random(npts); v = rng.uniform(-1, 1, npts)
    w = width * np.sin(math.pi * np.clip(u, 0, 1)) ** 0.75 * (1 - 0.25 * u)
    droop = -length * 0.35 * u * u
    fold = width * 0.35 * np.abs(v)
    p = base + d * (length * u)[:, None] + s_ * (w * v)[:, None] + up * (fold + droop)[:, None]
    n = up - s_ * np.sign(v)[:, None] * 0.35 + d * (0.7 * u)[:, None]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    rib = np.exp(-(v / 0.12) ** 2)
    return p, n, rib, u


def vase(cfg, rng):
    n = cfg["glass_pts"]
    y = rng.uniform(0, cfg["height"], n); w = rng.uniform(0, 2 * math.pi, n)
    r = cfg["r_bottom"] + (cfg["r_top"] - cfg["r_bottom"]) * (y / cfg["height"]) ** 1.6
    p = np.stack([np.cos(w) * r, y, np.sin(w) * r], 1)
    nn = np.stack([np.cos(w), np.zeros(n) - 0.05, np.sin(w)], 1)
    # base disc
    m = n // 6
    rr = cfg["r_bottom"] * np.sqrt(rng.random(m)); ww = rng.uniform(0, 2 * math.pi, m)
    pb = np.stack([np.cos(ww) * rr, np.zeros(m) + 0.01, np.sin(ww) * rr], 1)
    nb = np.tile([0, -1.0, 0], (m, 1))
    # water surface
    k = n // 5
    rr = (cfg["r_bottom"] + (cfg["r_top"] - cfg["r_bottom"]) * (cfg["water"] / cfg["height"]) ** 1.6) * 0.97 * np.sqrt(rng.random(k))
    ww = rng.uniform(0, 2 * math.pi, k)
    pw = np.stack([np.cos(ww) * rr, np.zeros(k) + cfg["water"], np.sin(ww) * rr], 1)
    nw = np.tile([0, 1.0, 0], (k, 1))
    return np.concatenate([p, pb]), np.concatenate([nn, nb]), pw, nw


def build(cfg, seed=5):
    rng = np.random.default_rng(seed)
    V = cfg["vase"]
    neck = np.array([0, V["height"], 0])
    pos, nor, col, kind, owner, hgt = [], [], [], [], [], []

    def add(p, n, c, k, o, h):
        pos.append(p); nor.append(n); col.append(np.broadcast_to(c, p.shape).copy()); kind.append(np.full(len(p), KIND[k]))
        owner.append(np.full(len(p), o)); hgt.append(h)

    heads = []
    R = cfg["roses"]
    for i in range(R["count"]):
        # heads on a dome: fibonacci cap
        f = (i + 0.5) / R["count"]
        el = math.acos(1 - f * (1 - math.cos(R["cap"])))
        az = i * GOLD + 0.4
        dirv = np.array([math.sin(el) * math.cos(az), math.cos(el), math.sin(el) * math.sin(az)])
        c = np.array([0, R["dome_y"], 0]) + dirv * np.array([R["dome_r"], R["dome_ry"], R["dome_r"]])
        c += rng.normal(0, R["jitter"], 3)
        heads.append((c, dirv))
    for i, (c, dirv) in enumerate(heads):
        size = R["size"] * rng.uniform(0.85, 1.15)
        axis = dirv * 0.75 + np.array([0, 1.0, 0]) * 0.25 + rng.normal(0, 0.08, 3)
        P, N, C, SP = rose(c, axis, size, rng, cfg["petals"])
        base = c - axis / np.linalg.norm(axis) * size * 0.15
        stem_top = base
        ldir = base - neck
        h_rel = np.clip((P[:, 1] - V["height"]) / (R["dome_y"] + R["dome_ry"] - V["height"]), 0, 1.2)
        add(P, N, C, "petal", i, h_rel)
        add(SP, np.tile(axis / np.linalg.norm(axis), (len(SP), 1)), cfg["sepal_rgb"], "sepal", i,
            np.clip((SP[:, 1] - V["height"]) / (R["dome_y"] + R["dome_ry"] - V["height"]), 0, 1.2))
        # stem: from inside vase to head, bending through neck
        a = np.array([rng.normal(0, 0.05), V["water"] * 0.3, rng.normal(0, 0.05)])
        ctrl = neck + np.array([rng.normal(0, 0.03), 0.1, rng.normal(0, 0.03)])
        p, n, t = tube(a, stem_top, ctrl, cfg["stem_r"], cfg["stem_pts"], rng)
        hs = np.clip((p[:, 1] - V["height"]) / (R["dome_y"] + R["dome_ry"] - V["height"]), 0, 1.2)
        add(p, n, cfg["stem_rgb"] * (0.8 + 0.2 * rng.random((len(p), 1))), "stem", i, hs)
        # leaves along the stem (above the neck)
        for j in range(cfg["leaves_per_stem"]):
            tt = rng.uniform(0.35, 0.75)
            lb = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * ctrl + tt * tt * stem_top
            if lb[1] < V["height"] + 0.05:
                continue
            out = lb - np.array([0, lb[1], 0]); out = out / (np.linalg.norm(out) + 1e-9)
            d = out * 0.8 + np.array([0, 0.45, 0]) + rng.normal(0, 0.25, 3)
            side = np.cross(d, [0, 1, 0]) + rng.normal(0, 0.2, 3)
            lp, ln, rib, uu = leaf(lb, d, side, cfg["leaf_len"] * rng.uniform(0.8, 1.2), cfg["leaf_w"], cfg["leaf_pts"], rng)
            lc = cfg["leaf_rgb"] * (0.75 + 0.25 * uu)[:, None] * (1 - 0.15 * rng.random((len(lp), 1))) + cfg["rib_rgb"] * rib[:, None] * 0.4
            hl = np.clip((lp[:, 1] - V["height"]) / (R["dome_y"] + R["dome_ry"] - V["height"]), 0, 1.2)
            add(lp, ln, lc, "leaf", i, hl)
    gp, gn, wp, wn = vase(V, rng)
    add(gp, gn, cfg["glass_rgb"], "glass", -1, np.zeros(len(gp)))
    add(wp, wn, cfg["water_rgb"], "water", -1, np.zeros(len(wp)))
    out = dict(pos=np.concatenate(pos), nor=np.concatenate(nor), col=np.concatenate(col),
               kind=np.concatenate(kind), owner=np.concatenate(owner), h=np.concatenate(hgt))
    out["hash"] = rng.random(len(out["pos"]))
    out["heads"] = np.array([c for c, _ in heads])
    return out


DEFAULT = {
    "roses": {"count": 9, "cap": 1.25, "dome_y": 1.62, "dome_r": 0.6, "dome_ry": 0.4, "size": 0.25, "jitter": 0.02},
    "petals": {
        # count, open angle, curl, length (x size), ring radius (x size), width (overlap)
        "layers": [(3, -0.05, -0.2, 1.0, 0.02, 1.5), (4, 0.02, -0.05, 1.0, 0.07, 1.45),
                   (5, 0.12, 0.15, 1.0, 0.13, 1.35), (6, 0.26, 0.55, 0.98, 0.19, 1.3), (7, 0.44, 1.05, 0.95, 0.25, 1.25)],
        "cup": 0.12, "round_top": 0.12, "base_drop": 0.45, "base_dark": 0.72, "petal_pts": 1500, "sepal_pts": 120,
        "inner": np.array([0.95, 0.25, 0.55]), "outer": np.array([1.0, 0.4, 0.68]), "edge": np.array([1.0, 0.78, 0.88]),
    },
    "sepal_rgb": np.array([0.28, 0.45, 0.2]),
    "stem_r": 0.014, "stem_pts": 1500, "stem_rgb": np.array([0.33, 0.5, 0.24]),
    "leaves_per_stem": 3, "leaf_len": 0.34, "leaf_w": 0.1, "leaf_pts": 1400,
    "leaf_rgb": np.array([0.26, 0.55, 0.2]), "rib_rgb": np.array([0.55, 0.75, 0.4]),
    "vase": {"height": 1.0, "r_bottom": 0.2, "r_top": 0.27, "water": 0.68, "glass_pts": 14000},
    "glass_rgb": np.array([0.7, 0.85, 0.9]), "water_rgb": np.array([0.45, 0.65, 0.7]),
}
