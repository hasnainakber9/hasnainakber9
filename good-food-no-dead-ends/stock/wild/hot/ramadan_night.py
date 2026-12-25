"""Ramadan night: a moonlit domed mosque among violet dunes, a huge glowing crescent, brass lanterns standing in the sand and hanging
from above. The sky on the left stays clear for text."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=8, title="Ramadan night background with glowing crescent moon, mosque and lanterns in desert dunes, copy space, seamless loop, 3D render",
    keywords="ramadan, ramadan kareem, mosque, crescent moon, lantern, night, desert, dunes, background, islamic, eid mubarak, eid, copy space, seamless loop, 3d render, animation, "
             "purple, violet, stars, fanous, muslim, arabic, holy month, iftar, islam, religion, celebration, greeting, holiday, glowing, moonlight, spiritual, 2027, looping, "
             "motion background, minaret, dome, architecture, magical, peaceful, festival, middle east, prayer, template, banner")

def build(preview=False):
    g = gold(rough=.24); wall = kit.plain("wall", (.30, .20, .52), rough=.7); dome = gold("dome", (1.0, .60, .24), .30); lit = glow("lit", (1.0, .46, .10), 2.4)
    gradient_plane("sky", -16, 16, -3, 13, 16.0, [(-3, (.42, .16, .44)), (.2, (.46, .19, .46)), (1.6, (.20, .085, .36)), (4.2, (.050, .028, .19)), (12, (.008, .008, .070))], 1.0)
    # moon: glowing crescent with faint mottling
    moon = empty((5.0, 13.0, 4.10)); m, N, L = kit._new_mat("moon")
    for n in list(N): N.remove(n)
    o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); L.new(e.outputs[0], o.inputs[0]); tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.3; nz.inputs["Detail"].default_value = 5; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = .32; cr.color_ramp.elements[0].color = (.98, .62, .30, 1); cr.color_ramp.elements[1].position = .68; cr.color_ramp.elements[1].color = (1, .90, .66, 1); L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs[0], e.inputs["Color"]); e.inputs["Strength"].default_value = 1.15; m.cycles.emission_sampling = "NONE"
    cut("moon", [crescent2d(1.60, 1.38, .49, rot=math.radians(28))], .10, m, .05, parent=moon)
    hm, N, L = kit._new_mat("halo")                                                             # soft light around it: a disc whose glow fades to nothing
    for n in list(N): N.remove(n)
    o = N.new("ShaderNodeOutputMaterial"); ad = N.new("ShaderNodeAddShader"); em = N.new("ShaderNodeEmission"); tr = N.new("ShaderNodeBsdfTransparent"); tc = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; L.new(tc.outputs["Object"], gr.inputs[0]); pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.4; L.new(gr.outputs["Fac"], pw.inputs[0]); sc = N.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = .42; L.new(pw.outputs[0], sc.inputs[0]); L.new(sc.outputs[0], em.inputs["Strength"]); em.inputs["Color"].default_value = (.95, .40, .62, 1); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o.inputs[0]); hm.cycles.emission_sampling = "NONE"
    ho = mesh("halo", np.concatenate([[(0, 0, 0)], np.stack([np.cos(q := np.arange(64) / 64 * TAU), q * 0, np.sin(q)], 1)]), [(0, i + 1, (i + 1) % 64 + 1) for i in range(64)], hm, parent=moon); ho.scale = (5.2,) * 3; ho.location = (-.4, .4, -.1); halo_k = sc.inputs[1]
    stars = Stars(330, (-11, 11), (1.6, 10.5), 15.5, (.008, .032), 5, strength=6.0, keep=lambda P: np.hypot(P[:, 0] - 5.9, P[:, 2] - 4.75) > 2.3)
    M = mosque(wall, dome, g, lit); M.location = (.35, 8.6, .15); M.scale = (1.15,) * 3; M.rotation_euler = (0, 0, math.radians(-9))
    # dunes
    def dune(seed, amp, wl):
        r = np.random.default_rng(seed); ks = [(r.uniform(-.35, .35), wl * r.uniform(.8, 1.3), r.uniform(0, TAU), 1.0 / (1 + i * .55)) for i in range(4)]
        def f(x, y):
            h = 0
            for a, w, p, k in ks: q = (x * math.cos(a) + y * math.sin(a) * .9) / w + p + .35 * np.sin(y / w * 1.6 + p); s = (q % TAU) / TAU; h = h + k * np.where(s < .68, .5 - .5 * np.cos(math.pi * s / .68), .5 + .5 * np.cos(math.pi * (s - .68) / .32))
            return amp * h
        return f
    def sand(c, bump):
        s = kit.plain("sand", c, rough=.85); b = kit.add_bump(s, "wrinkles", 2.6, bump, .02, stretch=(1, .55, 1)); return s
    res = 220 if preview else 560; far = dune(3, .55, 1.6); gr = kit.ground_mesh("dune", 16, 160, lambda X, Y: far(X, Y) * np.clip((8 - np.abs(Y)) / 1.4, 0, 1), kit.plain("sandfar", (.22, .10, .34), rough=.9)); gr.location = (0, 13.5, -.55); gr.scale = (1.5, 1, 1)
    near, mid = dune(21, .30, .80), dune(7, .34, 1.35); ss = kit.smoothstep
    def gz(x, y):                                                                       # one unbroken sheet of sand from the lens to behind the mosque
        x, y = np.asarray(x, float), np.asarray(y, float); a = near(x, y) * .8 + .16 * np.exp(-((x - 2.2) / 1.6) ** 2) + .13 * np.exp(-((x + 2.5) / 1.2) ** 2) - .38; b = mid(x, y) - .34
        h = kit.mix(a[..., None], b[..., None], ss(1.8, 5.2, y)[..., None])[..., 0] if a.ndim == 0 else a + (b - a) * ss(1.8, 5.2, y)
        pad = np.exp(-(np.maximum(np.abs(x - .35) - 2.0, 0) / .9) ** 2) * ss(4.8, 7.0, y); return h + (.16 - h) * pad
    fg = kit.ground_mesh("sand", 15, res, lambda X, Y: gz(X * 1.15, Y + 4.1), sand((.30, .125, .28), .3)); fg.location = (0, 4.1, 0); fg.scale = (1.15, 1, 1)
    # lanterns
    F = hide(fanous(g)); FF = hide(fanous(g, foot=True)); hang = []
    for x, y, s, a in ((2.05, .15, .98, .1), (2.78, .60, .74, .5), (1.40, -.35, .52, .3), (-2.55, .10, .66, .2)):
        z = float(gz(np.array([x]), np.array([y]))[0]); o = tree(FF, (x, y, z + .845 * s), (0, 0, a), s); show(o); point((x - .1, y - .42 * s, z + .5 * s), 9 * s, (1, .50, .16), .18); point((x, y, z + .40 * s), 6 * s, (1, .50, .16), .1)
    for x, y, z, s, ph in ((-2.75, .4, 2.62, .92, 0), (-2.05, 1.1, 3.10, .66, 1.8), (-3.45, 1.0, 3.05, .74, 3.3)):
        pv = empty((x, y, 4.6)); o = tree(F, (0, 0, z - 4.6), scale=s, parent=pv); show(o); tube("chain", [[(0, 0, 0), (0, 0, z - 4.6)]], .006, g, parent=pv); point((0, -.3, z - 4.6 - .55 * s), 6 * s, (1, .52, .18), .2, pv); hang.append((pv, ph))
    mote = ball("mote", glow("mote", (1, .55, .20), 4), 1, 1); dust = Drift(mote, 80, (-3.6, -.8, -.2), (3.6, 3.5, 3.6), (.004, .012), 8, +1, 0, .25)
    studio_world((.28, .18, .62), .20, [(-1, (.10, .04, .10)), (-.1, (.10, .05, .16)), (.05, (.50, .26, .40)), (.35, (.85, .62, .70)), (.6, (.20, .14, .36)), (1, (.45, .36, .75))])
    kit.sun(34, 146, 1.5, 3.0, (.82, .70, 1.0)); kit.area("key", (-4.5, -5, 5.5), (0, 2, .6), 4.0, 330, (.74, .62, 1.0)); kit.area("mosque_key", (-3.5, 3.5, 5.0), (1.2, 8.6, 1.2), 2.5, 520, (.95, .66, .90)); kit.area("warm", (3.5, -3.0, 2.0), (2.2, .3, .3), 1.5, 60, (1, .66, .40))
    def update(t, cam):
        for i, (pv, ph) in enumerate(hang): swing(pv, t, 2.2 + .5 * (i % 3), ph)
        stars.pose(t); dust.pose(t); halo_k.default_value = .34 + .05 * math.sin(TAU * t)
    return dict(centre=(0, .6, 1.42), H=3.6, lens=42, fstop=6.3, elev=0.5, fill=1.0, focus=(1.6, .3, .8), exposure=-.05, samples=14, view="Khronos PBR Neutral", update=update)
