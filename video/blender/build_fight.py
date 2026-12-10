"""Tripurantaka: Shiva destroys the three flying cities of the asuras (Tripura) with one arrow.

Replaces the drop of take 3 (120.0 s -> 144.8 s, frames 2881-3475) in the Blender video.
run: blender -b -P build_fight.py -- take3_timing.json out.blend [--res 1280x720] [--samples 16]

Beats of the drop drive the action:
  120.0  third eye opens, shockwave; the asura army charges across the plain
  121.5  wide shot through the charging army
  124.4  trishul lightning strikes on every beat, asuras blown away as embers
  130.2  the three cities (gold, silver, iron) drift into one line in the sky
  131.4  Shiva draws the Pinaka bow, the arrow ignites
  137.7  release; the arrow hits the aligned cities on the next beat (138.3): fireball
  139.9  Shiva against the burning sky, ash falling; arms raised (tandava) into the chorus
"""
import json
import math
import random
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
TIMING, OUT = argv[0], argv[1]
RES, SAMPLES = "1280x720", 16
for i, a in enumerate(argv):
    if a == "--res":
        RES = argv[i + 1]
    if a == "--samples":
        SAMPLES = int(argv[i + 1])

T = json.load(open(TIMING, encoding="utf-8"))
FPS = T["fps"]
SEC = {s["name"]: s for s in T["sections"]}
T0, T1 = SEC["drop"]["start"], SEC["chorus"]["start"]


def fr(t):
    return int(round(t * FPS)) + 1


F0, F1 = fr(T0), fr(T1) - 1
BEATS = [b for b in T["beats"] if T0 - 0.3 < b < T1 + 0.3]


def beat_near(t):
    return min(BEATS, key=lambda b: abs(b - t))


STRIKES = [b for b in BEATS if 124.3 < b < 130.3]
DRAW, RELEASE = beat_near(131.35), beat_near(137.69)
HIT = beat_near(138.28)
TANDAVA = beat_near(141.08)
random.seed(1008)

# ----------------------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS
scn.frame_start, scn.frame_end = F0, F1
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


def emis(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def link(obj):
    scn.collection.objects.link(obj)
    return obj


def add_sphere(name, loc, scale, seg=32, ring=16, parent=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    ob.location, ob.scale = loc, scale
    if parent:
        ob.parent = parent
    return ob


def add_capsule(name, a, b, r1, r2=None, seg=24, parent=None):
    a, b = Vector(a), Vector(b)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2 if r2 is not None else r1,
                          depth=(b - a).length)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    if parent:
        ob.parent = parent
    return ob


def curve_obj(name, pts, bevel, mat_, res=16, parent=None, order=4):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = bevel
    cu.bevel_resolution = 4
    cu.resolution_u = res
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_endpoint_u = True
    sp.order_u = min(order, len(pts))
    ob = link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(mat_)
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    if parent:
        e.parent = parent
    return e


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def show_between(ob, f_on, f_off=None):
    """Visible (render) only from f_on until f_off (exclusive)."""
    for f, hide in ((F0, True), (f_on, False)) + (((f_off, True),) if f_off else ()):
        ob.hide_render = hide
        ob.keyframe_insert("hide_render", frame=f)
        ob.hide_viewport = hide
        ob.keyframe_insert("hide_viewport", frame=f)
    if f_on <= F0:
        ob.hide_render = ob.hide_viewport = False
        ob.keyframe_insert("hide_render", frame=F0)
        ob.keyframe_insert("hide_viewport", frame=F0)


def key_val(sock, pairs, interp=None):
    for f, v in pairs:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


# ----------------------------------------------------------------------------- world: storm sky -> burning sky
world = bpy.data.worlds.new("Storm")
scn.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
W = nt.nodes.new
n_out, n_bg = W("ShaderNodeOutputWorld"), W("ShaderNodeBackground")
n_tc, n_sep, n_map = W("ShaderNodeTexCoord"), W("ShaderNodeSeparateXYZ"), W("ShaderNodeMapRange")
n_mix = W("ShaderNodeMix")
n_mix.data_type = "RGBA"
n_hor, n_zen = W("ShaderNodeRGB"), W("ShaderNodeRGB")
n_noise = W("ShaderNodeTexNoise")
n_noise.inputs["Scale"].default_value = 2.2
n_noise.inputs["Detail"].default_value = 8
n_cr = W("ShaderNodeValToRGB")
n_cr.color_ramp.elements[0].position, n_cr.color_ramp.elements[1].position = 0.38, 0.72
n_cr.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1)
n_cr.color_ramp.elements[1].color = (1.4, 1.4, 1.4, 1)
n_mul = W("ShaderNodeMix")
n_mul.data_type = "RGBA"
n_mul.blend_type = "MULTIPLY"
n_mul.inputs["Factor"].default_value = 1.0
n_map.inputs["From Min"].default_value = -0.05
n_map.inputs["From Max"].default_value = 0.55
L = nt.links
L.new(n_tc.outputs["Generated"], n_sep.inputs[0])
L.new(n_sep.outputs["Z"], n_map.inputs["Value"])
L.new(n_map.outputs["Result"], n_mix.inputs["Factor"])
L.new(n_hor.outputs[0], n_mix.inputs["A"])
L.new(n_zen.outputs[0], n_mix.inputs["B"])
L.new(n_tc.outputs["Generated"], n_noise.inputs["Vector"])
L.new(n_noise.outputs["Fac"], n_cr.inputs["Fac"])
L.new(n_mix.outputs["Result"], n_mul.inputs["A"])
L.new(n_cr.outputs["Color"], n_mul.inputs["B"])
L.new(n_mul.outputs["Result"], n_bg.inputs["Color"])
L.new(n_bg.outputs[0], n_out.inputs[0])
fH = fr(HIT)
key_val(n_hor.outputs[0], [(F0, (0.16, 0.025, 0.05, 1)), (fH, (0.16, 0.025, 0.05, 1)),
                           (fH + 10, (1.2, 0.38, 0.06, 1)), (F1, (0.55, 0.14, 0.03, 1))])
key_val(n_zen.outputs[0], [(F0, (0.012, 0.002, 0.02, 1)), (fH, (0.012, 0.002, 0.02, 1)),
                           (fH + 10, (0.20, 0.05, 0.02, 1)), (F1, (0.07, 0.015, 0.01, 1))])
# drifting storm clouds
n_noise.noise_dimensions = "4D"
key_val(n_noise.inputs["W"], [(F0, 0.0), (F1, 1.6)])

# ----------------------------------------------------------------------------- ground: cracked plain with lava veins
def ground():
    size, n = 700.0, 200
    me = bpy.data.meshes.new("Plain")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    peaks = [((-160, -260), 60, 70), ((140, -280), 70, 80), ((0, -330), 90, 90), ((-260, -120), 50, 70),
             ((260, -140), 55, 70), ((-200, 120), 45, 70), ((200, 110), 45, 70), ((0, 180), 60, 80)]
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        z = 0.0
        for (px, py), hgt, rad in peaks:
            d = math.hypot(x - px, y - py)
            z = max(z, hgt * max(0.0, 1 - d / rad) ** 1.5)
        from mathutils import noise as _n
        z += (0.6 + z * 0.15) * _n.fractal(Vector((x * 0.03, y * 0.03, 0)), 1.0, 2.0, 5)
        v.co.z = z
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = link(bpy.data.objects.new("Plain", me))
    m = bpy.data.materials.new("LavaRock")
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.03, 0.022, 0.025, 1)
    b.inputs["Roughness"].default_value = 0.85
    tc = t.nodes.new("ShaderNodeTexCoord")
    vor = t.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.11
    nz = t.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.05
    vm = t.nodes.new("ShaderNodeVectorMath")
    vm.operation = "ADD"
    nzs = t.nodes.new("ShaderNodeVectorMath")
    nzs.operation = "SCALE"
    nzs.inputs["Scale"].default_value = 6.0
    cr = t.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.0, 0.016
    cr.color_ramp.elements[0].color = (1.0, 0.28, 0.03, 1)
    cr.color_ramp.elements[1].color = (0, 0, 0, 1)
    t.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    t.links.new(nz.outputs["Color"], nzs.inputs[0])
    t.links.new(tc.outputs["Object"], vm.inputs[0])
    t.links.new(nzs.outputs[0], vm.inputs[1])
    t.links.new(vm.outputs[0], vor.inputs["Vector"])
    t.links.new(vor.outputs["Distance"], cr.inputs["Fac"])
    t.links.new(cr.outputs["Color"], b.inputs["Emission Color"])
    key_val(b.inputs["Emission Strength"], [(F0, 1.6), (fH, 1.6), (fH + 12, 3.0), (F1, 2.0)])
    me.materials.append(m)
    return ob


ground()

# ----------------------------------------------------------------------------- Rudra (standing Shiva, giant)
G = 7.0  # local figure is ~2.1 units tall; scaled to ~15 m
root = empty("Rudra", (0, 0, 0))
root.scale = (G, G, G)
skin = mat("Skin", (0.02, 0.06, 0.24), rough=0.42)
skin.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.2
tiger = mat("Tiger", (0.32, 0.13, 0.03), rough=0.75)
hairm = mat("Jata", (0.015, 0.012, 0.015), rough=0.7)
gold = mat("Gold", (1.0, 0.7, 0.25), rough=0.25, metal=1.0, emit=(1.0, 0.6, 0.2), emit_str=0.8)
ashm = mat("Ash", (0.92, 0.92, 0.95), rough=0.8)
snake_m = mat("Snake", (0.04, 0.32, 0.18), rough=0.35)
eye3 = mat("ThirdEye", (1, 0.4, 0.1), emit=(1.0, 0.45, 0.12), emit_str=2.0)
eyes = mat("Eyes", (1, 1, 1), emit=(0.75, 0.9, 1.0), emit_str=6.0)
cres_m = mat("Crescent", (1, 1, 0.95), emit=(1.0, 0.98, 0.88), emit_str=10.0)
bead_m = mat("Rudraksha", (0.18, 0.07, 0.03), rough=0.7)

body = [
    add_sphere("hips", (0, 0, 1.0), (0.20, 0.14, 0.13)),
    add_sphere("belly", (0, -0.01, 1.18), (0.19, 0.135, 0.16)),
    add_sphere("torso", (0, 0, 1.33), (0.23, 0.145, 0.20)),
    add_sphere("chest", (0, 0, 1.47), (0.27, 0.15, 0.12)),
    add_capsule("neck", (0, 0, 1.55), (0, 0, 1.68), 0.055),
    add_sphere("head", (0, 0, 1.77), (0.095, 0.105, 0.125)),
]
for s in (-1, 1):
    hip, knee, foot = (s * 0.11, 0, 0.98), (s * 0.27, -0.06, 0.52), (s * 0.37, 0.02, 0.06)
    body += [add_capsule(f"thigh{s}", hip, knee, 0.085, 0.07), add_capsule(f"shin{s}", knee, foot, 0.065, 0.05),
             add_sphere(f"knee{s}", knee, (0.075, 0.075, 0.075)),
             add_sphere(f"foot{s}", (foot[0], foot[1] - 0.06, 0.035), (0.06, 0.12, 0.04)),
             add_sphere(f"deltoid{s}", (s * 0.29, 0, 1.47), (0.085, 0.085, 0.085))]
torso = join(body, "RudraBody")
torso.parent = root
torso.data.materials.append(skin)
sub = torso.modifiers.new("sub", "SUBSURF")
sub.levels = sub.render_levels = 1

skirt = add_capsule("TigerSkin", (0, 0, 1.06), (0, 0, 0.80), 0.235, 0.27, parent=root)
skirt.data.materials.append(tiger)
jata = [add_sphere("bun1", (0, 0.02, 1.92), (0.085, 0.08, 0.075)),
        add_sphere("bun2", (0, 0.02, 2.0), (0.065, 0.06, 0.06)),
        add_sphere("bun3", (0, 0.02, 2.07), (0.04, 0.04, 0.045)),
        add_sphere("hairback", (0, 0.07, 1.66), (0.13, 0.07, 0.2))]
jata_ob = join(jata, "Jata")
jata_ob.parent = root
jata_ob.data.materials.append(hairm)
for k in range(7):  # flowing locks blown back by the storm
    a = math.radians(-60 + k * 20)
    x0, y0 = 0.09 * math.sin(a), 0.06 + 0.04 * math.cos(a)
    pts = [(x0, y0, 1.86), (x0 * 1.6, y0 + 0.18, 1.78), (x0 * 2.2, y0 + 0.36, 1.62 + 0.03 * k % 2),
           (x0 * 2.6, y0 + 0.52, 1.48)]
    curve_obj(f"lock{k}", pts, 0.016, hairm, parent=root)
for s in (-1, 1):
    add_sphere(f"eye{s}", (s * 0.033, -0.098, 1.79), (0.022, 0.008, 0.007), 16, 8, parent=root).data.materials.append(eyes)
for i, z in enumerate((1.845, 1.86, 1.875)):
    add_sphere(f"tilak{i}", (0, -0.092, z), (0.055, 0.012, 0.004), 16, 8, parent=root).data.materials.append(ashm)
third = add_sphere("ThirdEyeObj", (0, -0.104, 1.83), (0.008, 0.006, 0.019), 16, 8, parent=root)
third.data.materials.append(eye3)
curve_obj("Crescent", [(0.06 + 0.06 * math.cos(math.radians(d)), 0.0, 1.97 + 0.06 * math.sin(math.radians(d)))
                       for d in range(-70, 200, 20)], 0.011, cres_m, parent=root)
snake_pts = [(0.085 * math.cos(math.radians(d)), -0.07 * math.sin(math.radians(d)), 1.57)
             for d in range(200, 470, 30)] + [(0.11, -0.05, 1.66), (0.12, -0.07, 1.74)]
curve_obj("Snake", snake_pts, 0.016, snake_m, parent=root)
add_sphere("Hood", (0.12, -0.075, 1.77), (0.035, 0.015, 0.04), 16, 8, parent=root).data.materials.append(snake_m)
for i in range(19):
    a = math.radians(200 + 140 * i / 18)
    add_sphere(f"bead{i}", (0.17 * math.cos(a), -0.16 - 0.01 * math.sin(a), 1.47 + 0.18 * math.sin(a)),
               (0.014, 0.014, 0.014), 10, 5, parent=root).data.materials.append(bead_m)

# arms: shoulder empty -> upper arm, elbow empty -> forearm, hand empty (holds weapons)
UP, FO = 0.30, 0.28
arms = {}
for side, x in (("bow", 0.29), ("draw", -0.29)):
    sh = empty(f"Shoulder_{side}", (x, 0, 1.47), root)
    sh.rotation_mode = "QUATERNION"
    add_capsule(f"upper_{side}", (0, 0, 0), (0, 0, -UP), 0.068, 0.058, parent=sh).data.materials.append(skin)
    el = empty(f"Elbow_{side}", (0, 0, -UP), sh)
    el.rotation_mode = "QUATERNION"
    add_sphere(f"elbowball_{side}", (0, 0, 0), (0.058, 0.058, 0.058), parent=el).data.materials.append(skin)
    add_capsule(f"fore_{side}", (0, 0, 0), (0, 0, -FO), 0.056, 0.045, parent=el).data.materials.append(skin)
    add_capsule(f"band_{side}", (0, 0, -0.05), (0, 0, -0.09), 0.06, 0.06, parent=el).data.materials.append(gold)
    hand = empty(f"Hand_{side}", (0, 0, -FO), el)
    add_sphere(f"fist_{side}", (0, 0, -0.03), (0.05, 0.045, 0.055), parent=hand).data.materials.append(skin)
    arms[side] = (sh, el, hand)


def pose(side, upper, fore, frame):
    sh, el, _ = arms[side]
    q1 = Vector((0, 0, -1)).rotation_difference(Vector(upper).normalized())
    d2 = q1.inverted() @ Vector(fore).normalized()
    q2 = Vector((0, 0, -1)).rotation_difference(d2)
    sh.rotation_quaternion = q1
    sh.keyframe_insert("rotation_quaternion", frame=frame)
    el.rotation_quaternion = q2
    el.keyframe_insert("rotation_quaternion", frame=frame)


AIM = Vector((0.04, -0.72, 0.69)).normalized()  # bow arm points at the aligned cities
# trishul raised in the draw hand, bow arm low and wide
pose("bow", (0.55, -0.25, -0.8), (0.35, -0.55, -0.6), F0)
pose("draw", (-0.35, -0.05, 1.0), (-0.1, -0.15, 1.0), F0)
for i, b in enumerate(STRIKES):  # swing the trishul down on each strike, back up between
    f = fr(b)
    pose("draw", (-0.35, -0.05, 1.0), (-0.1, -0.15, 1.0), f - 4)
    pose("draw", (-0.2, -1.0, 0.25), (-0.1, -1.0, -0.15), f)
    pose("draw", (-0.3, -0.5, 0.9), (-0.15, -0.6, 0.8), f + 6)
    pose("bow", (0.6, -0.35, -0.7) if i % 2 else (0.5, -0.2, -0.85), (0.4, -0.6, -0.5), f)
fD = fr(DRAW)
pose("draw", (-0.35, -0.05, 1.0), (-0.1, -0.15, 1.0), fD - 6)
pose("bow", (0.55, -0.25, -0.8), (0.35, -0.55, -0.6), fD - 6)
pose("bow", AIM + Vector((0.12, 0, 0)), AIM, fD + 6)
pose("draw", (-0.1, -0.7, 0.6), (0.3, -0.8, 0.3), fD + 6)  # reaching for the string
fFull = fD + int(1.6 * FPS)
pose("draw", (-0.25, 0.62, 0.5), (0.85, -0.5, 0.15), fFull)  # full draw, hand at the cheek
pose("bow", AIM + Vector((0.12, 0, 0)), AIM, fFull)
fR = fr(RELEASE)
pose("draw", (-0.25, 0.62, 0.5), (0.85, -0.5, 0.15), fR - 1)
pose("bow", AIM + Vector((0.12, 0, 0)), AIM, fR + 8)
pose("draw", (-0.55, 0.55, 0.35), (-0.6, 0.6, 0.1), fR + 3)  # follow-through after the release
fT = fr(TANDAVA)
pose("bow", (0.6, -0.1, 0.75), (0.45, -0.2, 0.9), fT)  # arms raised: victory / tandava
pose("draw", (-0.6, -0.1, 0.75), (-0.45, -0.2, 0.9), fT)
pose("bow", (0.65, -0.05, 0.7), (0.5, -0.1, 0.85), F1)
pose("draw", (-0.65, -0.05, 0.7), (-0.5, -0.1, 0.85), F1)

# trishul in the draw hand (along the arm direction, i.e. local -Z)
_, _, hand_d = arms["draw"]
tri = empty("Trishul", (0, 0, -0.03), hand_d)
curve_obj("TriShaft", [(0, 0, 0.55), (0, 0, 0), (0, 0, -0.95)], 0.012, gold, parent=tri, order=3)
curve_obj("TriSpear", [(0, 0, -0.95), (0, 0, -1.08), (0, 0, -1.2)], 0.014, gold, parent=tri, order=3)
for s in (-1, 1):
    curve_obj(f"TriProng{s}", [(0, 0, -0.95), (s * 0.11, 0, -0.97), (s * 0.12, 0, -1.08), (s * 0.08, 0, -1.17)],
              0.012, gold, parent=tri)
tri_tip = empty("TriTip", (0, 0, -1.2), tri)
damru = add_capsule("Damru", (0, -0.03, -0.75), (0, 0.03, -0.75), 0.05, 0.015, parent=tri)
damru.data.materials.append(mat("Drum", (0.45, 0.16, 0.06), rough=0.5))
for o in [tri] + list(tri.children):
    show_between(o, F0, fD)

# Pinaka bow in the bow hand: arc across local X, bulging along -Z (away from Shiva)
_, _, hand_b = arms["bow"]
bow = empty("Pinaka", (0, 0, -0.02), hand_b)
bow.rotation_euler = (0, math.radians(90), 0)
bow_m = mat("BowGold", (1.0, 0.68, 0.22), rough=0.2, metal=1.0, emit=(1.0, 0.55, 0.15), emit_str=2.0)
arc = [(0.62 * s, 0, -0.14 * (1 - s * s) - 0.02 * s * s) for s in [i / 8 - 1 for i in range(17)]]
curve_obj("BowArc", arc, 0.018, bow_m, parent=bow, res=24)
string_m = mat("String", (1, 0.9, 0.6), emit=(1.0, 0.85, 0.5), emit_str=4.0)
cu = bpy.data.curves.new("BowString", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = 0.004
sp = cu.splines.new("POLY")
sp.points.add(2)
for p, c in zip(sp.points, [(-0.62, 0, -0.02), (0, 0, 0.0), (0.62, 0, -0.02)]):
    p.co = (*c, 1)
string = link(bpy.data.objects.new("BowString", cu))
string.data.materials.append(string_m)
string.parent = bow
nock = empty("Nock", (0, 0, 0), bow)
hk = string.modifiers.new("hook", "HOOK")
hk.object = nock
hk.vertex_indices_set([1])
for f, z in ((F0, 0.0), (fD + 6, 0.0), (fFull, 0.42), (fR - 1, 0.44), (fR, -0.04), (fR + 2, 0.03), (fR + 5, 0.0)):
    nock.location = (0, 0, z)
    nock.keyframe_insert("location", frame=f)
fire = mat("ArrowFire", (1, 0.6, 0.2), emit=(1.0, 0.55, 0.12), emit_str=6.0)
arrow = empty("ArrowNocked", (0, 0, 0), nock)
shaft = add_capsule("ArrowShaft", (0, 0, 0.02), (0, 0, -0.9), 0.008, parent=arrow)
head = add_capsule("ArrowHead", (0, 0, -0.9), (0, 0, -1.02), 0.03, 0.0, parent=arrow)
for o in (shaft, head):
    o.data.materials.append(fire)
glow = add_sphere("ArrowGlow", (0, 0, -0.95), (0.05, 0.05, 0.12), parent=arrow)
glow.data.materials.append(fire)
key_val(emis(fire), [(F0, 6.0), (fD + 6, 6.0), (fFull, 25.0), (fR, 60.0), (fR + 30, 40.0)])
for o in [bow] + list(bow.children) + list(nock.children) + [shaft, head, glow]:
    show_between(o, fD)
for o in (arrow, shaft, head, glow):
    show_between(o, fD + 6, fR + 1)
bow.scale = (0.01, 0.01, 0.01)
bow.keyframe_insert("scale", frame=fD)
bow.scale = (1, 1, 1)
bow.keyframe_insert("scale", frame=fD + 6)

# third eye: opens at the drop
key_val(emis(eye3), [(F0, 2.0), (F0 + 2, 400.0), (F0 + 30, 60.0), (fFull, 60.0), (fR, 300.0), (fR + 24, 80.0)])

# ----------------------------------------------------------------------------- the three cities of Tripura
city_mats = [mat("CityGold", (1.0, 0.72, 0.28), rough=0.22, metal=1.0, emit=(1.0, 0.6, 0.2), emit_str=1.5),
             mat("CitySilver", (0.85, 0.88, 0.95), rough=0.18, metal=1.0, emit=(0.6, 0.75, 1.0), emit_str=1.3),
             mat("CityIron", (0.12, 0.11, 0.12), rough=0.5, metal=1.0, emit=(1.0, 0.15, 0.05), emit_str=1.5)]
rim_cols = [(1.0, 0.65, 0.2), (0.6, 0.8, 1.0), (1.0, 0.2, 0.05)]
rock_m = mat("FloatRock", (0.05, 0.04, 0.04), rough=0.9, emit=(1.0, 0.25, 0.05), emit_str=0.8)
bow_world = Vector((0.29 * G + 0.5, -2.5, 1.47 * G + 3.0))
CITY_D = (150.0, 185.0, 220.0)
cities = []
for ci in range(3):
    R = 15.0 - ci * 1.5
    parts = []
    me = bpy.data.meshes.new(f"base{ci}")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=R, radius2=R * 0.96, depth=1.6)
    bm.to_mesh(me)
    bm.free()
    parts.append(link(bpy.data.objects.new(f"disc{ci}", me)))
    for k in range(34):
        a, r = random.uniform(0, 2 * math.pi), R * math.sqrt(random.uniform(0.0, 0.85))
        x, y = r * math.cos(a), r * math.sin(a)
        hgt = random.uniform(2.0, 9.0) * (1.6 if r < R * 0.3 else 1.0)
        tw = random.uniform(0.7, 1.6)
        parts.append(add_capsule(f"tower{ci}_{k}", (x, y, 0.8), (x, y, 0.8 + hgt), tw, tw * 0.9, seg=12))
        if random.random() < 0.6:
            parts.append(add_capsule(f"spire{ci}_{k}", (x, y, 0.8 + hgt), (x, y, 0.8 + hgt + tw * 2.2), tw * 1.05,
                                     0.0, seg=12))
        else:
            parts.append(add_sphere(f"dome{ci}_{k}", (x, y, 0.8 + hgt), (tw, tw, tw * 0.9), 16, 8))
    city = join(parts, f"Tripura{ci}")
    city.data.materials.append(city_mats[ci])
    rock = add_capsule(f"rock{ci}", (0, 0, -0.6), (0, 0, -R * 0.9), R * 0.95, 1.0, seg=20, parent=city)
    rock.data.materials.append(rock_m)
    ring_m = mat(f"Rim{ci}", rim_cols[ci], emit=rim_cols[ci], emit_str=12.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=R + 0.4, minor_radius=0.25, major_segments=64, minor_segments=8)
    ring = bpy.context.active_object
    ring.name = f"CityRing{ci}"
    ring.data.materials.append(ring_m)
    ring.parent = city
    cl = bpy.data.lights.new(f"CityLight{ci}", "POINT")
    cl.energy, cl.color, cl.shadow_soft_size = 1.5e6, rim_cols[ci], 6
    clo = link(bpy.data.objects.new(f"CityLight{ci}", cl))
    clo.parent = city
    clo.location = (0, 0, 22)
    aligned = bow_world + AIM * CITY_D[ci]
    off = Vector((random.choice((-1, 1)) * (45 + 15 * ci), 30 - 25 * ci, -15 + 18 * ci))
    city.rotation_mode = "XYZ"
    for f, p in ((F0, aligned + off), (fr(127.0), aligned + off * 0.75), (fr(130.2), aligned + off * 0.4),
                 (fr(beat_near(135.95)), aligned)):
        city.location = p
        city.keyframe_insert("location", frame=f)
    city.rotation_euler = (math.radians(8), 0, 0)
    city.keyframe_insert("rotation_euler", frame=F0)
    city.rotation_euler = (math.radians(8), 0, math.radians(40 * (1 if ci % 2 else -1)))
    city.keyframe_insert("rotation_euler", frame=fr(HIT))
    for o in [city] + list(city.children):
        show_between(o, F0, fr(HIT))
    cities.append((city, aligned, city_mats[ci], R))

# ----------------------------------------------------------------------------- explosion
fHit = fr(HIT)
hit_c = cities[1][1]
fire_m = bpy.data.materials.new("Fireball")
fire_m.use_nodes = True
ft = fire_m.node_tree
ft.nodes.clear()
fo = ft.nodes.new("ShaderNodeOutputMaterial")
fmix = ft.nodes.new("ShaderNodeMixShader")
ftr = ft.nodes.new("ShaderNodeBsdfTransparent")
fem = ft.nodes.new("ShaderNodeEmission")
fno = ft.nodes.new("ShaderNodeTexNoise")
fno.noise_dimensions = "4D"
fno.inputs["Scale"].default_value = 2.5
fno.inputs["Detail"].default_value = 6
fcr = ft.nodes.new("ShaderNodeValToRGB")
fcr.color_ramp.elements[0].position, fcr.color_ramp.elements[1].position = 0.35, 0.75
fcr.color_ramp.elements[0].color = (1.0, 0.18, 0.02, 1)
fcr.color_ramp.elements[1].color = (1.0, 0.85, 0.45, 1)
ftc = ft.nodes.new("ShaderNodeTexCoord")
ft.links.new(ftc.outputs["Object"], fno.inputs["Vector"])
ft.links.new(fno.outputs["Fac"], fcr.inputs["Fac"])
ft.links.new(fcr.outputs["Color"], fem.inputs["Color"])
ft.links.new(ftr.outputs[0], fmix.inputs[1])
ft.links.new(fem.outputs[0], fmix.inputs[2])
ft.links.new(fmix.outputs[0], fo.inputs["Surface"])
key_val(fno.inputs["W"], [(fHit, 0.0), (F1, 2.5)])
key_val(fem.inputs["Strength"], [(fHit, 22.0), (fHit + 24, 9.0), (F1, 2.0)])
key_val(fmix.inputs["Fac"], [(fHit, 1.0), (fHit + 30, 0.9), (F1, 0.45)])
fball = add_sphere("Fireball", hit_c, (1, 1, 1), 48, 24)
fball.data.materials.append(fire_m)
fball.visible_shadow = False
for f, s in ((fHit, 2.0), (fHit + 8, 40.0), (fHit + 30, 75.0), (F1, 95.0)):
    fball.scale = (s, s, s * 0.8)
    fball.keyframe_insert("scale", frame=f)
show_between(fball, fHit)
core_m = mat("Core", (1, 1, 1), emit=(1.0, 0.95, 0.85), emit_str=200.0)
core = add_sphere("FlashCore", hit_c, (1, 1, 1), 32, 16)
core.data.materials.append(core_m)
core.visible_shadow = False
for f, s in ((fHit, 1.0), (fHit + 5, 45.0), (fHit + 9, 0.01)):
    core.scale = (s, s, s)
    core.keyframe_insert("scale", frame=f)
show_between(core, fHit, fHit + 10)
blast = bpy.data.lights.new("BlastLight", "POINT")
blast.color = (1.0, 0.5, 0.15)
blast.shadow_soft_size = 30
bl = link(bpy.data.objects.new("BlastLight", blast))
bl.location = hit_c
for f, e in ((F0, 0.0), (fHit - 1, 0.0), (fHit + 2, 1.2e8), (fHit + 30, 3e7), (F1, 1.2e7)):
    blast.energy = e
    blast.keyframe_insert("energy", frame=f)

# debris of the three cities
for ci, (city, aligned, cm, R) in enumerate(cities):
    deb_mat = cm.copy()
    deb_mat.name = f"Debris{ci}"
    db = deb_mat.node_tree.nodes["Principled BSDF"]
    db.inputs["Emission Color"].default_value = (1.0, 0.4, 0.08, 1)
    key_val(db.inputs["Emission Strength"], [(fHit, 30.0), (fHit + 48, 6.0), (F1, 1.0)])
    for k in range(45):
        a = random.uniform(0, 2 * math.pi)
        r = R * math.sqrt(random.random())
        p0 = aligned + Vector((r * math.cos(a), r * math.sin(a), random.uniform(0, 6)))
        v = (p0 - hit_c).normalized() * random.uniform(25, 70) + Vector((0, 0, random.uniform(-5, 20)))
        sz = random.uniform(0.6, 2.4)
        d = add_capsule(f"debris{ci}_{k}", (0, 0, -sz), (0, 0, sz), sz * 0.7, sz * 0.2, seg=6)
        d.data.materials.append(deb_mat)
        d.rotation_mode = "XYZ"
        spin = Vector([random.uniform(-6, 6) for _ in range(3)])
        for step in range(0, F1 - fHit + 1, 4):
            dt = step / FPS
            d.location = p0 + v * dt * (1 - 0.18 * dt) + Vector((0, 0, -4.9 * 0.6 * dt * dt))
            d.rotation_euler = spin * dt
            d.keyframe_insert("location", frame=fHit + step)
            d.keyframe_insert("rotation_euler", frame=fHit + step)
        show_between(d, fHit)

# ----------------------------------------------------------------------------- the flying arrow
fly_m = mat("ArrowFly", (1, 0.7, 0.3), emit=(1.0, 0.6, 0.18), emit_str=80.0)
fly = empty("ArrowFly")
fly.rotation_mode = "QUATERNION"
add_capsule("FlyShaft", (0, 0, 0), (0, 0, -6), 0.18, parent=fly).data.materials.append(fly_m)
add_capsule("FlyHead", (0, 0, -6), (0, 0, -7.2), 0.6, 0.0, parent=fly).data.materials.append(fly_m)
trail = add_capsule("FlyTrail", (0, 0, 0), (0, 0, 22), 0.5, 0.02, parent=fly)
trail.data.materials.append(mat("Trail", (1, 0.5, 0.1), emit=(1.0, 0.45, 0.08), emit_str=25.0))
for o in [fly] + list(fly.children):
    o.visible_shadow = False
    show_between(o, fR, fHit + 1)

# ----------------------------------------------------------------------------- the asura army
dark = bpy.data.materials.new("AsuraSkin")
dark.use_nodes = True
at = dark.node_tree
ab = at.nodes["Principled BSDF"]
ab.inputs["Base Color"].default_value = (0.03, 0.012, 0.015, 1)
ab.inputs["Roughness"].default_value = 0.7
oi = at.nodes.new("ShaderNodeObjectInfo")
at.links.new(oi.outputs["Color"], ab.inputs["Emission Color"])
ab.inputs["Emission Strength"].default_value = 5.0
red_eye = mat("AsuraEyes", (1, 0.1, 0.05), emit=(1.0, 0.08, 0.02), emit_str=25.0)
hornm = mat("Horn", (0.35, 0.3, 0.25), rough=0.5)
parts = [add_sphere("ab", (0, 0.05, 1.25), (0.38, 0.28, 0.45), 16, 8),
         add_sphere("ah", (0, -0.15, 1.85), (0.2, 0.2, 0.2), 16, 8),
         add_capsule("al1", (0.18, 0, 0.9), (0.28, 0.15, 0.05), 0.11, seg=8),
         add_capsule("al2", (-0.18, 0, 0.9), (-0.25, -0.2, 0.05), 0.11, seg=8),
         add_capsule("aa1", (0.36, -0.05, 1.5), (0.55, -0.45, 1.15), 0.09, seg=8),
         add_capsule("aa2", (-0.36, -0.05, 1.5), (-0.6, -0.4, 1.35), 0.09, seg=8),
         add_capsule("club", (-0.6, -0.4, 1.35), (-0.75, -0.85, 2.1), 0.07, 0.16, seg=8)]
asura_body = join(parts, "AsuraBase")
asura_body.data.materials.append(dark)
horns = [add_capsule("hn1", (0.12, -0.15, 2.0), (0.3, -0.1, 2.35), 0.05, 0.0, seg=8),
         add_capsule("hn2", (-0.12, -0.15, 2.0), (-0.3, -0.1, 2.35), 0.05, 0.0, seg=8)]
eyes_o = [add_sphere("ae1", (0.07, -0.33, 1.88), (0.035, 0.02, 0.02), 8, 4),
          add_sphere("ae2", (-0.07, -0.33, 1.88), (0.035, 0.02, 0.02), 8, 4)]
for o in horns:
    o.data.materials.append(hornm)
for o in eyes_o:
    o.data.materials.append(red_eye)
base = join([asura_body] + horns + eyes_o, "AsuraBase")
base.scale = (1.4, 1.4, 1.4)
bpy.ops.object.select_all(action="DESELECT")
base.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
base.hide_render = True
base.location = (0, 0, -500)

N_ASURA = 170
asuras = []
for k in range(N_ASURA):
    x = random.uniform(-70, 70)
    y = random.uniform(-160, -45)
    a = link(bpy.data.objects.new(f"Asura{k}", base.data))
    a.rotation_mode = "XYZ"
    a.color = (0, 0, 0, 1)
    asuras.append({"ob": a, "x": x, "y": y, "speed": random.uniform(7, 11), "phase": random.uniform(0, 6.28),
                   "stop": -16 - random.uniform(0, 20) - abs(x) * 0.1, "dead": None})


def asura_pos(A, t):
    dt = t - T0
    y = min(A["y"] + A["speed"] * dt, A["stop"])
    x = A["x"] * (1 - 0.45 * min(1.0, dt / 18))
    z = 0.35 * abs(math.sin(dt * 7.5 + A["phase"]))
    return Vector((x, y, z))


# lightning strikes: each lands near a live asura in the front ranks
strike_pts = []
for b in STRIKES:
    live = [A for A in asuras if A["dead"] is None]
    front = sorted(live, key=lambda A: -asura_pos(A, b).y)[:40]
    tgt = asura_pos(random.choice(front), b) + Vector((random.uniform(-3, 3), random.uniform(-3, 3), 0))
    tgt.z = 0
    strike_pts.append((b, tgt))
    for A in live:
        p = asura_pos(A, b)
        if (p - tgt).length < 11:
            out = (p - tgt)
            out.z = 0
            out = out.normalized() if out.length > 0.1 else Vector((random.uniform(-1, 1), -1, 0)).normalized()
            A["dead"] = (b, p, out * random.uniform(10, 22) + Vector((0, 0, random.uniform(14, 26))))
# the blast at the hit sweeps every remaining asura away from the point under the cities
under = Vector((hit_c.x, hit_c.y, 0))
for A in asuras:
    if A["dead"] is None:
        p = asura_pos(A, HIT + 0.15)
        out = p - under
        out.z = 0
        A["dead"] = (HIT + 0.15 + random.uniform(0, 0.35), p,
                     out.normalized() * random.uniform(18, 40) + Vector((0, 0, random.uniform(10, 25))))

for A in asuras:
    a = A["ob"]
    t_dead = A["dead"][0]
    for f in range(F0, min(F1, fr(t_dead)) + 1, 3):
        t = (f - 1) / FPS
        a.location = asura_pos(A, t)
        a.rotation_euler = (math.radians(12), 0, math.radians(8 * math.sin(t * 7.5 + A["phase"])))
        a.keyframe_insert("location", frame=f)
        a.keyframe_insert("rotation_euler", frame=f)
    t_d, p, v = A["dead"]
    fd = fr(t_d)
    if fd <= F1:
        spin = Vector([random.uniform(-9, 9) for _ in range(3)])
        for step in range(0, int(1.6 * FPS) + 1, 3):
            dt = step / FPS
            a.location = p + v * dt + Vector((0, 0, -9.8 * 0.5 * dt * dt))
            a.rotation_euler = Vector((math.radians(12), 0, 0)) + spin * dt
            a.keyframe_insert("location", frame=fd + step)
            a.keyframe_insert("rotation_euler", frame=fd + step)
        for f, c in ((fd - 1, (0, 0, 0, 1)), (fd, (1.0, 0.35, 0.05, 1)), (fd + int(1.2 * FPS), (1.0, 0.25, 0.03, 1))):
            a.color = c
            a.keyframe_insert("color", frame=f)
        for f, s in ((fd + int(0.9 * FPS), 1.0), (fd + int(1.6 * FPS), 0.0)):
            a.scale = (s, s, s)
            a.keyframe_insert("scale", frame=f)

# bolts: jagged emissive curves from the trishul tip to the strike point
bolt_m = mat("Bolt", (0.8, 0.9, 1), emit=(0.65, 0.82, 1.0), emit_str=45.0)
for i, (b, tgt) in enumerate(strike_pts):
    f = fr(b)
    scn.frame_set(f)
    src = tri_tip.matrix_world.translation.copy()
    pts = []
    n = 14
    for j in range(n + 1):
        u = j / n
        p = src.lerp(tgt, u)
        if 0 < j < n:
            jit = 2.2 * math.sin(math.pi * u) + 0.6
            p += Vector((random.uniform(-jit, jit), random.uniform(-jit, jit), random.uniform(-jit, jit)))
        pts.append(tuple(p))
    bolt = curve_obj(f"Bolt{i}", pts, 0.16, bolt_m, res=2, order=2)
    br_start = Vector(pts[n // 2])
    br = [tuple(br_start + Vector((random.uniform(-5, 5), random.uniform(-5, 5), -k * 2.5)) * (1 if k else 0)
                + (Vector((0, 0, 0)) if k == 0 else Vector((random.uniform(-2, 2), random.uniform(-2, 2), 0))))
          for k in range(4)]
    branch = curve_obj(f"BoltBranch{i}", br, 0.08, bolt_m, res=2, order=2)
    for o in (bolt, branch):
        o.visible_shadow = False
        show_between(o, f, f + 4)
    lt = bpy.data.lights.new(f"StrikeLight{i}", "POINT")
    lt.color = (0.6, 0.78, 1.0)
    lt.shadow_soft_size = 2
    lo = link(bpy.data.objects.new(f"StrikeLight{i}", lt))
    lo.location = tgt + Vector((0, 0, 3))
    for ff, e in ((F0, 0.0), (f - 1, 0.0), (f, 3e5), (f + 8, 0.0)):
        lt.energy = e
        lt.keyframe_insert("energy", frame=ff)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.08, major_segments=48, minor_segments=6,
                                     location=tgt + Vector((0, 0, 0.3)))
    ring = bpy.context.active_object
    ring.name = f"StrikeRing{i}"
    rm_ = mat(f"StrikeRingM{i}", (0.7, 0.85, 1), emit=(0.6, 0.8, 1.0), emit_str=40.0)
    ring.data.materials.append(rm_)
    for ff, s in ((f, 0.5), (f + 10, 16.0)):
        ring.scale = (s, s, s)
        ring.keyframe_insert("scale", frame=ff)
    key_val(emis(rm_), [(f, 40.0), (f + 10, 0.0)])
    show_between(ring, f, f + 11)
scn.frame_set(F0)

# shockwave of the third eye at the drop
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.05, major_segments=96, minor_segments=6,
                                 location=(0, 0, 0.5))
shock = bpy.context.active_object
shock.name = "EyeShock"
sh_m = mat("EyeShockM", (1, 0.6, 0.2), emit=(1.0, 0.55, 0.15), emit_str=50.0)
shock.data.materials.append(sh_m)
for f, s in ((F0, 2.0), (F0 + 30, 140.0)):
    shock.scale = (s, s, s * 3)
    shock.keyframe_insert("scale", frame=f)
key_val(emis(sh_m), [(F0, 60.0), (F0 + 30, 0.0)])
show_between(shock, F0, F0 + 31)

# release: place the flying arrow on the nocked arrow, then fly it into the middle city
scn.frame_set(fR - 1)
m0 = arrow.matrix_world.copy()
p_rel = m0.translation.copy()
dir_ = (hit_c - p_rel).normalized()
fly.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(dir_)
for f, p in ((fR, p_rel), (fHit, hit_c)):
    fly.location = p
    fly.keyframe_insert("location", frame=f)
    fly.keyframe_insert("rotation_quaternion", frame=f)
for fc in fly.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
scn.frame_set(F0)

# ash and embers after the blast
emit_me = bpy.data.meshes.new("AshEmit")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=80)
bm.to_mesh(emit_me)
bm.free()
emitter = link(bpy.data.objects.new("AshEmitter", emit_me))
emitter.location = (0, -30, 55)
emitter.rotation_euler = (math.pi, 0, 0)
ember = add_sphere("Ember", (0, 0, -600), (0.12, 0.12, 0.12), 8, 4)
ember.data.materials.append(mat("EmberM", (1, 0.5, 0.1), emit=(1.0, 0.45, 0.08), emit_str=12.0))
ps = emitter.modifiers.new("ash", "PARTICLE_SYSTEM").particle_system
pset = ps.settings
pset.count = 3000
pset.frame_start, pset.frame_end = fHit - 60, F1
pset.lifetime = 180
pset.emit_from = "FACE"
pset.normal_factor = 1.5
pset.effector_weights.gravity = 0.06
pset.brownian_factor = 1.2
pset.render_type = "OBJECT"
pset.instance_object = ember
pset.size_random = 0.7
emitter.show_instancer_for_render = False
show_between(emitter, fHit)

# ----------------------------------------------------------------------------- lights
sun = bpy.data.lights.new("StormSun", "SUN")
sun.energy, sun.color, sun.angle = 0.25, (1.0, 0.45, 0.35), math.radians(5)
so = link(bpy.data.objects.new("StormSun", sun))
so.rotation_euler = (math.radians(60), 0, math.radians(200))
rims = []
for s in (-1, 1):
    rl = bpy.data.lights.new(f"Rim{s}", "AREA")
    rl.size = 8
    rl.color = (1.0, 0.35, 0.12)
    ro = link(bpy.data.objects.new(f"Rim{s}", rl))
    ro.location = (s * 14, 18, 16)
    tgt_ = empty(f"RimT{s}", (0, 0, 10))
    c = ro.constraints.new("TRACK_TO")
    c.target = tgt_
    rims.append(rl)
fill = bpy.data.lights.new("Fill", "AREA")
fill.size, fill.color = 12, (0.45, 0.55, 1.0)
fo_ = link(bpy.data.objects.new("Fill", fill))
fo_.location = (4, -30, 14)
c = fo_.constraints.new("TRACK_TO")
c.target = empty("FillT", (0, 0, 9))
for f in [F0] + [fr(b) for b in BEATS if fr(b) <= F1]:
    for rl in rims:
        rl.energy = 26000
        rl.keyframe_insert("energy", frame=f)
        rl.energy = 15000
        rl.keyframe_insert("energy", frame=min(F1, f + 6))
fill.energy = 9000
fill.keyframe_insert("energy", frame=F0)

# ----------------------------------------------------------------------------- exposure
vs = scn.view_settings
for f, e in ((F0, 1.8), (F0 + 20, 0.0)):
    vs.exposure = e
    vs.keyframe_insert("exposure", frame=f)
for b in STRIKES:
    f = fr(b)
    for ff, e in ((f - 1, 0.0), (f, 0.35), (f + 5, 0.0)):
        vs.exposure = e
        vs.keyframe_insert("exposure", frame=ff)
for f, e in ((fHit - 1, 0.0), (fHit + 1, 1.8), (fHit + 20, 0.2), (fHit + 60, 0.0), (F1 - 6, 0.0), (F1, 2.5)):
    vs.exposure = e
    vs.keyframe_insert("exposure", frame=f)

# ----------------------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new("Cam")
cam_d.clip_end = 2000
cam = link(bpy.data.objects.new("Cam", cam_d))
scn.camera = cam
ct = empty("CamTarget")
trk = cam.constraints.new("TRACK_TO")
trk.target = ct
trk.track_axis, trk.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
B = beat_near
shots = [  # (time, cam, target, lens); two keys < 0.2 s apart make a hard cut
    (T0, (6, -26, 9.5), (0, 0, 12.0), 42),
    (B(121.53) - 0.05, (4.5, -22, 10.0), (0, 0, 12.4), 46),
    (B(121.53), (24, -96, 5), (0, 0, 8), 28),
    (B(124.41) - 0.05, (18, -80, 4.5), (0, -10, 8), 28),
    (B(124.41), (-75, -38, 9), (0, -32, 7), 32),
    (B(127.29) - 0.05, (-70, -46, 8), (0, -36, 7), 32),
    (B(127.29), (30, -62, 3.5), (0, -8, 9), 30),
    (B(130.19) - 0.05, (26, -56, 4.0), (0, -8, 9.5), 30),
    (B(130.19), (-95, -55, 150), (8, -140, 140), 28),
    (DRAW - 0.05, (-85, -60, 145), (8, -140, 140), 30),
    (DRAW, (-9, 17, 11), (3, -70, 48), 24),
    (B(135.37) - 0.05, (-7, 13, 11.5), (3, -75, 52), 24),
    (B(135.37), (15, -13, 15), (1, -4, 13.5), 38),
    (RELEASE - 0.05, (14, -12, 15), (1, -4, 13.5), 40),
    (RELEASE, (-12, 22, 10), (5, -80, 70), 30),
    (B(139.95) - 0.05, (-13, 24, 9.5), (5, -85, 75), 28),
    (B(139.95), (7, -46, 2), (0, 0, 11), 24),
    (T1, (5, -34, 2.6), (0, 0, 12), 24),
]
for t, loc, tg, lens in shots:
    f = max(F0, min(F1, fr(t)))
    cam.location = loc
    cam.keyframe_insert("location", frame=f)
    ct.location = tg
    ct.keyframe_insert("location", frame=f)
    cam_d.lens = lens
    cam_d.keyframe_insert("lens", frame=f)
for idb in (cam, ct, cam_d):
    for fc in idb.animation_data.action.fcurves:
        kps = fc.keyframe_points
        for i, kp in enumerate(kps):
            kp.interpolation = "BEZIER"
            if i + 1 < len(kps) and kps[i + 1].co.x - kp.co.x <= 0.2 * FPS + 1:
                kp.interpolation = "CONSTANT"
for fc in cam.animation_data.action.fcurves:
    for t0, t1, st in [(b, b + 0.4, 0.35) for b in STRIKES] + [(T0, T0 + 1.0, 0.3), (HIT, HIT + 2.0, 0.6)]:
        nm = fc.modifiers.new("NOISE")
        nm.scale, nm.strength = 3.0, st
        nm.phase = random.random() * 100
        nm.use_restricted_range = True
        nm.frame_start, nm.frame_end = fr(t0), fr(t1)
        nm.blend_in = nm.blend_out = 2

# ----------------------------------------------------------------------------- compositor glow
try:
    scn.use_nodes = True
    ctree = scn.node_tree
    ctree.nodes.clear()
    rl_ = ctree.nodes.new("CompositorNodeRLayers")
    gl = ctree.nodes.new("CompositorNodeGlare")
    comp = ctree.nodes.new("CompositorNodeComposite")
    try:
        gl.glare_type = "BLOOM"
    except TypeError:
        gl.glare_type = "FOG_GLOW"
    for nm_, val in (("Threshold", 0.8), ("Size", 0.6), ("Strength", 0.7)):
        if nm_ in gl.inputs:
            gl.inputs[nm_].default_value = val
    ctree.links.new(rl_.outputs["Image"], gl.inputs["Image"])
    ctree.links.new(gl.outputs["Image"], comp.inputs["Image"])
except Exception as e:
    print("compositor skipped:", e)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SCENE SAVED", OUT, "frames", F0, F1)
