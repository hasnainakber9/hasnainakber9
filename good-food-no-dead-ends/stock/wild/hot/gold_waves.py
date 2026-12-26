"""Black satin rolling in slow waves, with fine gold threads woven through it and gold dust in the light. Every wave completes a whole
number of cycles per loop."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=8, frames=250, title="Luxury black and gold wave background with flowing silk fabric and golden lines, seamless loop, 3D render",
            stills=("Black and gold silk waves rising to a tall peak, luxury abstract background with fine golden lines", "Low rolling black and gold waves, elegant dark luxury background with flowing golden lines"),
    keywords="gold, black, luxury, wave, background, silk, golden, abstract, elegant, satin, fabric, lines, flowing, premium, seamless loop, 3d render, animation, "
             "award, awards ceremony, stage, glitter, particles, shiny, cloth, smooth, curve, motion background, looping, vip, invitation, backdrop, wallpaper, presentation, "
             "rich, glamour, fashion, celebration, event, title, copy space, modern, dark, texture, drapery, business, banner")
# (wavelengths across x and y, cycles per loop, height, phase); drop keeps the back sheet clear of the front one: with less it pokes through somewhere in the loop
SHEETS = [dict(z=0.0, y=0.0, w=[(.55, .10, 1, .42, 0.0), (1.05, -.32, -1, .17, 1.3), (.28, .55, 1, .26, 2.6), (1.9, .55, 1, .055, .7)], n=26),
          dict(z=-1.05, y=2.55, drop=.32, w=[(.42, -.12, -1, .40, 2.0), (.95, .30, 1, .20, .4), (.25, .42, 1, .18, 4.1), (1.7, -.5, -1, .05, 2.2)], n=20)]
def height(S, X, Y, t):
    h = 0; dy = 0
    for kx, ky, c, a, p in S["w"]: q = TAU * (X * kx / 2.2 + Y * ky / 2.2 - c * t) + p; h = h + a * np.sin(q); dy = dy + a * .20 * np.cos(q)
    return h, dy
def build(preview=False):
    nx, ny = (260, 130) if preview else (620, 300); x = np.linspace(-6.2, 6.2, nx); X, V_ = np.meshgrid(x, np.linspace(-1, 1, ny), indexing="ij"); F = [(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1) for i in range(nx - 1) for j in range(ny - 1)]
    satin, N, L = kit._new_mat("satin"); b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (.0022, .0019, .0020, 1); b.inputs["Roughness"].default_value = .36; b.inputs["Specular IOR Level"].default_value = .55; b.inputs["Sheen Weight"].default_value = .06; b.inputs["Coat Weight"].default_value = .18; b.inputs["Coat Roughness"].default_value = .22; b.inputs["Coat Tint"].default_value = (1, .86, .66, 1)
    g = gold("thread", (1.0, .60, .20), .20); out = []; HW = 1.75
    for S in SHEETS:
        ob = mesh("sheet", np.zeros((nx * ny, 3)), F, satin); rng = np.random.default_rng(len(out) + 4)
        m = 420 if not preview else 200; u = np.linspace(-6.2, 6.2, m); vs = np.concatenate([[-1.0, 1.0], np.clip(-.86 + 1.72 * (np.arange(S["n"]) / (S["n"] - 1)) ** 1.35, -1, 1)]); cu = tube("threads", [np.zeros((m, 3)) for _ in vs], .0048, g, res=2); r = np.concatenate([[3.6, 3.6], .55 + 1.1 * rng.random(S["n"]) ** 3])
        for sp, q in zip(cu.data.splines, r): sp.points.foreach_set("radius", np.full(m, q, np.float32))
        out.append((S, ob, cu, vs, u))
    def width(x_, t, S): return HW * (1 + .22 * np.sin(TAU * (x_ * .11 - t) + S["z"] * 5) + .10 * np.sin(TAU * (x_ * .23 + t) + 1))
    def pos(S, X, V, t):
        W = width(X, t, S); base = .55 * np.sin(TAU * (X * .075) + .8 + 2.1 * S["y"]) + .12 * np.sin(TAU * (X * .12 - t) + 2); Y = V * W * .92; h, dy = height(S, X, Y, t); return X, S["y"] + Y + dy + base, S["z"] - S.get("drop", 0) + h
    mote = ball("mote", gold("dustg", (1, .66, .28), .25), 1, 2); dust = Drift(mote, 170, (-4.6, -2.6, -.2), (4.6, 3.8, 2.6), (.004, .017), 8, +1, 0, .35); spark = ball("spark", glow("spark", (1, .62, .22), 4.5), 1, 1); sp2 = Drift(spark, 90, (-4.6, -2.8, -.2), (4.6, 3.8, 2.6), (.003, .010), 18, +1, 0, .35)
    studio_world((.20, .13, .07), .05, [(-1, (0, 0, 0)), (.0, (.010, .007, .004)), (.18, (.05, .032, .016)), (.40, (.55, .38, .20)), (.50, (1.5, 1.12, .70)), (.58, (.20, .13, .07)), (.80, (.03, .02, .012)), (.90, (.75, .55, .34)), (1, (.9, .66, .42))])
    kit.area("key", (-5, 4.5, 4.2), (0, 0, 0), 1.6, 330, (1, .80, .54)); kit.area("streak", (4.5, 5.5, 3.0), (.5, .5, 0), 1.0, 260, (1, .74, .44)); kit.area("front", (2.0, -5, 4.5), (0, 0, 0), 2.5, 90, (1, .86, .66))
    def update(t, cam):
        for S, ob, cu, vs, u in out:
            P = np.stack(pos(S, X, V_, t), -1).reshape(-1, 3); ob.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); ob.data.update()
            for sp, v in zip(cu.data.splines, vs): q = np.stack(pos(S, u, np.full(len(u), v), t), 1); q[:, 2] += .0035; sp.points.foreach_set("co", np.concatenate([q, np.ones((len(u), 1))], 1).astype(np.float32).ravel())
            cu.data.update_tag()
        dust.pose(t); sp2.pose(t)
    return dict(centre=(0, .75, .02), H=3.2, lens=52, fstop=2.8, elev=34, fill=1.0, focus=(0, -.35, .2), exposure=.30, samples=14, look="AgX - High Contrast", update=update)
