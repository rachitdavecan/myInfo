"""Story 2 (30 s, frames 1-720; song 30-60 s): Samudra Manthan - Neelkantha.

Devas and asuras churn the cosmic ocean with Mount Mandara, the serpent Vasuki as the rope. The sea
boils and the Halahala poison rises as a green storm; everyone drops the rope and cowers. Shiva walks
to the shore, gathers the poison into a bowl and drinks it. It stops in his throat, which turns deep
blue - Neelkantha. The storm clears; devas and asuras bow.

blender -b --python stories/s2_neelkantha.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math, random
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import story as T
import env as E, cast as K, characters as C, fx as X
from retarget import ABHAYA_R

sc = T.setup(frames=720, mist=(25, 220))
sc.cycles.volume_step_rate = 4.0
sc.cycles.volume_bounces = 0
bg = E.hdri("kloofendal_48d_partly_cloudy_puresky", strength=0.6, rot=1.2)
E.set_haze((0.45, 0.5, 0.52), 0.35)

S = {"A": (1, 60), "A2": (61, 108), "B": (109, 216), "C": (217, 324), "D": (325, 468), "E": (469, 600), "F": (601, 720)}

# ---------------- world: rocky shore (y < 4) falling into the ocean; Mandara at sea
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=120, size=1)
shore = bpy.context.active_object; shore.name = "Shore"
shore.scale = (160, 90, 1); bpy.ops.object.transform_apply(scale=True)
shore.location = (0, -36, 0)
from mathutils import noise
for v in shore.data.vertices:
    wy = v.co.y - 36
    k = max(0.0, min(1.0, (wy - 1.0) / 5.0))
    v.co.z = -1.6 * k * k + noise.fractal(Vector((v.co.x * 0.08, v.co.y * 0.08, 0)), 0.6, 2.0, 5) * 0.25 \
        + max(0, -wy - 20) * 0.12
for p in shore.data.polygons:
    p.use_smooth = True
shore.data.materials.append(E.pbr("ShoreRock", "aerial_rocks_02", 0.09, tint=(0.62, 0.6, 0.58)))
sd = shore.modifiers.new("S", "SUBSURF"); sd.levels = 0; sd.render_levels = 1
sea, sea_m = X.ocean("Ocean", size=400, res=10 if T.PREVIEW else 14, scale=4.0, frames=(1, 720), wave=1.6, choppy=1.4)
sea.location = (0, 150, -0.35)
# Mandara: a craggy rock spire standing in the sea
mandara = C.prim("ico", "Mandara", subdivisions=5, radius=1.0, location=(0, 46, 2))
mandara.scale = (6.5, 6.5, 15)
md = mandara.modifiers.new("crag", "DISPLACE"); tx = bpy.data.textures.new("crag", "VORONOI")
tx.noise_scale = 0.45; md.texture = tx; md.strength = 1.6; md.texture_coords = "OBJECT"
md2 = mandara.modifiers.new("crag2", "DISPLACE"); tx2 = bpy.data.textures.new("crag2", "CLOUDS")
tx2.noise_scale = 0.18; tx2.noise_depth = 4; md2.texture = tx2; md2.strength = 0.5; md2.texture_coords = "OBJECT"
mandara.data.materials.append(E.pbr("MandaraRock", "rock_face_03", 0.15, tint=(0.55, 0.5, 0.45)))
for p_ in mandara.data.polygons:
    p_.use_smooth = True
for k, (x, y, r, s) in enumerate([(-14, 6, 0.4, 2.0), (16, 5, 1.1, 2.4), (-22, -4, 2.0, 1.6), (24, -8, 0.7, 1.8)]):
    E.model("boulder_01", loc=(x, y, -0.6), rot=(0, 0, r), scale=s)
# Mandara turns as it is churned
mandara.rotation_euler = (0, 0, 0); mandara.keyframe_insert("rotation_euler", frame=1)
mandara.rotation_euler = (0, 0, math.radians(160)); mandara.keyframe_insert("rotation_euler", frame=S["B"][0] + 40)
mandara.rotation_euler = (0, 0, math.radians(170)); mandara.keyframe_insert("rotation_euler", frame=720)

# Vasuki: one huge serpent from the devas (left) around Mandara to the asuras (right)
def vasuki():
    pts = [(-9.5, -1.6, 1.05), (-7.0, 1.8, 1.1), (-5.6, 3.6, 1.15), (-4.0, 12, 2.0), (-6.5, 30, 3.0)]
    cx, cy = 0, 46
    for i in range(25):
        a = math.pi + i / 24 * 4 * math.pi
        pts.append((cx + 7.5 * math.cos(a), cy + 7.5 * math.sin(a), 3.5 + i * 0.28))
    pts += [(6.5, 30, 3.0), (4.0, 12, 2.0), (5.6, 3.6, 1.15), (7.0, 1.8, 1.1), (9.5, -1.6, 1.05), (11, -3.5, 0.3)]
    cu = bpy.data.curves.new("Vasuki", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.bevel_depth = 0.22; cu.bevel_resolution = 4; cu.resolution_u = 12
    o = bpy.data.objects.new("VasukiRope", cu); sc.collection.objects.link(o)
    m = bpy.data.materials.new("VasukiSkin"); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; pb = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9
    l.new(tc.outputs["Object"], vo.inputs["Vector"])
    rp = n.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.01, 0.03, 0.02, 1)
    rp.color_ramp.elements[1].color = (0.12, 0.22, 0.06, 1); rp.color_ramp.elements[1].position = 0.6
    l.new(vo.outputs["Distance"], rp.inputs["Fac"]); l.new(rp.outputs["Color"], pb.inputs["Base Color"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    l.new(vo.outputs["Distance"], bp.inputs["Height"]); l.new(bp.outputs[0], pb.inputs["Normal"])
    pb.inputs["Roughness"].default_value = 0.3; pb.inputs["Coat Weight"].default_value = 0.4
    o.data.materials.append(m)
    hood = C.snake("VasukiHead", turns=0.2, radius=0.6, thick=0.22, head_lift=0.8)
    hood.location = (-11, -3.2, 0.3); hood.rotation_euler = (0, 0, math.radians(200))
    return o
rope = vasuki()

sun = T.light("Sun", "SUN", color=(1.0, 0.9, 0.78), energy=0.4, size=0.03, rot=(math.radians(50), 0, math.radians(150)))
T.key(sun.data, "energy", [(1, 0.4), (S["B"][0], 0.15), (S["F"][0], 0.15), (S["F"][0] + 60, 3.5)])
T.key(bg.inputs["Strength"], "default_value", [(1, 0.45), (S["B"][0], 0.12), (S["F"][0], 0.12), (S["F"][0] + 70, 1.0)])

# ---------------- cast
shiva = K.shiva(x=0, y=-12, with_trishul=False)
devas = [K.deva(i, x=-6 - 1.2 * i, y=2.6 - 1.6 * i) for i in range(3)]
asuras = [K.asura(i, x=6 + 1.2 * i, y=2.6 - 1.6 * i) for i in range(3)]
bowl = K.bowl("Kapala")
K.hold(shiva, bowl, "hand_r", loc=(0.0, 0.1, 0.05), rot=(math.pi / 2, 0, 0), grip=0.0)
halo = X.halo(shiva, "Prabha", color=(0.45, 0.65, 1.0), radius=0.5,
              frames=((1, 0.0), (S["C"][0], 0.0), (S["C"][0] + 60, 0.25), (S["E"][0], 0.3), (S["F"][1], 0.4)))

# churning (A, A2): lean back on the rope; pull poses along the rope line, facing Mandara
for i, d in enumerate(devas):
    p = (-5.9 - 1.2 * i, 2.8 - 1.7 * i)
    T.act(d, "19_04", 1, S["A2"][1], pos=p, face=(0.35, 0.94), s0=8 + 3 * i, speed=0.62)
for i, a in enumerate(asuras):
    p = (5.9 + 1.2 * i, 2.8 - 1.7 * i)
    T.act(a, "19_04", 1, S["A2"][1], pos=p, face=(-0.35, 0.94), s0=6 + 4 * i, speed=0.62)
# B: drop the rope and cower
for i, ch in enumerate(devas + asuras):
    side = -1 if i < 3 else 1
    j = i % 3
    T.act(ch, "142_16", S["B"][0], S["B"][1], pos=(side * (5.5 + 1.3 * j), 1.5 - 1.6 * j), face=(-side * 0.3, -1),
          s0=30 + 9 * j)
# F: bow to Neelkantha, gathered on the shore around him
for i, ch in enumerate(devas + asuras):
    side = -1 if i < 3 else 1
    j = i % 3
    x, y = side * (2.0 + 1.3 * j), -1.0 - 1.1 * j
    T.act(ch, "111_02", S["F"][0], S["F"][1], pos=(x, y), face=(-x, -3.2 - y), s0=15 + 5 * j, speed=0.8)
for ch in devas + asuras:
    T.vis(ch, [(1, S["B"][1]), (S["F"][0], 720)])

# Shiva: walks to the shore (C), drinks (D), stands with throat glowing (E), blesses (F)
T.act(shiva, "104_02", S["C"][0], S["C"][1], pos=(0.2, -10.5), face=(0, 1), s0=60)
T.act(shiva, "13_09", S["D"][0], S["E"][1], pos=(0, -3.2), face=(0, 1), s0=40, speed=0.9)
T.act(shiva, "13_26", S["F"][0], S["F"][1], pos=(0, -3.2), face=(0, 1), s0=40)
T.vis(shiva, [(S["C"][0], 720)])
for f, v in ((1, False), (S["E"][0] + 40, True)):
    bowl.hide_render = v; bowl.keyframe_insert("hide_render", frame=f)

# Halahala: rises from the sea (B), hangs (C), funnels into the bowl (D), gone (E)
cloud, cm = X.poison("Halahala", (0, 26, 3), radius=9,
                     frames=[(1, 0.0), (S["B"][0], 0.0), (S["B"][0] + 60, 1.0), (S["D"][0] + 40, 1.0),
                             (S["D"][0] + 90, 0.6), (S["D"][0] + 110, 0.0)], density=0.35)
hand = T.bone_pos(shiva, "hand_r", S["D"][0] + 100)
for f, loc, s in ((S["B"][0], (0, 26, -3), 0.3), (S["B"][0] + 60, (0, 24, 5), 1.0), (S["D"][0] + 30, (0, 18, 5), 1.0),
                  (S["D"][0] + 100, (hand.x, hand.y + 0.2, hand.z + 0.1), 0.03)):
    cloud.location = loc; cloud.keyframe_insert("location", frame=f)
    cloud.scale = (1.8 * s, 1.8 * s, 0.75 * s); cloud.keyframe_insert("scale", frame=f)
glowp = T.light("PoisonGlow", "POINT", loc=(0, 22, 6), color=(0.25, 1.0, 0.3), energy=0, size=4)
T.key(glowp.data, "energy", [(S["B"][0], 0), (S["B"][0] + 60, 2.5e4), (S["D"][0] + 40, 2.5e4), (S["D"][0] + 110, 0)])
glowp.parent = cloud; glowp.location = (0, 0, 0); glowp.visible_glossy = False
# green poison in the bowl while it is being drunk
liquid = C.prim("sphere", "PoisonInBowl", segments=16, ring_count=8, radius=0.06)
liquid.scale = (1, 1, 0.35)
liquid.data.materials.append(C.mat("PoisonLiquid", (0.1, 0.9, 0.2), 0.1, emit=(0.2, 1.0, 0.25), emit_str=8))
liquid.parent = bowl; liquid.location = (0, 0, -0.012)
for f, v in ((1, True), (S["D"][0] + 80, False), (S["E"][0] + 20, True)):
    liquid.hide_render = v; liquid.keyframe_insert("hide_render", frame=f)
for k, f in enumerate((S["B"][0] + 20, S["B"][0] + 48, S["B"][0] + 77, S["C"][0] + 30, S["D"][0] + 10)):
    x = (-1) ** k * (8 + 3 * k)
    E.lightning(f"Bolt{k}", (x, 40 + 4 * k, 45), (x * 0.4, 28 + k, 0), f, seed=k + 10)

# Neelkantha: the throat turns deep blue and glows
neck = X.skin_glow(shiva, "Neelkantha", ["neck_01"], (0.05, 0.3, 1.0),
                   [(1, 0.0), (S["E"][0] + 5, 0.0), (S["E"][0] + 50, 3.0), (S["F"][0], 1.5), (720, 1.0)], thresh=0.22)
for f, v in ((1, True), (S["E"][0], False)):
    neck.hide_render = v; neck.keyframe_insert("hide_render", frame=f)
# the abandoned rope: gone once the poison rises
for o in (rope, bpy.data.objects["VasukiHead"]):
    for f, v in ((1, False), (S["C"][0], True)):
        o.hide_render = v; o.keyframe_insert("hide_render", frame=f)

# ---------------- cameras
cam, tgt = E.camera()
E.shot(cam, tgt, *S["A"], (-26, -16, 9), (0, 30, 6), (-18, -12, 6), (0, 30, 5), lens=24, fstop=8)
E.shot(cam, tgt, *S["A2"], (-3.0, -3.5, 1.3), (-7.2, 1.2, 1.2), (-3.4, -3.0, 1.2), (-7.4, 0.8, 1.2), lens=32, fstop=2.8)
E.shot(cam, tgt, *S["B"], (2.0, -9.0, 1.4), (0, 20, 5), (1.0, -7.0, 1.3), (0, 22, 7), lens=24, fstop=4)
E.shot(cam, tgt, *S["C"], (-2.4, -12.5, 1.9), (0, -9, 1.5), (-1.3, -8.8, 1.8), (0, 10, 4), lens=28, fstop=4)
E.shot(cam, tgt, *S["D"], (4.2, -1.6, 1.7), (0, -3.0, 1.5), (3.4, -2.0, 1.75), (0, -3.1, 1.55), lens=35, fstop=2.4)
hd = T.bone_pos(shiva, "neck_01", S["E"][0] + 50)
E.shot(cam, tgt, *S["E"], (hd.x + 0.4, hd.y + 1.6, hd.z + 0.15), (hd.x, hd.y, hd.z + 0.05),
       (hd.x + 0.25, hd.y + 1.1, hd.z + 0.1), (hd.x, hd.y, hd.z + 0.08), lens=55, fstop=2.0)
T.follow(tgt, shiva, "neck_01", *S["E"], offset=(0, 0, 0.06))
E.shot(cam, tgt, *S["F"], (6.5, -9.0, 1.6), (0, -2.6, 1.3), (9.0, -12.0, 3.4), (-1, 0, 2.0), lens=30, fstop=4)

X.bake_particles()
T.save()
