"""Natural settings for the bird species (fork B): Antarctic snow field, grassy sea-cliff top, mossy branch over a river.
All procedural (numpy + Cycles nodes); sizes in metres."""
import math
import numpy as np
import bpy, bmesh
import kit

def _nodes(m):
    return m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

# ---------------------------------------------------------------- snow
def snow_material(name="snow"):
    m = kit.plain(name, (0.86, 0.89, 0.94), rough=0.55, sss=0.0)   # SSS on the whole field cost ~3x render time for little gain
    N, L, b = _nodes(m)
    b.inputs["Subsurface Radius"].default_value = (0.35, 0.6, 1.0); b.inputs["Subsurface Scale"].default_value = 0.03
    tc = N.new("ShaderNodeTexCoord")
    # fine crystalline grain: tiny voronoi facets catch the low sun as glints
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 900.0; vo.inputs["Randomness"].default_value = 1.0
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 60.0; nz2.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.15
    L.new(vo.outputs["Distance"], ad.inputs[0]); L.new(nz2.outputs["Fac"], ad.inputs[2])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45; bp.inputs["Distance"].default_value = 0.002
    L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    # slight blue in the hollows, faint dirt variation
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.74, 0.80, 0.90, 1); cr.color_ramp.elements[1].color = (0.92, 0.94, 0.97, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Specular IOR Level"].default_value = 0.65
    return m

def snow_field(size=160.0, res=420, flat_r=0.6, scale=1.0):
    """Wind-packed snow with sastrugi: elongated ridges aligned with the wind (x), soft dunes, flattened under the bird."""
    def h(x, y):
        P = np.stack([x * 0.35, y * 2.2, np.zeros_like(x)], 1) / scale
        rid = kit.vnoise(P, 1.0, 11, 4)
        dune = kit.vnoise(np.stack([x, y, np.zeros_like(x)], 1) / scale, 0.08, 12, 3)
        z = (rid - 0.5) * 0.12 * scale + (dune - 0.5) * 0.9 * scale
        r = np.hypot(x, y); f = kit.smoothstep(flat_r, flat_r * 4, r)
        z0 = (dune.mean() - 0.5) * 0  # ground stays at 0 near the bird
        return z * f
    m = snow_material()
    g = kit.ground_mesh("snow", size, res, h, m)
    # a finer inner patch so the relief near the bird is detailed
    def h2(x, y): return h(x, y) - 0.002
    g2 = kit.ground_mesh("snow_near", 36.0 * scale, 420, h2, m)
    return g, g2

def sky(sun_elev, sun_az, strength=0.3):
    """Physical sky (Nishita-family) for the sun's position."""
    w, N, L = kit.world("sky")
    sk = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try: sk.sky_type = t; break
        except TypeError: continue
    for k, v in (("sun_disc", False), ("sun_elevation", math.radians(sun_elev)), ("sun_rotation", math.radians(sun_az) + math.pi),
                 ("altitude", 100.0), ("air_density", 1.0), ("dust_density", 0.6)):
        try: setattr(sk, k, v)
        except (AttributeError, TypeError): pass
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(sk.outputs["Color"], bg.inputs["Color"])
    return w

# ---------------------------------------------------------------- grass, rock, sea (puffin cliff top)
def tufts(H, n_tufts, inner, outer, blade_len, colours, seed=3, per=22, exclude=None, radius=None, zfn=None, name="grass"):
    """Grass tufts as curves; colours: list of rgb picked per blade with variation. exclude(x, y) -> True to skip."""
    rng = np.random.default_rng(seed); roots = []; dirs = []; lens = []; cols = []
    pal = np.asarray(colours, float)
    t = 0
    while t < n_tufts:
        r = inner + (outer - inner) * rng.random() ** 1.5; a = rng.random() * 2 * math.pi; cx, cy = r * math.cos(a), r * math.sin(a)
        if exclude and exclude(cx, cy): continue
        t += 1
        k = per + int(rng.integers(-per // 2, per // 2))
        bx = cx + rng.normal(size=k) * blade_len * 0.18; by = cy + rng.normal(size=k) * blade_len * 0.18
        bz = zfn(bx, by) if zfn else np.zeros(k)
        d = np.stack([rng.normal(size=k) * 0.35, rng.normal(size=k) * 0.35, np.ones(k)], 1); d /= np.linalg.norm(d, axis=1)[:, None]
        roots.append(np.stack([bx, by, bz], 1)); dirs.append(d); lens.append(blade_len * (0.4 + 0.9 * rng.random(k)))
        c = pal[rng.integers(0, len(pal), k)] * (0.75 + 0.5 * rng.random((k, 1))); cols.append(c)
    roots = np.concatenate(roots); dirs = np.concatenate(dirs); lens = np.concatenate(lens); cols = np.concatenate(cols)
    n = len(roots); lean = np.random.default_rng(seed + 1).normal(size=(n, 3)) * 0.5; lean[:, 2] = 0
    mat = kit.strand_mat(name + "_mat", rough=0.5, sss=0.15)
    return kit.strands(name, roots, dirs, lens, radius or blade_len * 0.025, mat, cols, segs=5, curl=lambda u: lean, droop=0.25, tip=0.1)

def rock_material(name="rock", base=(0.20, 0.19, 0.17), lichen=True):
    m = kit.plain(name, base, rough=0.85)
    N, L, b = _nodes(m); tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8.0; nz.inputs["Detail"].default_value = 10; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (base[0] * 0.5, base[1] * 0.5, base[2] * 0.5, 1); e[1].color = (base[0] * 1.6, base[1] * 1.6, base[2] * 1.5, 1)
    if lichen:
        e2 = e.new(0.72); e2.color = (base[0] * 1.3, base[1] * 1.3, base[2] * 1.2, 1); e3 = e.new(0.78); e3.color = (0.55, 0.52, 0.30, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 25.0; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(vo.outputs["Distance"], ad.inputs[0]); L.new(nz.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.01
    L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def sea_plane(z, size=4000.0):
    m = kit.plain("sea", (0.02, 0.06, 0.09), rough=0.08, ior=1.33)
    N, L, b = _nodes(m); tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.06; wv.inputs["Distortion"].default_value = 8; wv.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; nz.inputs["Detail"].default_value = 8; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(wv.outputs["Fac"], ad.inputs[0]); L.new(nz.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.4
    L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = "sea"; o.data.materials.append(m)
    return o

# ---------------------------------------------------------------- branch, moss, river bokeh (kingfisher)
def bark_material(name="bark"):
    m = kit.plain(name, (0.12, 0.09, 0.06), rough=0.85)
    N, L, b = _nodes(m); tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 6.0, 6.0); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0; nz.inputs["Detail"].default_value = 10; nz.inputs["Distortion"].default_value = 0.6
    L.new(mp.outputs[0], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].color = (0.035, 0.028, 0.02, 1); e[1].color = (0.30, 0.25, 0.19, 1)
    e2 = e.new(0.6); e2.color = (0.16, 0.13, 0.09, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.0015
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def branch(pts, radii, voxel=0.0006, name="branch"):
    """A gently kinked branch (SDF tube) with bark; returns the object and the surface samples for moss."""
    B = kit.Body(); B.tube(pts, radii, "bark", 0.0, 0.004)
    ob, V, Nn = kit.mesh(name, B, voxel=voxel, smooth=4)
    ob.data.materials.append(bark_material()); return ob

def moss(ob, n, blade, seed=5, up_bias=0.4, exclude=None):
    """Short dense moss strands on the upper side of a branch."""
    P, Nn, _ = kit.surface_samples(ob, n, seed, mask=lambda P, N: kit.smoothstep(-0.1, 0.6, N[:, 2]) * (1.0 if exclude is None else exclude(P)))
    rng = np.random.default_rng(seed)
    d = Nn + rng.normal(size=Nn.shape) * 0.45; d[:, 2] += up_bias; d /= np.linalg.norm(d, axis=1)[:, None]
    pal = np.array([[0.10, 0.20, 0.03], [0.18, 0.28, 0.05], [0.25, 0.30, 0.08], [0.08, 0.14, 0.03]])
    cols = pal[rng.integers(0, 4, len(P))] * (0.7 + 0.6 * rng.random((len(P), 1)))
    lens = blade * (0.4 + rng.random(len(P)))
    mat = kit.strand_mat("moss_mat", rough=0.6, sss=0.2)
    return kit.strands("moss", P, d, lens, blade * 0.06, mat, cols, segs=3, droop=0.1, tip=0.3)

def river_world(strength=1.0):
    """Out-of-focus riverbank: dark greens above, blue-grey water with bright sparkles below the horizon."""
    w, N, L = kit.world("river"); tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 5; nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    fol = N.new("ShaderNodeValToRGB"); e = fol.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.006, 0.02, 0.006, 1); e[1].position = 0.75; e[1].color = (0.22, 0.32, 0.08, 1)
    e2 = e.new(0.55); e2.color = (0.04, 0.10, 0.03, 1); e3 = e.new(0.85); e3.color = (0.7, 0.75, 0.4, 1)
    L.new(nz.outputs["Fac"], fol.inputs["Fac"])
    # water: blue-grey band with sparkle glints (voronoi spots, very bright)
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 60.0; L.new(tc.outputs["Generated"], vo.inputs["Vector"])
    sp = N.new("ShaderNodeMapRange"); sp.inputs["From Min"].default_value = 0.06; sp.inputs["From Max"].default_value = 0.0
    sp.inputs["To Min"].default_value = 0.0; sp.inputs["To Max"].default_value = 6.0; L.new(vo.outputs["Distance"], sp.inputs["Value"])
    wcol = N.new("ShaderNodeMix"); wcol.data_type = "RGBA"; wcol.blend_type = "ADD"
    wcol.inputs["A"].default_value = (0.09, 0.16, 0.17, 1); wcol.inputs["B"].default_value = (1.0, 0.95, 0.8, 1)
    L.new(sp.outputs["Result"], wcol.inputs["Factor"])
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = -0.16; hz.inputs["From Max"].default_value = -0.06
    L.new(sep.outputs["Z"], hz.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(hz.outputs["Result"], mx.inputs["Factor"])
    L.new(wcol.outputs[2], mx.inputs["A"]); L.new(fol.outputs["Color"], mx.inputs["B"])
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(mx.outputs[2], bg.inputs["Color"])
    return w

def plumage_fuzz(ob, col, n, length, radius, flow=(0, 1, -0.6), lift=0.18, seed=7, mask=None, name="fuzz"):
    """Short contour-feather tips over a plumage mesh: strands lying back along the body, coloured from the mesh's
    per-vertex colour, so silhouettes and surfaces read as feathered instead of smooth plastic."""
    P, Nn, t = kit.surface_samples(ob, n, seed, mask=mask)
    me = ob.data; me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    c = np.asarray(col)[tri[t, 0]]
    f = np.tile(np.asarray(flow, float), (len(P), 1)); f /= np.linalg.norm(f[0])
    d = kit.comb(P, Nn, f, lift=lift, jitter=0.15, seed=seed)
    rng = np.random.default_rng(seed); L = length * (0.6 + 0.8 * rng.random(len(P)))
    m = kit.hair_mat(name + "_mat", rough=0.35, radial=0.4)
    return kit.strands(name, P - Nn * radius, d, L, radius, m, c * 0.9, segs=3, droop=0.05, tip=0.2)

def ice_ridges(seed=3, n=7, near=70.0, far=260.0, cliff=900.0):
    """Distant pressure ridges (jumbled tilted ice blocks under snow) and a faint far ice-shelf cliff."""
    rng = np.random.default_rng(seed)
    ice = kit.plain("ice", (0.55, 0.72, 0.85), rough=0.25, sss=0.0)
    snow = bpy.data.materials.get("snow") or snow_material()
    for i in range(n):
        r = near + (far - near) * rng.random(); a = (i + rng.random() * 0.6) / n * 2 * math.pi
        cx, cy = r * math.cos(a), r * math.sin(a); L = 15 + 30 * rng.random(); ang = a + math.pi / 2 + rng.normal() * 0.4
        B = kit.Body()
        for k in range(int(L / 2.5)):
            u = (k / max(1, int(L / 2.5) - 1) - 0.5) * L
            c = (cx + u * math.cos(ang) + rng.normal() * 1.2, cy + u * math.sin(ang) + rng.normal() * 1.2, 0.0)
            h = (1.0 + 2.5 * rng.random()) * (1 - abs(u) / L * 1.2)
            B.add(kit.box(c, (1.0 + rng.random(), 0.5 + rng.random(), max(0.4, h)), rot=(rng.normal() * 25, rng.normal() * 25, rng.random() * 180), round_=0.15), "ice", 0.4)
        ob, V, Nn = kit.mesh(f"ridge{i}", B, voxel=0.25, smooth=2)
        ob.data.materials.append(snow); ob.data.materials.append(ice)
        # bare blue ice on steep faces, snow on top
        for poly in ob.data.polygons:
            poly.material_index = 1 if poly.normal.z < 0.35 else 0
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cliff * 0.6, cliff * 0.8, 12)); c = bpy.context.object; c.name = "ice_shelf"
    c.scale = (2600, 60, 30); c.rotation_euler = (0, 0, math.atan2(0.8, 0.6) + math.pi / 2)
    c.data.materials.append(snow)
