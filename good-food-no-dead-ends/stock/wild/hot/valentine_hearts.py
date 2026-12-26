"""Valentine: plump glossy hearts in red, pink, pearl and gold float up past the lens through soft pink light. The middle stays open."""
import math
import numpy as np
import kit
from hot.common import *
META = dict(category=8, title="Glossy red, pink and gold hearts floating up on a soft pink background, Valentine's Day, copy space, seamless loop, 3D render",
    keywords="valentine's day, valentine, hearts, love, pink, red, background, floating, romance, romantic, seamless loop, copy space, 3d render, animation, glossy, gold, balloons, "
             "mother's day, wedding, anniversary, celebration, holiday, february, heart shape, cute, pastel, greeting, card, motion background, looping, flying, soft, bokeh, "
             "engagement, women's day, decoration, sweet, passion, affection, valentines, dating, party, banner, template")

def build(preview=False):
    mats = [kit.plain("red", (.62, .006, .020), rough=.10, coat=1), kit.plain("pink", (.95, .20, .30), rough=.12, coat=1), kit.plain("blush", (1.0, .52, .56), rough=.14, coat=1), kit.plain("pearl", (.95, .82, .80), rough=.18, coat=1), gold("gold", (1.0, .60, .36), .16)]
    H = [hide(heart_mesh("heart" + str(i), m, 40 if preview else 60)) for i, m in enumerate(mats)]
    gradient_plane("back", -14, 14, -9, 9, 9.0, [(-9, (.90, .20, .30)), (-3, (.98, .36, .44)), (.5, (1.0, .66, .68)), (4, (1.0, .46, .53)), (9, (.92, .24, .36))], .98)
    clear = lambda W: (np.abs(W[:, 0]) > 1.55 + .10 * np.maximum(W[:, 1], 0)) | (W[:, 1] > 5.0); D = []
    for i, (n, sz, lo, hi) in enumerate(((34, (.34, .95), (-4.4, -2.6, -3.2), (4.4, 5.0, 3.2)), (28, (.32, .85), (-4.4, -2.6, -3.2), (4.4, 5.0, 3.2)), (24, (.28, .75), (-5.2, 0, -3.8), (5.2, 6.5, 3.8)), (18, (.24, .62), (-4.8, -.6, -3.4), (4.8, 5.5, 3.4)), (15, (.20, .52), (-4.4, -.8, -3.2), (4.4, 4.0, 3.2)))):
        D.append(Drift(H[i], n, lo, hi, sz, 31 + i, +1, 0, .16, keep=clear, upright=.30))
    far = Drift(H[2], 34, (-8, 6.0, -5), (8, 8.4, 5), (.35, .75), 77, +1, 0, .16, upright=.30); D.append(far)
    dot = ball("dot", gold("dotg", (1.0, .62, .40), .2), 1, 2); D.append(Drift(dot, 60, (-4, -1, -3), (4, 4, 3), (.010, .032), 5, +1, 0, .2))
    studio_world((1.0, .60, .62), .85, [(-1, (.75, .22, .28)), (-.2, (.85, .38, .42)), (.05, (1.0, .66, .66)), (.30, (1.6, 1.4, 1.35)), (.42, (.9, .55, .56)), (.75, (1.0, .7, .7)), (.86, (2.4, 2.2, 2.1)), (1, (2.4, 2.2, 2.1))])
    kit.area("key", (-4.5, -6, 6), (0, 2, 0), 2.6, 620, (1, .95, .92)); kit.area("fill", (5, -5, -1), (0, 2, 0), 3.5, 200, (1, .74, .76)); kit.area("rim", (3, 7.5, 5), (0, 1.5, 0), 2.5, 260, (1, .86, .84))
    def update(t, cam):
        for d in D: d.pose(t)
    return dict(centre=(0, 0, 0), H=4.1, lens=38, fstop=.22, elev=0, fill=1.0, focus=(0, .6, 0), exposure=-.10, samples=28, view="Khronos PBR Neutral", cycles=dict(denoising_prefilter="ACCURATE"), update=update)   # the fast prefilter leaves speckle on the blurred rims
