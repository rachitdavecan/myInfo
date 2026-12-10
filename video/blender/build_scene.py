"""Build the 3D "Om Namah Shivaya" scene in Blender, keyed to take 3's beats and sections.

run: blender -b -P build_scene.py -- take3_timing.json out.blend [--res 1920x1080] [--samples 32]
Everything is procedural: Kailash terrain, stylised Mahadev, trishul + damru, Ganga stream,
rotating mandala halo, snow, section-coloured rim lights, beat pulses and a camera path per section.
"""
import json
import math
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index("--") + 1:]
TIMING, OUT = argv[0], argv[1]
RES = "1920x1080"
SAMPLES = 32
for i, a in enumerate(argv):
    if a == "--res":
        RES = argv[i + 1]
    if a == "--samples":
        SAMPLES = int(argv[i + 1])

T = json.load(open(TIMING, encoding="utf-8"))
FPS = T["fps"]
NF = T["frames"]
SECT = T["sections"]
BEATS = T["beats"]


def fr(t):
    return int(round(t * FPS)) + 1


SEC = {s["name"]: s for s in SECT}
DROP = SEC["drop"]["start"]
RAPS = [s["start"] for s in SECT if s["pal"] == "rap"]

# section palettes: rim light colour, world horizon, world zenith, glow (mandala / third eye)
PAL = {
    "intro":  ((0.45, 0.65, 1.0), (0.020, 0.030, 0.080), (0.002, 0.003, 0.012), (0.6, 0.75, 1.0)),
    "verse":  ((0.40, 0.70, 1.0), (0.030, 0.050, 0.140), (0.003, 0.005, 0.020), (0.6, 0.8, 1.0)),
    "rap":    ((1.00, 0.45, 0.12), (0.160, 0.040, 0.010), (0.015, 0.003, 0.002), (1.0, 0.55, 0.2)),
    "bridge": ((0.55, 0.45, 1.00), (0.010, 0.012, 0.040), (0.001, 0.001, 0.005), (0.7, 0.6, 1.0)),
    "drop":   ((1.00, 0.75, 0.30), (0.120, 0.040, 0.180), (0.010, 0.004, 0.030), (1.0, 0.8, 0.35)),
    "outro":  ((0.50, 0.65, 0.95), (0.025, 0.040, 0.090), (0.002, 0.004, 0.012), (0.65, 0.75, 1.0)),
}

random.seed(108)

# ----------------------------------------------------------------------------- scene setup
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS
scn.frame_start, scn.frame_end = 1, NF
w, h = (int(x) for x in RES.split("x"))
scn.render.resolution_x, scn.render.resolution_y = w, h
scn.render.resolution_percentage = 100
scn.render.engine = "CYCLES"
cy = scn.cycles
cy.device = "CPU"
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.05
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 4
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.transmission_bounces = 2
cy.volume_bounces = 0
cy.transparent_max_bounces = 6
cy.caustics_reflective = cy.caustics_refractive = False
cy.use_light_tree = True
scn.render.use_persistent_data = True
scn.view_settings.view_transform = "AgX"
try:
    scn.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGB"


# ----------------------------------------------------------------------------- helpers
def mat(name, color=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


def set_interp(idblock, kind="LINEAR"):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = kind


def link(obj, coll=None):
    (coll or scn.collection).objects.link(obj)
    return obj


def add_sphere(name, loc, scale, seg=48, ring=24):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.location, ob.scale = loc, scale
    return ob


def add_capsule(name, a, b, r):
    a, b = Vector(a), Vector(b)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=(b - a).length)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    return ob


def curve_obj(name, pts, bevel, mat_, closed=False, taper_end=False, res=24):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = bevel
    cu.bevel_resolution = 6
    cu.resolution_u = res
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_endpoint_u = True
    sp.order_u = 4 if len(pts) >= 4 else len(pts)
    sp.use_cyclic_u = closed
    ob = link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(mat_)
    return ob


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


# ----------------------------------------------------------------------------- world: gradient sky + stars
world = bpy.data.worlds.new("Sky")
scn.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
n_out = nt.nodes.new("ShaderNodeOutputWorld")
n_bg = nt.nodes.new("ShaderNodeBackground")
n_tc = nt.nodes.new("ShaderNodeTexCoord")
n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
n_map = nt.nodes.new("ShaderNodeMapRange")
n_mix = nt.nodes.new("ShaderNodeMix")
n_mix.data_type = "RGBA"
n_hor = nt.nodes.new("ShaderNodeRGB")
n_zen = nt.nodes.new("ShaderNodeRGB")
n_vor = nt.nodes.new("ShaderNodeTexVoronoi")
n_vor.feature = "F1"
n_vor.inputs["Scale"].default_value = 260
n_ramp = nt.nodes.new("ShaderNodeValToRGB")
n_ramp.color_ramp.elements[0].position = 0.0
n_ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
n_ramp.color_ramp.elements[1].position = 0.035
n_ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
n_add = nt.nodes.new("ShaderNodeMix")
n_add.data_type = "RGBA"
n_add.blend_type = "ADD"
n_add.inputs["Factor"].default_value = 1.0
n_starmul = nt.nodes.new("ShaderNodeMath")
n_starmul.operation = "MULTIPLY"
n_starmul.inputs[1].default_value = 0.6
n_map.inputs["From Min"].default_value = -0.05
n_map.inputs["From Max"].default_value = 0.6
L = nt.links
L.new(n_tc.outputs["Generated"], n_sep.inputs[0])
L.new(n_sep.outputs["Z"], n_map.inputs["Value"])
L.new(n_map.outputs["Result"], n_mix.inputs["Factor"])
L.new(n_hor.outputs[0], n_mix.inputs["A"])
L.new(n_zen.outputs[0], n_mix.inputs["B"])
L.new(n_tc.outputs["Generated"], n_vor.inputs["Vector"])
L.new(n_vor.outputs["Distance"], n_ramp.inputs["Fac"])
L.new(n_ramp.outputs["Color"], n_starmul.inputs[0])
L.new(n_mix.outputs["Result"], n_add.inputs["A"])
L.new(n_starmul.outputs[0], n_add.inputs["B"])
L.new(n_add.outputs["Result"], n_bg.inputs["Color"])
L.new(n_bg.outputs[0], n_out.inputs[0])
n_bg.inputs["Strength"].default_value = 1.0

# ----------------------------------------------------------------------------- terrain (Kailash range)
def terrain():
    size, n = 260.0, 220
    me = bpy.data.meshes.new("Terrain")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    peaks = [((0, 70), 34, 22), ((-55, 85), 22, 20), ((60, 90), 26, 22), ((-95, 40), 14, 25),
             ((100, 45), 16, 25), ((-30, 130), 18, 30), ((35, 140), 20, 30)]
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        z = 0.0
        for (px, py), hgt, rad in peaks:
            d = math.hypot(x - px, y - py)
            z = max(z, hgt * max(0.0, 1 - d / rad) ** 1.6)
        rough = noise.fractal(Vector((x * 0.05, y * 0.05, 0)), 1.0, 2.0, 5)
        z += (2.5 + z * 0.12) * rough
        # keep a flat snowy plateau around Shiva
        dc = math.hypot(x, y)
        z = z * min(1.0, max(0.0, (dc - 6) / 18)) - 0.15 + 0.15 * noise.noise(Vector((x * 0.3, y * 0.3, 1)))
        v.co.z = z
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new("Terrain", me))
    for p in me.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("SnowRock")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.55
    mr.inputs["From Max"].default_value = 0.8
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.035, 0.035, 0.045, 1)
    mix.inputs["B"].default_value = (0.42, 0.46, 0.56, 1)
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    me.materials.append(m)
    return ob


terrain()

# moon
moon = add_sphere("Moon", (0, 150, 46), (11, 11, 11), 32, 16)
moon.data.materials.append(mat("MoonMat", (1, 1, 1), emit=(1.0, 0.97, 0.9), emit_str=6.0))
moon.visible_shadow = False

# rock seat
rock = add_sphere("Rock", (0, 0.2, -0.45), (1.9, 1.5, 0.62), 40, 20)
dm = rock.modifiers.new("disp", "DISPLACE")
tex = bpy.data.textures.new("rocktex", "CLOUDS")
tex.noise_scale = 0.4
dm.texture = tex
dm.strength = 0.25
rock.data.materials.append(mat("RockMat", (0.05, 0.05, 0.06), rough=0.9))

# ----------------------------------------------------------------------------- Mahadev (stylised)
skin = mat("Skin", (0.025, 0.07, 0.26), rough=0.4)
skin.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.15
parts = [
    add_sphere("lap", (0, -0.02, 0.28), (1.05, 0.62, 0.30)),
    add_sphere("torso", (0, 0.02, 0.92), (0.46, 0.31, 0.60)),
    add_sphere("chest", (0, 0.02, 1.28), (0.50, 0.30, 0.23)),
    add_capsule("neck", (0, 0.0, 1.38), (0, 0.0, 1.62), 0.11),
    add_sphere("head", (0, 0.0, 1.76), (0.225, 0.25, 0.29)),
    add_sphere("bun1", (0, 0.06, 2.04), (0.20, 0.19, 0.17)),
    add_sphere("bun2", (0, 0.06, 2.22), (0.15, 0.14, 0.13)),
    add_sphere("bun3", (0, 0.06, 2.36), (0.095, 0.09, 0.09)),
    add_sphere("hairback", (0, 0.16, 1.55), (0.30, 0.16, 0.42)),
]
for s in (-1, 1):
    sh, el, hd = (s * 0.47, 0.03, 1.27), (s * 0.60, -0.02, 0.82), (s * 0.74, -0.42, 0.40)
    parts += [add_capsule(f"uarm{s}", sh, el, 0.12), add_capsule(f"farm{s}", el, hd, 0.10),
              add_sphere(f"sho{s}", sh, (0.15, 0.15, 0.15)), add_sphere(f"elb{s}", el, (0.12, 0.12, 0.12)),
              add_sphere(f"hand{s}", hd, (0.11, 0.09, 0.1)), add_sphere(f"knee{s}", (s * 0.78, -0.25, 0.30), (0.3, 0.3, 0.2)),
              add_capsule(f"hair{s}", (s * 0.17, 0.05, 1.8), (s * 0.42, 0.05, 1.32), 0.06)]
body = join(parts, "Mahadev")
rm = body.modifiers.new("remesh", "REMESH")
rm.mode = "VOXEL"
rm.voxel_size = 0.022
sm = body.modifiers.new("smooth", "SMOOTH")
sm.factor, sm.iterations = 0.6, 12
body.data.materials.append(skin)
for p in body.data.polygons:
    p.use_smooth = True

white = mat("Ash", (0.92, 0.92, 0.95), rough=0.8)
dark = mat("Lid", (0.01, 0.02, 0.05), rough=0.6)
gold = mat("Gold", (1.0, 0.7, 0.25), rough=0.25, metal=1.0, emit=(1.0, 0.65, 0.2), emit_str=0.6)
eye3 = mat("ThirdEye", (1, 0.4, 0.1), emit=(1.0, 0.45, 0.12), emit_str=4.0)
crescent_m = mat("Crescent", (1, 1, 0.95), emit=(1.0, 0.98, 0.88), emit_str=8.0)
snake_m = mat("Snake", (0.04, 0.32, 0.18), rough=0.35)
bead_m = mat("Rudraksha", (0.18, 0.07, 0.03), rough=0.7)
ganga_m = None

# face details (front faces -Y)
for s in (-1, 1):
    e = add_sphere(f"lid{s}", (s * 0.075, -0.222, 1.77), (0.045, 0.012, 0.010), 16, 8)
    e.data.materials.append(dark)
    er = add_sphere(f"earring{s}", (s * 0.215, -0.02, 1.66), (0.035, 0.035, 0.035), 16, 8)
    er.data.materials.append(gold)
for z in (1.865, 1.895, 1.925):
    tl = add_sphere(f"tilak{z}", (0, -0.205, z), (0.12, 0.03, 0.007), 24, 8)
    tl.data.materials.append(white)
third = add_sphere("ThirdEyeObj", (0, -0.232, 1.84), (0.017, 0.012, 0.034), 16, 8)
third.data.materials.append(eye3)
cres = curve_obj("Crescent", [(0.10 + 0.11 * math.cos(a), -0.02, 2.14 + 0.11 * math.sin(a))
                              for a in [math.radians(d) for d in range(-70, 200, 15)]], 0.022, crescent_m)
cres.data.taper_object = None
snake_pts = [(0.17 * math.cos(a), -0.17 * math.sin(a) * 0.9 + 0.0, 1.47 + 0.02 * math.sin(a * 2))
             for a in [math.radians(d) for d in range(200, 470, 20)]]
snake_pts += [(0.24, -0.10, 1.62), (0.25, -0.12, 1.78), (0.23, -0.16, 1.90)]
curve_obj("Snake", snake_pts, 0.032, snake_m)
hood = add_sphere("Hood", (0.23, -0.17, 1.95), (0.07, 0.03, 0.08), 24, 12)
hood.data.materials.append(snake_m)
for i in range(21):
    a = math.radians(200 + 140 * i / 20)
    b_ = add_sphere(f"bead{i}", (0.33 * math.cos(a), -0.30 - 0.02 * math.sin(a), 1.42 + 0.36 * math.sin(a)),
                    (0.028, 0.028, 0.028), 12, 6)
    b_.data.materials.append(bead_m)

# trishul + damru
TX = 1.55
curve_obj("Shaft", [(TX, 0.1, -0.2), (TX, 0.1, 1.5), (TX, 0.1, 3.0)], 0.03, gold)
curve_obj("Spear", [(TX, 0.1, 3.0), (TX, 0.1, 3.35), (TX, 0.1, 3.6)], 0.035, gold)
for s in (-1, 1):
    curve_obj(f"Prong{s}", [(TX, 0.1, 3.02), (TX + s * 0.28, 0.1, 3.05), (TX + s * 0.30, 0.1, 3.3),
                            (TX + s * 0.22, 0.1, 3.5)], 0.03, gold)
damru = bpy.data.objects.new("DamruPivot", None)
link(damru)
damru.location = (TX, 0.1, 2.55)
for s in (-1, 1):
    me = bpy.data.meshes.new(f"drum{s}")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.12, radius2=0.025, depth=0.17)
    bm.to_mesh(me)
    bm.free()
    d = link(bpy.data.objects.new(f"drum{s}", me))
    d.parent = damru
    d.location = (0, 0, s * 0.085)
    d.rotation_euler = (0 if s < 0 else math.pi, 0, 0)
    d.data.materials.append(mat(f"DrumMat{s}", (0.45, 0.16, 0.06), rough=0.5))

# Ganga stream from the bun, glowing and flowing
gm = bpy.data.materials.new("Ganga")
gm.use_nodes = True
gnt = gm.node_tree
gnt.nodes.clear()
g_out = gnt.nodes.new("ShaderNodeOutputMaterial")
g_mixs = gnt.nodes.new("ShaderNodeMixShader")
g_tr = gnt.nodes.new("ShaderNodeBsdfTransparent")
g_em = gnt.nodes.new("ShaderNodeEmission")
g_em.inputs["Color"].default_value = (0.55, 0.85, 1.0, 1)
g_em.inputs["Strength"].default_value = 5.0
g_wave = gnt.nodes.new("ShaderNodeTexWave")
g_wave.inputs["Scale"].default_value = 3.0
g_wave.inputs["Distortion"].default_value = 4.0
g_tc = gnt.nodes.new("ShaderNodeTexCoord")
g_ramp = gnt.nodes.new("ShaderNodeValToRGB")
g_ramp.color_ramp.elements[0].position = 0.2
g_ramp.color_ramp.elements[1].position = 0.9
gnt.links.new(g_tc.outputs["Generated"], g_wave.inputs["Vector"])
gnt.links.new(g_wave.outputs["Fac"], g_ramp.inputs["Fac"])
g_mixs.inputs["Fac"].default_value = 0.85
g_strm = gnt.nodes.new("ShaderNodeMath")
g_strm.operation = "MULTIPLY_ADD"
g_strm.inputs[1].default_value = 6.0
g_strm.inputs[2].default_value = 2.0
gnt.links.new(g_ramp.outputs["Color"], g_strm.inputs[0])
gnt.links.new(g_strm.outputs[0], g_em.inputs["Strength"])
gnt.links.new(g_tr.outputs[0], g_mixs.inputs[1])
gnt.links.new(g_em.outputs[0], g_mixs.inputs[2])
gnt.links.new(g_mixs.outputs[0], g_out.inputs["Surface"])
g_wave.inputs["Phase Offset"].default_value = 0.0
g_wave.inputs["Phase Offset"].keyframe_insert("default_value", frame=1)
g_wave.inputs["Phase Offset"].default_value = -NF / FPS * 6.0
g_wave.inputs["Phase Offset"].keyframe_insert("default_value", frame=NF)
set_interp(gm.node_tree)
gpts = [(0, 0.06, 2.42), (-0.3, 0.2, 2.9), (-1.2, 0.5, 3.2), (-2.2, 0.8, 2.6), (-2.8, 1.0, 1.4), (-3.1, 1.3, -0.3)]
for k in range(3):
    off = (k - 1) * 0.06
    gob = curve_obj(f"Ganga{k}", [(x + off, y + off, z) for x, y, z in gpts], 0.045 - k * 0.012, gm, res=48)
    gob.visible_shadow = False

# ----------------------------------------------------------------------------- mandala halo (rotating)
halo_m = mat("Halo", (1, 0.8, 0.4), emit=(1.0, 0.8, 0.4), emit_str=3.0)
halo = bpy.data.objects.new("HaloPivot", None)
link(halo)
halo.location = (0, 0.9, 1.8)
halo.rotation_euler = (math.radians(90), 0, 0)
ring_cu = bpy.data.curves.new("ring", "CURVE")
ring_cu.dimensions = "3D"
ring_cu.bevel_depth = 0.012
sp = ring_cu.splines.new("NURBS")
sp.points.add(63)
for i, p in enumerate(sp.points):
    a = 2 * math.pi * i / 64
    p.co = (1.15 * math.cos(a), 1.15 * math.sin(a), 0, 1)
sp.use_cyclic_u = True
ring = link(bpy.data.objects.new("Ring", ring_cu))
ring.data.materials.append(halo_m)
ring.parent = halo
for i in range(24):
    a = 2 * math.pi * i / 24
    pt = add_sphere(f"petal{i}", (1.32 * math.cos(a), 1.32 * math.sin(a), 0), (0.035, 0.13, 0.01), 16, 8)
    pt.rotation_euler = (0, 0, a - math.pi / 2)
    pt.parent = halo
    pt.data.materials.append(halo_m)
for i in range(12):
    a = 2 * math.pi * i / 12
    sp_ = add_sphere(f"spike{i}", (1.62 * math.cos(a), 1.62 * math.sin(a), 0), (0.018, 0.09, 0.01), 12, 6)
    sp_.rotation_euler = (0, 0, a - math.pi / 2)
    sp_.parent = halo
    sp_.data.materials.append(halo_m)
for o in [ring] + [c for c in halo.children]:
    o.visible_shadow = False
halo.rotation_mode = "XYZ"
halo.keyframe_insert("rotation_euler", frame=1)
halo.rotation_euler[2] = math.radians(NF / FPS * 6)
halo.keyframe_insert("rotation_euler", frame=NF)
set_interp(halo)

# ----------------------------------------------------------------------------- snow / ash particles
emit_me = bpy.data.meshes.new("SnowEmit")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=18)
bm.to_mesh(emit_me)
bm.free()
emitter = link(bpy.data.objects.new("SnowEmitter", emit_me))
emitter.location = (0, 2, 9)
emitter.rotation_euler = (math.pi, 0, 0)
flake = add_sphere("Flake", (0, 0, -50), (0.018, 0.018, 0.018), 8, 4)
flake.data.materials.append(mat("FlakeMat", (1, 1, 1), emit=(0.9, 0.95, 1.0), emit_str=2.5))
flake.hide_render = False
ps = emitter.modifiers.new("snow", "PARTICLE_SYSTEM").particle_system
pset = ps.settings
pset.count = 2600
pset.frame_start, pset.frame_end = -240, NF
pset.lifetime = 320
pset.emit_from = "FACE"
pset.normal_factor = 0.6
pset.effector_weights.gravity = 0.02
pset.brownian_factor = 0.4
pset.render_type = "OBJECT"
pset.instance_object = flake
pset.particle_size = 1.0
pset.size_random = 0.6
emitter.show_instancer_for_render = False

# ----------------------------------------------------------------------------- lights
moon_sun = bpy.data.lights.new("MoonLight", "SUN")
moon_sun.energy = 0.7
moon_sun.color = (0.7, 0.8, 1.0)
moon_sun.angle = math.radians(2)
ms = link(bpy.data.objects.new("MoonLight", moon_sun))
ms.rotation_euler = (math.radians(55), math.radians(-20), math.radians(160))

fill = bpy.data.lights.new("Fill", "AREA")
fill.energy, fill.size = 45, 3
fill.color = (0.65, 0.75, 1.0)
fo = link(bpy.data.objects.new("Fill", fill))
fo.location = (0.5, -4.5, 2.6)
fo.rotation_euler = (math.radians(65), 0, 0)

rims = []
for s in (-1, 1):
    rl = bpy.data.lights.new(f"Rim{s}", "AREA")
    rl.energy, rl.size = 300, 2.0
    ro = link(bpy.data.objects.new(f"Rim{s}", rl))
    ro.location = (s * 1.8, 2.4, 2.4)
    tc = ro.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.get("RimTarget") or link(bpy.data.objects.new("RimTarget", None))
    tgt.location = (0, 0, 1.4)
    tc.target = tgt
    rims.append(rl)

# ----------------------------------------------------------------------------- section colour keys
def pal_at(name):
    return PAL[name]


for i, s in enumerate(SECT):
    p = pal_at(s["pal"])
    f0 = fr(s["start"])
    f_in = f0 if i == 0 else max(1, f0 - int(0.6 * FPS))
    for f, pp in ((f_in, pal_at(SECT[i - 1]["pal"]) if i > 0 else p), (f0 + int(0.6 * FPS), p)):
        for rl in rims:
            rl.color = pp[0]
            rl.keyframe_insert("color", frame=f)
        n_hor.outputs[0].default_value = (*pp[1], 1)
        n_hor.outputs[0].keyframe_insert("default_value", frame=f)
        n_zen.outputs[0].default_value = (*pp[2], 1)
        n_zen.outputs[0].keyframe_insert("default_value", frame=f)
        hb = halo_m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
        hb.default_value = (*pp[3], 1)
        hb.keyframe_insert("default_value", frame=f)

# ----------------------------------------------------------------------------- beat pulses
def in_drop(t):
    return SEC["drop"]["start"] <= t < SEC["outro"]["start"]


halo_str = halo_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
eye_str = eye3.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for bi, b in enumerate(BEATS):
    f = fr(b)
    if f > NF:
        break
    down = bi % 4 == 0
    amp = (1.6 if down else 1.0) * (1.5 if in_drop(b) else 1.0)
    for v, ff in ((amp, f), (0.0, f + 5)):
        halo_str.default_value = 3.0 + 6.0 * v
        halo_str.keyframe_insert("default_value", frame=ff)
        for rl in rims:
            rl.energy = 260 + 420 * v
            rl.keyframe_insert("energy", frame=ff)
        eye_str.default_value = (4.0 + 10 * v) * (4.0 if in_drop(b) else 1.0)
        eye_str.keyframe_insert("default_value", frame=ff)
    # damru shake on every beat
    damru.rotation_euler = (0, math.radians(18 if bi % 2 else -18) * amp, 0)
    damru.keyframe_insert("rotation_euler", frame=f)
    damru.rotation_euler = (0, 0, 0)
    damru.keyframe_insert("rotation_euler", frame=f + 4)

# exposure flashes: drop + start of each rap
vs = scn.view_settings
vs.exposure = 0.0
vs.keyframe_insert("exposure", frame=1)
for t0, peak in [(DROP, 3.2)] + [(r, 1.6) for r in RAPS]:
    f = fr(t0)
    vs.exposure = 0.0
    vs.keyframe_insert("exposure", frame=f - 1)
    vs.exposure = peak
    vs.keyframe_insert("exposure", frame=f)
    vs.exposure = 0.0
    vs.keyframe_insert("exposure", frame=f + int(0.9 * FPS))
# fade from / to black
for f, v in ((1, -6.0), (int(1.5 * FPS), 0.0), (NF - int(2.5 * FPS), 0.0), (NF, -8.0)):
    vs.exposure = v
    vs.keyframe_insert("exposure", frame=f)

# ----------------------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 40
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 4.0
cam = link(bpy.data.objects.new("Cam", cam_d))
scn.camera = cam
target = link(bpy.data.objects.new("CamTarget", None))
cam_d.dof.focus_object = target
trk = cam.constraints.new("TRACK_TO")
trk.target = target
trk.track_axis, trk.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"


def orbit(r, ang_deg, z):
    a = math.radians(ang_deg)
    return (r * math.sin(a), -r * math.cos(a), z)


S = SEC
shots = [  # (time, camera location, target location, lens)
    (0.0, (0, -95, 34), (0, 60, 22), 30),
    (S["verse1"]["start"] - 0.5, orbit(9, -8, 2.2), (0, 0, 1.4), 40),
    (S["rap1"]["start"] - 0.1, orbit(10, 24, 2.0), (0, 0, 1.3), 40),
    (S["rap1"]["start"], orbit(6.5, 32, 1.6), (0, 0, 1.5), 35),
    (S["verse2"]["start"] - 0.1, orbit(6.0, -30, 1.8), (0, 0, 1.5), 35),
    (S["verse2"]["start"], orbit(13, -45, 0.9), (0, 0, 2.2), 40),
    (S["rap2"]["start"] - 0.1, orbit(12, -5, 1.2), (0, 0, 2.0), 40),
    (S["rap2"]["start"], orbit(7, 20, 1.5), (0, 0, 1.5), 35),
    (S["bridge"]["start"], orbit(6, -10, 1.7), (0, 0, 1.6), 40),
    (DROP - 0.05, orbit(2.2, 0, 1.85), (0, 0, 1.8), 55),
    (DROP + 1.4, orbit(16, 0, 5.5), (0, 0, 2.6), 30),
    (S["chorus"]["start"] - 0.1, orbit(17, 70, 4.5), (0, 0, 2.4), 30),
    (S["chorus"]["start"], orbit(8, -25, 1.4), (0, 0, 1.7), 40),
    (S["outro"]["start"], orbit(9, 20, 2.4), (0, 0, 1.6), 40),
    (T["duration"], (0, -60, 26), (0, 80, 30), 32),
]
for t, loc, tg, lens in shots:
    f = max(1, min(NF, fr(t)))
    cam.location = loc
    cam.keyframe_insert("location", frame=f)
    target.location = tg
    target.keyframe_insert("location", frame=f)
    cam_d.lens = lens
    cam_d.keyframe_insert("lens", frame=f)
# smooth eased moves, but hard cuts where two keys are < 0.2 s apart
for idb in (cam, target, cam_d):
    for fc in idb.animation_data.action.fcurves:
        kps = fc.keyframe_points
        for i, kp in enumerate(kps):
            kp.interpolation = "BEZIER"
            if i + 1 < len(kps) and kps[i + 1].co.x - kp.co.x <= 0.2 * FPS + 1:
                kp.interpolation = "CONSTANT"

# handheld shake during raps and the drop
for fc in cam.animation_data.action.fcurves:
    for s0, s1, strength in ((S["rap1"]["start"], S["verse2"]["start"], 0.05),
                             (S["rap2"]["start"], S["bridge"]["start"], 0.05),
                             (DROP, DROP + 3.0, 0.18)):
        nm = fc.modifiers.new("NOISE")
        nm.scale, nm.strength = 6.0, strength
        nm.phase = random.random() * 100
        nm.use_restricted_range = True
        nm.frame_start, nm.frame_end = fr(s0), fr(s1)
        nm.blend_in = nm.blend_out = 6

# ----------------------------------------------------------------------------- compositor glow
try:
    scn.use_nodes = True
    ct = scn.node_tree
    ct.nodes.clear()
    rl_ = ct.nodes.new("CompositorNodeRLayers")
    gl = ct.nodes.new("CompositorNodeGlare")
    comp = ct.nodes.new("CompositorNodeComposite")
    try:
        gl.glare_type = "BLOOM"
    except TypeError:
        gl.glare_type = "FOG_GLOW"
    for nm_, val in (("Threshold", 0.8), ("Size", 0.6), ("Strength", 0.6)):
        if nm_ in gl.inputs:
            gl.inputs[nm_].default_value = val
    ct.links.new(rl_.outputs["Image"], gl.inputs["Image"])
    ct.links.new(gl.outputs["Image"], comp.inputs["Image"])
except Exception as e:  # compositor is a nice-to-have
    print("compositor skipped:", e)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SCENE SAVED", OUT, "frames", NF)
