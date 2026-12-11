"""Story 1 (30 s, frames 1-720; song 0-30 s): Dawn on Kailash.

Mahadev sits in deep meditation on the summit as the sun rises. Parvati climbs to him with a puja
thali, kneels and offers it; flower petals drift down from the sky. Shiva's third eye glows softly,
he raises his hand in blessing, and Parvati bows as the camera rises to reveal Kailash in gold.

blender -b --python stories/s1_kailash.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import story as T
import env as E, cast as K, characters as C, fx as X
from retarget import lotus, ABHAYA_R

sc = T.setup(frames=720, mist=(30, 260))
E.hdri("qwantani_dusk_2_puresky", strength=0.5, rot=2.4)
E.set_haze((0.85, 0.74, 0.68), 0.3)

# ---------------- world: summit plateau, Kailash behind (+Y)
ground = E.terrain(size=420, res=200, height=10, flat_r=14, mat=E.snow_rock(), seed=7,
                   peaks=[(0, 150, 85, 120), (-110, 120, 60, 60), (120, 140, 70, 70), (-60, 220, 70, 80)])
rock_root, rock = E.model("boulder_01", loc=(0, 0.1, -0.35), rot=(0, 0, 0.4), snow=0.5)
rock_root.scale = (1.5, 1.25, 0.75)
bpy.context.view_layer.update()
hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), (0, 0.05, 10), (0, 0, -1))
SEAT = hit[1].z if hit[0] else 0.45
for k, (x, y, r, s) in enumerate([(-4, 3, 0.3, 1.2), (5, 4, 1.2, 1.5), (-6, -3, 2.1, 0.9), (3.5, -5, 0.8, 0.7)]):
    E.model("boulder_01", loc=(x, y, -0.25), rot=(0, 0, r), scale=s, snow=0.5, inst=rock)
snow = E.snowfall(count=1200 if T.PREVIEW else 4000, area=(40, 40), z=14, frames=(1, 720), size=0.01)
sun = T.light("Sun", "SUN", color=(1.0, 0.72, 0.45), energy=0.6, size=0.02,
              rot=(math.radians(80), 0, math.radians(200)))

# ---------------- cast
shiva = K.shiva(x=0, y=0)
par = K.parvati(x=0, y=-9)
tr = shiva["props"]["trishul"]
tr.location = (1.05, 0.35, -0.25); tr.rotation_euler = (0.05, 0.08, 0)   # planted upright in the snow
thali = K.thali("Thali")
K.hold(par, thali, "hand_r", loc=(0.0, 0.1, 0.06), rot=(math.pi / 2, 0, 0), grip=0.0)
ground_thali = K.thali("ThaliGround"); ground_thali.location = (0.05, -0.95, SEAT * 0 + 0.02)
halo = X.halo(shiva, "Prabha", color=(1.0, 0.72, 0.32), radius=0.55,
              frames=((1, 0.0), (130, 0.0), (220, 0.35), (470, 0.35), (520, 0.6), (720, 0.5)))

S = {"A": (1, 120), "B": (121, 228), "C": (229, 336), "D": (337, 456), "E": (457, 576), "F": (577, 720)}

# Shiva: lotus all through, breathing; raises abhaya hand in E
fr = list(range(1, S["E"][0] + 20, 12))
lotus(shiva["rig"], 0, 0, face=(0, -1), frames=fr, floor=SEAT, breath=1.0)
fr2 = list(range(S["E"][0] + 44, 721, 12))
lotus(shiva["rig"], 0, 0, face=(0, -1), frames=fr2, floor=SEAT, breath=1.0, overrides=ABHAYA_R)

# Parvati: climbs up (C), kneels + offers (D), bows (F)
T.act(par, "104_02", S["C"][0], S["C"][1], pos=(0.2, -8.0), face=(0, 1), s0=60, speed=0.85)
T.act(par, "23_03", S["D"][0], S["D"][1], pos=(0.1, -2.4), face=(0, 1), s0=55)
T.act(par, "111_02", S["F"][0], S["F"][1], pos=(0.3, -2.3), face=(0, 1), s0=20, speed=0.8)
T.vis(par, [(S["C"][0], 720)])
for f, v in ((1, True), (S["D"][0] + 40, False)):
    ground_thali.hide_render = v; ground_thali.keyframe_insert("hide_render", frame=f)
for f, v in ((1, False), (S["D"][0] + 40, True)):
    thali.hide_render = v; thali.keyframe_insert("hide_render", frame=f)

# petals from the sky after the offering
X.petals("Pushpa", center=(0, -0.5, 7), area=(6, 6), frames=(S["D"][0] + 30, S["F"][1]), count=450 if T.PREVIEW else 900)

# third eye + crescent glow softly in E
te = shiva["props"]["third_eye"].data.materials[0].node_tree.nodes["Principled BSDF"]
X._key_socket(te.inputs["Emission Strength"], [(1, 0.0), (S["E"][0] + 10, 0.0), (S["E"][0] + 40, 25.0), (S["F"][0] + 30, 8.0)])

# sunrise: sun climbs and warms
bg = sc.world.node_tree.nodes[sc.world["bg"]]
X._key_socket(bg.inputs["Strength"], [(1, 0.35), (S["C"][0], 0.55), (S["F"][1], 0.9)])
for f, e, el in ((1, 0.4, 88), (S["C"][0], 1.6, 80), (S["F"][1], 3.2, 68)):
    sun.data.energy = e; sun.data.keyframe_insert("energy", frame=f)
    sun.rotation_euler = (math.radians(el), 0, math.radians(200)); sun.keyframe_insert("rotation_euler", frame=f)
glow = T.light("Glow", "POINT", loc=(0, -0.6, SEAT + 1.3), color=(1.0, 0.75, 0.4), energy=0, size=0.8)
T.key(glow.data, "energy", [(1, 0), (S["B"][0], 30), (S["E"][0] + 30, 160), (S["F"][1], 90)])

# ---------------- cameras
cam, tgt = E.camera()
H = SEAT + 0.75
E.shot(cam, tgt, *S["A"], (40, -70, 26), (0, 30, 18), (8, -16, 3.2), (0, 0, H), lens=24, lens1=32, fstop=8)
E.shot(cam, tgt, *S["B"], (-3.2, -2.6, H + 0.4), (0, 0, H), (-1.2, -3.6, H + 0.2), (0, 0, H + 0.1), lens=40, fstop=2.2)
E.shot(cam, tgt, *S["C"], (3.2, -6.5, 1.2), (0.2, -6.5, 1.3), (2.8, -2.8, 1.25), (0.2, -3.0, 1.2), lens=35, fstop=2.4)
T.follow(tgt, par, "spine_03", *S["C"], offset=(0, 0, 0.1))
E.shot(cam, tgt, *S["D"], (-2.4, -3.6, 0.9), (0, -1.0, 0.9), (-1.9, -3.1, 1.0), (0, -0.9, 0.95), lens=40, fstop=2.0)
hd = T.bone_pos(shiva, "head", S["E"][0] + 30)
E.shot(cam, tgt, *S["E"], (hd.x + 0.25, hd.y - 2.4, hd.z + 0.05), (hd.x, hd.y, hd.z - 0.05),
       (hd.x + 0.15, hd.y - 1.7, hd.z + 0.02), (hd.x, hd.y, hd.z - 0.08), lens=60, fstop=2.2)
E.shot(cam, tgt, *S["F"], (1.6, -5.5, 1.4), (0, 0, 1.0), (6, -26, 14), (0, 40, 30), lens=35, lens1=24, fstop=5.6)

X.bake_particles()
T.save()
