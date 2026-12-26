"""Seamless flight through a volumetric nebula, native 4K, no Blender.

  python nebula.py <variant> <out_dir> [--res 3840x2160 --frames 250 --only 1,60 --tag _x]

The cloud is a periodic cube of synthesised noise (every wave fits the cube exactly) lit by a few young stars; nebula.c marches
rays through it. The camera flies along a whole-number vector of the cube, so frame 251 is frame 1. Stars sit in the same cube.
"""
import argparse, ctypes, os, subprocess, sys, time
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); TAU = 2 * np.pi; N = 256
COMMON = ("nebula, space, galaxy, cosmos, universe, stars, seamless loop, 4k, motion background, animation, astronomy, deep space, flight, fly through, "
          "sci-fi, abstract, background, starfield, interstellar, cosmic, outer space, milky way, night sky, 3d render, looping, travel, science, "
          "dust, gas cloud, glowing, stellar, celestial, meditation, astrology, backdrop, visual, stage background, wallpaper, fantasy")
VARIANTS = dict(
    nebula_violet=dict(seed=11, L=(1, 0, 1), thr=0.60, dens=34, gain=2.6, glowk=.02, expo=1.0, carve=.22, core=1.0, pal=[(.02, .06, .50), (.07, .24, 1.0), (.42, .12, 1.0), (1.0, .16, .62), (1.0, .46, .84)], glow=[(1.0, .72, .86), (.95, .16, .66), (.16, .10, .62)],
        META=dict(title="Flying through a violet and blue nebula in deep space with glowing stars, seamless loop, 4K background", category=16, keywords=COMMON + ", blue, purple, violet, pink")),
    nebula_ember=dict(seed=29, L=(0, 1, 1), thr=0.60, dens=34, gain=2.6, glowk=.02, expo=1.0, carve=.22, core=1.0, pal=[(.00, .07, .20), (.01, .26, .42), (.70, .10, .05), (1.0, .34, .05), (1.0, .76, .40)], glow=[(1.0, .80, .48), (1.0, .36, .06), (.03, .16, .30)],
        META=dict(title="Flying through a golden orange and blue nebula with star clusters in outer space, seamless loop, 4K background", category=16, keywords=COMMON + ", gold, orange, blue, amber")),
)

def grf(rng, beta, kmin=1.0):
    """Periodic Gaussian random field, power ~ k^-beta, unit variance."""
    k = np.fft.fftfreq(N, 1 / N); kz = np.fft.rfftfreq(N, 1 / N); kk = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None, :] ** 2)
    F = np.fft.rfftn(rng.standard_normal((N, N, N)).astype(np.float32)); F *= np.where(kk >= kmin, np.maximum(kk, 1) ** (-beta / 2), 0) * np.exp(-(kk / (N * .42)) ** 4)
    f = np.fft.irfftn(F, s=(N, N, N), axes=(0, 1, 2)).astype(np.float32); return (f - f.mean()) / f.std()

def volumes(V):
    rng = np.random.default_rng(V["seed"]); ix = np.stack(np.meshgrid(*[np.arange(N, dtype=np.float32)] * 3, indexing="ij"))
    warp = np.stack([grf(rng, 4.6) for _ in range(3)]) * (N * .050); at = ix + warp
    samp = lambda f: ndi.map_coordinates(f, at, order=1, mode="grid-wrap")
    big = grf(rng, 4.4); ridge = samp(np.exp(-np.abs(grf(rng, 3.7)) * 1.5)); ridge2 = samp(np.exp(-np.abs(grf(rng, 3.4, 5)) * 1.6))
    st = .40 * (.5 + .5 * np.tanh(big * .9)) + .42 * ridge + .22 * ridge2
    det = np.exp(-np.abs(ndi.gaussian_filter(grf(rng, 3.3, 3), 1.7, mode="wrap")[::2, ::2, ::2]) * 1.7); det = (det - det.mean()) / det.std() * .5
    col = .5 + .5 * np.tanh(grf(rng, 4.8) * .75 + .25 * grf(rng, 3.6))
    # young stars light the gas around them: sources in half-clear places, light falls off with distance and is eaten by dense gas
    src = np.zeros((N, N, N), np.float32); P = []
    while len(P) < 9:
        p = rng.integers(0, N, 3)
        if .38 < st[tuple(p)] < .56 and all(np.linalg.norm((p - q + N / 2) % N - N / 2) > N * .24 for q in P): P.append(p); src[tuple(p)] = rng.uniform(.5, 1.2)
    k = np.minimum(np.arange(N), N - np.arange(N)); r = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None, :] ** 2) / N
    ker = np.exp(-r / .10) / (1 + (r / .060) ** 2); L = np.fft.irfftn(np.fft.rfftn(src) * np.fft.rfftn(ker.astype(np.float32)), s=(N, N, N), axes=(0, 1, 2))
    L = np.clip(L, 0, None) * np.exp(-1.2 * np.clip(ndi.gaussian_filter(st, 5, mode="wrap") - .55, 0, 1) * 4); L = L / np.quantile(L, .97)
    st = (st - st.min()) / (st.max() - st.min()); print("structure quantiles", np.quantile(st, [.1, .5, .8, .95]).round(2), flush=True)
    # light from the bright core dead ahead: how much gas lies between each point and it (whole-voxel shifts along the flight line, so it still repeats)
    blk = np.clip(st - V["thr"] + .04, 0, None); ax = [i for i in range(3) if V["L"][i]]; sh = sum(np.roll(blk, (-i,) * len(ax), ax) for i in range(2, 44, 3)); core = np.exp(-sh * 1.9)
    return np.ascontiguousarray(np.stack([st, core, np.clip(col, 0, 1), 1.5 * np.tanh(L / 1.5)], -1).astype(np.float32)), np.array(P) / N, src[tuple(np.array(P).T)], np.ascontiguousarray(det.astype(np.float32))

class Nebula:
    def __init__(self, name):
        self.V = V = VARIANTS[name]; so = os.path.join(HERE, "__pycache__", "nebula.so"); c = os.path.join(HERE, "nebula.c"); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", c, "-o", so, "-lm"], check=True)
        self.lib = ctypes.CDLL(so); self.vol, self.suns, self.sunw, self.det = volumes(V); rng = np.random.default_rng(V["seed"] + 1)
        self.L = np.array(V["L"], float); self.far = 1.75; f = self.L / np.linalg.norm(self.L); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); self.B = np.stack([r, np.cross(r, f), f])
        n = 900; self.sp = rng.random((n, 3)); self.sb = rng.pareto(1.6, n) * .10 + .03; self.sc = rng.random(n); self.sph = rng.random(n) * TAU
        self.sp = np.concatenate([self.sp, self.suns]); self.sb = np.concatenate([self.sb, 3.0 * self.sunw]); self.sc = np.concatenate([self.sc, np.full(len(self.suns), .5)]); self.sph = np.concatenate([self.sph, np.zeros(len(self.suns))])
        m = 5200; self.bg = np.concatenate([rng.uniform(-1.15, 1.15, (m, 2)), (rng.pareto(1.9, m)[:, None] * .035 + .012), rng.random((m, 1)), rng.random((m, 1)) * TAU], 1)
        # what lies at infinity, straight ahead: a glowing core in thin far cloud, drawn once and only ever rolled with the camera
        h, w = 540, 1152; Y, X = np.mgrid[0:h, 0:w]; X = (X + .5 - w / 2) / (h / 2); Y = (Y + .5 - h / 2) / (h / 2); q = np.fft.fftfreq(1152)[:, None] ** 2 + np.fft.rfftfreq(1152)[None] ** 2
        def cloud(beta): f = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((1152, 1152))) * np.where(q > 0, np.maximum(q, 1e-7) ** (-beta / 4), 0)); f = f[:h, :w]; return (f - f.mean()) / f.std()
        c1, c2 = cloud(3.6), cloud(3.0); rr = np.hypot(X * .80 + .06 * c1, Y * 1.05 + .06 * c2); wisp = np.exp(-np.abs(c2) * 1.3); g0, g1, g2 = (np.array(c_)[None, None] for c_ in V["glow"])
        self.back = ((3.2 * np.exp(-(rr / .050) ** 1.25) + .22 * np.exp(-rr / .10))[..., None] * g0 + (.70 * np.exp(-rr / .17) * (.6 + .7 * wisp))[..., None] * g1 + (.075 * np.exp(-rr / .95) * (.35 + .9 * wisp) * np.clip(.8 + .35 * c1, .1, 2))[..., None] * g2).astype(np.float32)
        off = np.stack(np.meshgrid(*[np.arange(-2, 5)] * 3, indexing="ij"), -1).reshape(-1, 3); self.off = off
    def frame(self, t, W, H, fi=0):
        a = .055 * np.sin(TAU * t); R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); M = R @ self.B
        pos = (.13, .37, .21) + self.L * (t % 1.0); th = .52 if W >= H else .80; V = self.V
        GW, GH = (W * 2 // 3, H * 2 // 3) if max(W, H) > 2000 else (W, H)   # the gas is soft: marched at 1440p and enlarged under stars drawn at full size
        out = np.zeros((GH, GW, 4), np.float32); pal = np.array(V["pal"], np.float32); prm = np.array([V["thr"], V["dens"], V["gain"], self.far, V["glowk"], .15, V["carve"], V["core"]], np.float32)
        fp = lambda x, ty: x.ctypes.data_as(ctypes.POINTER(ty)); pd = np.ascontiguousarray(pos % 1.0, np.float64); Mf = np.ascontiguousarray(M, np.float32)
        self.lib.render(fp(self.vol, ctypes.c_float), N, fp(self.det, ctypes.c_float), N // 2, GW, GH, fp(pd, ctypes.c_double), fp(Mf, ctypes.c_float), ctypes.c_float(th), fp(pal, ctypes.c_float), fp(prm, ctypes.c_float), fi, fp(out, ctypes.c_float))
        out = np.stack([ndi.uniform_filter(out[..., c_], 3, mode="nearest") for c_ in range(4)], -1)                      # evens out the interleaved sampling pattern
        if GW != W: out = np.stack([np.asarray(Image.fromarray(out[..., c_]).resize((W, H), Image.BICUBIC)) for c_ in range(4)], -1)
        T = np.clip(out[..., 3], 0, 1); im = np.clip(out[..., :3], 0, None); deep = np.array([.0016, .0022, .0065], np.float32)
        h, w = self.back.shape[:2]; yy, xx = np.mgrid[0:H // 4, 0:W // 4]; xx = (xx + .5 - W / 8) * 540 * 4 / H; yy = (yy + .5 - H / 8) * 540 * 4 / H; cs, sn = np.cos(a), np.sin(a); at = [yy * cs - xx * sn + h / 2 - .5, xx * cs + yy * sn + w / 2 - .5]
        bk = np.stack([np.asarray(Image.fromarray(ndi.map_coordinates(self.back[..., c_], at, order=1, mode="nearest").astype(np.float32)).resize((W, H), Image.BICUBIC)) for c_ in range(3)], -1); im = im + T[..., None] * (deep + np.clip(bk, 0, None))
        # stars: those in the cloud stream past, the distant ones stand still
        P = (self.sp[None] + self.off[:, None] - pd % 1.0).reshape(-1, 3); idx = np.tile(np.arange(len(self.sp)), len(self.off)); c = P @ M.T; k = (c[:, 2] > .05) & (c[:, 2] < self.far); c, idx = c[k], idx[k]
        x = c[:, 0] / c[:, 2] / th * H / 2 + W / 2; y = H / 2 - c[:, 1] / c[:, 2] / th * H / 2; z = c[:, 2]
        flux = self.sb[idx] * .16 / z ** 2 * kstep(self.far, self.far * .6, z) * kstep(.05, .16, z) * (1 + .18 * np.sin(TAU * 2 * t + self.sph[idx])); tr = z / self.far
        b = self.bg; bx = b[:, 0] * W / 2 * np.cos(a) + b[:, 1] * W / 2 * np.sin(a) + W / 2; by = H / 2 - (b[:, 1] * W / 2 * np.cos(a) - b[:, 0] * W / 2 * np.sin(a)); bf = b[:, 2] * (1 + .25 * np.sin(TAU * 2 * t + b[:, 4]))
        x, y, flux, tr, hue = (np.concatenate(q) for q in ((x, bx), (y, by), (flux, bf), (tr, np.ones(len(b))), (self.sc[idx], b[:, 3])))
        S = np.zeros_like(im); u = H / 2160.0; tint = np.stack([np.interp(hue, [0, .3, .6, 1], c_) for c_ in ([.62, 1, 1, 1], [.76, .97, .90, .74], [1, .96, .74, .52])], 1)
        for i in np.nonzero((x > -40) & (x < W + 40) & (y > -40) & (y < H + 40))[0]:
            xi, yi = int(np.clip(x[i], 0, W - 1)), int(np.clip(y[i], 0, H - 1)); f = flux[i] * T[yi, xi] ** tr[i]
            if f < .004: continue
            sg = (.80 + 1.45 * min(f, 9) ** .34) * max(u, .5); rad = int(np.ceil(sg * (4 if f < .5 else 9))); x0, x1, y0, y1 = max(0, int(x[i]) - rad), min(W, int(x[i]) + rad + 2), max(0, int(y[i]) - rad), min(H, int(y[i]) + rad + 2)
            if x0 >= x1 or y0 >= y1: continue
            dx = np.arange(x0, x1) + .5 - x[i]; dy = (np.arange(y0, y1) + .5 - y[i])[:, None]; r2 = dx * dx + dy * dy; g = np.exp(-r2 / (2 * sg * sg))
            amp = min(f, 3.0) * 1.6; w = g * amp
            if f >= .5: w = w + amp * .10 / (1 + (r2 / (sg * sg)) ** 1.25) * np.clip(1 - np.sqrt(r2) / rad, 0, 1)
            S[y0:y1, x0:x1] += (w[..., None] * (tint[i] * .75 + .25)).astype(np.float32)
        im = im + S
        # bloom, exposure, filmic curve, fine grain against banding
        h = np.minimum(im[:H // 4 * 4, :W // 4 * 4].reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3)), 4.0)
        bl = sum(wt * np.stack([ndi.gaussian_filter(h[..., c_], sg * u / 4 * 4, mode="nearest") for c_ in range(3)], -1) for sg, wt in ((5, .10), (22, .09), (70, .07)))
        bl = np.stack([np.asarray(Image.fromarray(bl[..., c_].astype(np.float32)).resize((W, H), Image.BICUBIC)) for c_ in range(3)], -1); im = (im + bl) * V["expo"]
        lum = im @ np.array([.25, .60, .15], np.float32); im = im + np.clip(lum - .9, 0, None)[..., None] * .35       # very bright places run to white
        im = 1 - np.exp(-im * 1.15); im = np.clip(im, 0, 1) ** (1 / 2.2); im = im * (1 - .55) + .55 * im * im * (3 - 2 * im)
        rng = np.random.default_rng(1000 + fi); im = im * 255 + rng.normal(0, 1.1, (H, W, 1)); return Image.fromarray(np.clip(im + .5, 0, 255).astype(np.uint8))

def kstep(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("out"); ap.add_argument("--res", default="3840x2160"); ap.add_argument("--frames", type=int, default=250); ap.add_argument("--only"); ap.add_argument("--tag", default="")
    a = ap.parse_args(); W, H = map(int, a.res.split("x")); os.makedirs(a.out, exist_ok=True); t0 = time.time(); neb = Nebula(a.name); print(f"built in {time.time() - t0:.0f}s", flush=True)
    for f in ([int(v) for v in a.only.split(",")] if a.only else range(1, a.frames + 1)):
        p = os.path.join(a.out, f"{a.name}{a.tag}_{f:04d}.png")
        if os.path.exists(p): continue
        t1 = time.time(); neb.frame((f - 1) / a.frames, W, H, f).save(p[:-4] + ".part.png", compress_level=2); os.replace(p[:-4] + ".part.png", p); print(f"{a.name} frame {f} {time.time() - t1:.1f}s", flush=True)
