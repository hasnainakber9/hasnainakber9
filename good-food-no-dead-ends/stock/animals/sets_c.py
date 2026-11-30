"""Shared helpers for the flamingo, monarch and jellyfish species: splines, lagoon water, garden bokeh, deep ocean."""
import math
import numpy as np
import bpy
import kit

def spline(pts, n):
    """Centripetal-ish Catmull-Rom through pts (k, d), sampled at n points (ends included)."""
    P = np.asarray(pts, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []; segs = len(P) - 3
    for t in np.linspace(0, segs, n):
        i = min(int(t), segs - 1); u = t - i; p0, p1, p2, p3 = P[i:i + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)

def lagoon(level=0.05, size=400.0, mud_depth=0.0):
    """Shallow water: a mud bed (z ~ 0 under the bird, dropping away) and a glossy refracting water surface at z = level."""
    m, N, L = kit._new_mat("mud"); b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.06, 0.05, 0.035, 1); cr.color_ramp.elements[1].color = (0.20, 0.16, 0.10, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.01; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    def h(x, y):
        r = np.hypot(x, y); return -0.01 - 0.25 * np.clip((r - 1.5) / 20, 0, 1) + 0.01 * np.sin(x * 3.1) * np.cos(y * 2.3)
    kit.ground_mesh("mud", 60, 120, h, m)
    w, N, L = kit._new_mat("water"); b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.92, 0.9, 1); b.inputs["Roughness"].default_value = 0.015
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.333
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 3.0, 1.0); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.55
    L.new(mp.outputs[0], nz.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.12; wv.inputs["Distortion"].default_value = 8.0; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(wv.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.01
    L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, level)); o = bpy.context.object; o.name = "water"; o.data.materials.append(w)
    return o

def sky(elev, az, strength=0.3, dust=0.5, air=1.0, ozone=1.0):
    """Physical sky (Blender Sky texture) with less haze than env.sky_world, for clearer blue and warmer low sun."""
    w, N, L = kit.world("sky_c"); sk = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try: sk.sky_type = t; break
        except TypeError: continue
    for k, v in (("sun_disc", False), ("sun_elevation", elev), ("sun_rotation", az + math.pi), ("altitude", 50.0),
                 ("air_density", air), ("dust_density", dust), ("ozone_density", ozone)):
        try: setattr(sk, k, v)
        except (AttributeError, TypeError): pass
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(sk.outputs["Color"], bg.inputs["Color"])
    return w
