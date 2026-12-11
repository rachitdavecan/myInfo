"""Story 4 (30 s, frames 1-720; song 90-120 s): Kamadeva Dahan.

Shiva sits in deep samadhi in a snowbound Himalayan glade. Kamadeva, god of love, and his wife Rati
creep up behind a rock; out of season, flowers bloom around them. Kama draws his sugarcane bow and
looses a flower arrow into Shiva's heart. Shiva's third eye opens - a beam of fire - and Kama is
burned to ash. Rati weeps over the ashes; Shiva, calm again, raises his hand: love will live on,
bodiless (Ananga). Pink light rises from the ashes into the sky.

blender -b --python stories/s4_kamadahan.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import story as T
import env as E, cast as K, characters as C, fx as X
from retarget import lotus, ABHAYA_R

sc = T.setup(frames=720, mist=(14, 160))
bg = E.hdri("snowy_hillside", strength=0.45, rot=2.2)
E.set_haze((0.6, 0.66, 0.8), 0.4)

S = {"A": (1, 96), "B": (97, 216), "C": (217, 300), "D": (301, 396), "E": (397, 540), "F": (541, 720)}

# ---------------- world
ground = E.terrain(size=360, res=180, height=9, flat_r=15, mat=E.snow_rock(), seed=5,
                   peaks=[(-50, 120, 70, 70), (60, 150, 80, 90)])
rock_root, rock = E.model("boulder_01", loc=(0, 0.1, -0.35), rot=(0, 0, 0.4), snow=0.5)
rock_root.scale = (1.5, 1.25, 0.75)
bpy.context.view_layer.update()
hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), (0, 0.05, 10), (0, 0, -1))
SEAT = hit[1].z if hit[0] else 0.45
KAMA = Vector((4.6, -6.4, 0)); RATI = Vector((5.7, -7.2, 0))
E.model("boulder_01", loc=(5.9, -5.2, -0.3), rot=(0, 0, 2.2), scale=1.4, inst=rock)   # Kama's cover
for (x, y, r, s) in [(-4, 3, 0.3, 1.2), (5, 4, 1.2, 1.5), (-6, -3, 2.1, 0.9), (-2.5, -7, 0.8, 0.8)]:
    E.model("boulder_01", loc=(x, y, -0.25), rot=(0, 0, r), scale=s, inst=rock)
snow = E.snowfall(count=1000 if T.PREVIEW else 3000, area=(40, 40), z=14, frames=(1, 720), size=0.01)
moon = T.light("Moon", "SUN", color=(0.75, 0.82, 1.0), energy=1.2, size=0.02, rot=(math.radians(55), 0, math.radians(30)))

# untimely spring: flowers bloom in the glade when Kama arrives
bed = C.prim("cyl", "FlowerBed", vertices=48, radius=8, depth=0.01, location=(2, -3, 0.0))
bpy.ops.object.transform_apply(location=False, scale=True)
ps = bed.modifiers.new("Bloom", "PARTICLE_SYSTEM").particle_system
st = ps.settings; st.type = "HAIR"; st.count = 900 if T.PREVIEW else 2500; st.hair_length = 1.0
st.render_type = "COLLECTION"; st.use_advanced_hair = True; st.use_rotations = True; st.rotation_mode = "GLOB_Z"
st.phase_factor_random = 2.0; st.particle_size = 1.0; st.size_random = 0.5; st.use_collection_pick_random = True
fcol = bpy.data.collections.new("Flowers"); sc.collection.children.link(fcol)
for k, c in enumerate(((1.0, 0.3, 0.55), (1.0, 0.75, 0.1), (0.95, 0.95, 1.0), (0.85, 0.15, 0.35))):
    head = C.prim("ico", f"Flower{k}", subdivisions=2, radius=0.035, location=(0, 0, 0.09))
    head.scale = (1, 1, 0.5)
    head.data.materials.append(C.mat(f"FlowerM{k}", c, 0.5, sss=0.3))
    stem = C.prim("cyl", f"Stem{k}", vertices=5, radius=0.004, depth=0.09, location=(0, 0, 0.045))
    stem.data.materials.append(C.mat("Stem", (0.1, 0.35, 0.05), 0.6))
    fl = C.join([head, stem], f"FlowerObj{k}")
    for c0 in fl.users_collection:
        c0.objects.unlink(fl)
    fcol.objects.link(fl)
st.instance_collection = fcol
bed.show_instancer_for_render = False
lc = bpy.context.view_layer.layer_collection.children.get(fcol.name)
if lc:
    lc.exclude = True
st.particle_size = 0.01; st.keyframe_insert("particle_size", frame=S["B"][0])
st.particle_size = 1.0; st.keyframe_insert("particle_size", frame=S["B"][0] + 60)

# ---------------- cast
shiva = K.shiva(x=0, y=0)
tr = shiva["props"]["trishul"]; tr.location = (1.05, 0.35, -0.25); tr.rotation_euler = (0.05, 0.08, 0)
kama = K.kamadeva(x=KAMA.x, y=KAMA.y)
rati = K.rati(x=RATI.x, y=RATI.y)
bow, arrow = kama["props"]["bow"], kama["props"]["arrow"]
K.hold(kama, bow, "hand_l", loc=(0.0, 0.07, 0.02), rot=(0, 0, 0), grip=0.65)
K.hold(kama, arrow, "hand_r", loc=(0.0, 0.07, 0.02), rot=(math.pi / 2, 0, 0), grip=0.1)
halo = X.halo(shiva, "Prabha", color=(1.0, 0.75, 0.4), radius=0.55,
              frames=((1, 0.25), (S["D"][0], 0.25), (S["D"][0] + 30, 0.55), (S["F"][0], 0.5), (S["F"][0] + 60, 0.3)))
hm = halo.data.materials[0]
X._key_socket(hm.node_tree.nodes[hm["em"]].inputs["Color"],
              [(1, (1.0, 0.75, 0.4, 1)), (S["D"][0], (1.0, 0.75, 0.4, 1)), (S["D"][0] + 30, (1.0, 0.2, 0.03, 1)),
               (S["F"][0], (1.0, 0.25, 0.05, 1)), (S["F"][0] + 60, (1.0, 0.75, 0.4, 1))])

FACE_SHIVA = (-KAMA.x, -KAMA.y)
fr = list(range(1, S["F"][0] + 40, 12))
lotus(shiva["rig"], 0, 0, face=(0, -1), frames=fr, floor=SEAT, breath=1.0)
lotus(shiva["rig"], 0, 0, face=(0, -1), frames=list(range(S["F"][0] + 64, 721, 12)), floor=SEAT, breath=1.0,
      overrides=ABHAYA_R)

# Kama: creeps in (B start), draws and looses (B), burns and falls (E)
T.act(kama, "79_86", S["B"][0], S["C"][0] + 30, pos=(KAMA.x, KAMA.y), face=FACE_SHIVA, s0=20, speed=0.8)
T.act(kama, "40_10", S["C"][0] + 31, S["E"][0] + 8, pos=(KAMA.x, KAMA.y), face=FACE_SHIVA, s0=200)
T.act(kama, "90_16", S["E"][0] + 9, S["E"][0] + 90, pos=(KAMA.x, KAMA.y), face=FACE_SHIVA, s0=55, speed=0.8)
T.vis(kama, [(S["B"][0], S["E"][0] + 92)])
for f, v in ((1, False), (S["C"][0] + 2, True)):
    arrow.hide_render = v; arrow.keyframe_insert("hide_render", frame=f)
X.burn(kama, S["E"][0] + 14, S["E"][0] + 90, count=2500 if T.PREVIEW else 7000)
ash = X.ash_pile("KamaAsh", (KAMA.x - 0.6, KAMA.y + 0.7, 0.0), S["E"][0] + 84)

# Rati: beside him (B-E), then weeps over the ashes (F)
T.act(rati, "40_10", S["B"][0], S["E"][1], pos=(RATI.x, RATI.y), face=FACE_SHIVA, s0=500)
T.act(rati, "22_03", S["F"][0], S["F"][1], pos=(KAMA.x - 0.3, KAMA.y - 0.4), face=(-0.6, 1), s0=30, speed=0.6)
T.vis(rati, [(S["B"][0], 720)])

# the flower arrow in flight: hand -> Shiva's heart, pink streak and burst
start = T.bone_pos(kama, "hand_r", S["C"][0])
heart = T.bone_pos(shiva, "spine_03", S["C"][0] + 30)
fly = K.flower_arrow("ArrowFlight")
fly.rotation_mode = "QUATERNION"; fly.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((heart - start).normalized())
for f, p in ((S["C"][0], start), (S["C"][0] + 30, heart - (heart - start).normalized() * 0.55)):
    fly.location = p; fly.keyframe_insert("location", frame=f)
X._linear(fly)
for f, v in ((1, True), (S["C"][0], False), (S["C"][0] + 34, True)):
    fly.hide_render = v; fly.keyframe_insert("hide_render", frame=f)
trail = T.light("ArrowGlow", "POINT", color=(1.0, 0.35, 0.6), energy=0, size=0.1)
trail.parent = fly
T.key(trail.data, "energy", [(S["C"][0] - 1, 0), (S["C"][0], 300), (S["C"][0] + 30, 300), (S["C"][0] + 31, 6000),
                             (S["C"][0] + 44, 0)])

# third eye: dormant -> blazing (D-E) -> closes (F)
te = shiva["props"]["third_eye"].data.materials[0].node_tree.nodes["Principled BSDF"]
X._key_socket(te.inputs["Emission Strength"], [(1, 0.0), (S["D"][0] + 10, 0.0), (S["D"][0] + 40, 120.0),
                                              (S["E"][1], 120.0), (S["F"][0] + 40, 0.0)])
eye = T.bone_pos(shiva, "head", S["E"][0])
eye = Vector((eye.x, eye.y - 0.11, eye.z + 0.08))
target = T.bone_pos(kama, "spine_03", S["E"][0] + 12)
X.beam("Agni", eye, target, [(S["E"][0] - 1, 0.0), (S["E"][0] + 8, 1.0), (S["E"][0] + 70, 1.0), (S["E"][0] + 90, 0.0)],
       radius=0.04, strength=60)

# Ananga: pink light rising from the ashes into the sky
spirit = X.spray("Ananga", (KAMA.x - 0.6, KAMA.y + 0.7, 0.2), frames=(S["F"][0] + 50, S["F"][1]),
                 count=600 if T.PREVIEW else 1500, speed=0.4, size=0.012)
sp = spirit.particle_systems[0].settings
sp.effector_weights.gravity = -0.25; sp.lifetime = 120; sp.brownian_factor = 0.3
dm = sp.instance_object.data.materials[0].node_tree.nodes["Principled BSDF"]
dm.inputs["Emission Color"].default_value = (1.0, 0.35, 0.6, 1); dm.inputs["Emission Strength"].default_value = 12
dm.inputs["Base Color"].default_value = (1.0, 0.4, 0.6, 1)
pg = T.light("AnangaGlow", "POINT", loc=(KAMA.x - 0.6, KAMA.y + 0.7, 0.6), color=(1.0, 0.4, 0.65), energy=0, size=0.5)
T.key(pg.data, "energy", [(S["F"][0] + 40, 0), (S["F"][0] + 90, 400), (720, 250)])
T.key(bg.inputs["Strength"], "default_value", [(1, 0.45), (S["D"][0], 0.3), (S["E"][1], 0.25), (720, 0.5)])

# ---------------- cameras
cam, tgt = E.camera()
H = SEAT + 0.8
E.shot(cam, tgt, *S["A"], (-1.5, -8.5, 1.6), (0, 0, H), (-0.8, -4.6, 1.3), (0, 0, H), lens=35, lens1=45, fstop=2.8)
E.shot(cam, tgt, *S["B"], (KAMA.x + 2.2, KAMA.y - 2.6, 1.9), (0, 0, H - 0.1), (KAMA.x + 1.6, KAMA.y - 2.0, 1.8),
       (0, 0, H - 0.1), lens=35, fstop=4)
mid = (start + heart) / 2
E.shot(cam, tgt, *S["C"], (-1.3, 1.9, H + 0.35), (start.x, start.y, start.z),
       (-1.1, 1.5, H + 0.3), (mid.x * 0.4, mid.y * 0.4, H - 0.2), lens=35, fstop=4)
hd = T.bone_pos(shiva, "head", S["D"][0] + 30)
E.shot(cam, tgt, *S["D"], (hd.x + 0.12, hd.y - 2.2, hd.z + 0.05), (hd.x, hd.y, hd.z + 0.05),
       (hd.x + 0.06, hd.y - 1.2, hd.z + 0.04), (hd.x, hd.y, hd.z + 0.06), lens=60, fstop=2.0)
E.shot(cam, tgt, *S["E"], (-3.5, -6.5, 2.2), (2.2, -3.2, 1.0), (-2.8, -7.5, 2.0), (3.4, -5.0, 0.8), lens=26, fstop=5.6)
E.shot(cam, tgt, *S["F"], (KAMA.x - 2.6, KAMA.y - 2.2, 0.9), (KAMA.x - 0.5, KAMA.y + 0.4, 0.5),
       (KAMA.x - 4.5, KAMA.y - 4.5, 2.6), (KAMA.x - 1.5, KAMA.y + 2.5, 2.0), lens=32, lens1=26, fstop=2.8)

X.bake_particles()
T.save()
