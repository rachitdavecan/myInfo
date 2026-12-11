"""Story 6 (40 s, frames 1-960; song 150-190 s): Ananda Tandava and the family blessing.

Night on Kailash. Shiva sits in meditation under the stars; a ring of fire ignites behind him. He
rises into the Tandava - the cosmic dance of creation and destruction - lightning splitting the sky,
snow whirling, the fire ring blazing. The dance ends; dawn breaks. Parvati and Ganesha join him and
the divine family blesses the world.

blender -b --python stories/s6_tandava.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import story as T
import env as E, cast as K, characters as C, fx as X
from retarget import lotus, ABHAYA_R

sc = T.setup(frames=960, mist=(20, 200))
S = {"A": (1, 144), "B": (145, 336), "C": (337, 528), "D": (529, 672), "E": (673, 816), "F": (817, 960)}
bg, sky = E.hdri_mix("qwantani_night_puresky", "qwantani_dusk_2_puresky",
                     [(1, 0.0), (S["D"][0] + 40, 0.0), (S["E"][0] + 20, 1.0)], strength=0.5, rot=2.4)
E.set_haze((0.08, 0.1, 0.18), 0.25)
T.key(bg.inputs["Strength"], "default_value", [(1, 0.18), (S["D"][0] + 40, 0.18), (S["E"][0] + 20, 0.7)])

# ---------------- world: Kailash summit plateau
ground = E.terrain(size=420, res=200, height=10, flat_r=14, mat=E.snow_rock(), seed=7,
                   peaks=[(0, 150, 85, 120), (-110, 120, 60, 60), (120, 140, 70, 70), (-60, 220, 70, 80)])
rock_root, rock = E.model("boulder_01", loc=(-9, 8, -0.35), rot=(0, 0, 0.4), snow=0.5, scale=1.8)
SEAT = 0.0
for (x, y, r, s) in [(-5, 4, 0.3, 1.3), (6, 5, 1.2, 1.6), (-7, -4, 2.1, 1.0), (4.5, -6, 0.8, 0.8)]:
    E.model("boulder_01", loc=(x, y, -0.25), rot=(0, 0, r), scale=s, inst=rock)
snow = E.snowfall(count=2000 if T.PREVIEW else 7000, area=(40, 40), z=14, frames=(1, 960), size=0.012, wind=(4, 1.5))
moon = T.light("Moon", "SUN", color=(0.6, 0.7, 1.0), energy=0.5, size=0.02, rot=(math.radians(50), 0, math.radians(20)))
T.key(moon.data, "energy", [(1, 0.25), (S["D"][0] + 40, 0.25), (S["E"][0] + 20, 2.8)])
T.key(moon.data, "color", [(S["D"][0] + 40, (0.6, 0.7, 1.0)), (S["E"][0] + 20, (1.0, 0.78, 0.55))])

# ring of fire behind the dance floor (stage at y = 2.5, facing -Y)
STAGE = Vector((0, 2.5, 0))
ring = X.fire_ring("Prabhamandala", (STAGE.x, STAGE.y + 1.0, 1.75), radius=2.3, frames=(1, 960), strength=3.5)
ring.scale = (0.01, 0.01, 0.01); ring.keyframe_insert("scale", frame=S["A"][0] + 40)
ring.scale = (1, 1, 1); ring.keyframe_insert("scale", frame=S["A"][0] + 90)
ring.scale = (1.15, 1.15, 1.15); ring.keyframe_insert("scale", frame=S["C"][1])
ring.scale = (1.0, 1.0, 1.0); ring.keyframe_insert("scale", frame=S["E"][0])
fl = T.light("RingFire", "POINT", loc=(STAGE.x, STAGE.y + 1.2, 1.8), color=(1.0, 0.5, 0.15), energy=0, size=1.5)
import random
rnd = random.Random(4)
keys = [(1, 0), (S["A"][0] + 40, 0)]
for f in range(S["A"][0] + 50, 961, 4):
    base = 1100 if f < S["D"][1] else 500
    keys.append((f, base * (0.75 + 0.5 * rnd.random())))
T.key(fl.data, "energy", keys)
for k, f in enumerate(range(S["B"][0] + 10, S["C"][1], 37)):
    x = (-1) ** k * (14 + 3 * (k % 4))
    E.lightning(f"Bolt{k}", (x, 40 + 3 * k, 45), (x * 0.4, 25 + k, 0), f, seed=k + 30, strength=50)

# ---------------- cast
shiva = K.shiva(x=0, y=0)
tr = shiva["props"]["trishul"]
K.hold(shiva, tr, "hand_r", loc=(0.0, 0.05, 0.02), rot=(math.pi / 2, 0, 0), grip=0.9)
par = K.parvati(x=-1.5, y=-8)
gan = K.ganesha(x=1.5, y=-8)
halo = X.halo(shiva, "Prabha", color=(1.0, 0.75, 0.4), radius=0.5,
              frames=((1, 0.2), (S["A"][1], 0.3), (S["D"][1], 0.3), (S["F"][1], 0.45)))

# A: meditation on the rock; B-D: Tandava on the stage; E-F: family blessing
lotus(shiva["rig"], STAGE.x, STAGE.y - 0.3, face=(0, -1), frames=list(range(1, S["A"][1] + 1, 12)), floor=SEAT, breath=1.0)
T.act(shiva, "94_05", S["B"][0], S["C"][1], pos=(STAGE.x, STAGE.y - 0.3), face=(0, -1), s0=420, face_from=60)
T.act(shiva, "94_05", S["D"][0], S["D"][1], pos=(STAGE.x, STAGE.y - 0.2), face=(0, -1), s0=1180, speed=0.8, face_from=30)
T.act(shiva, "13_26", S["E"][0], S["F"][1], pos=(STAGE.x, STAGE.y - 1.0), face=(0, -1), s0=60, speed=0.8)
for f, v in ((1, True), (S["B"][0], False)):
    tr.hide_render = v; tr.keyframe_insert("hide_render", frame=f)
T.act(par, "104_02", S["E"][0], S["E"][0] + 70, pos=(-2.2, -6.5), face=(0.25, 1), s0=60, speed=0.9)
T.act(par, "40_10", S["E"][0] + 71, S["F"][1], pos=(-1.4, STAGE.y - 1.6), face=(0.2, -1), s0=60)
T.act(gan, "104_02", S["E"][0], S["E"][0] + 70, pos=(2.2, -6.8), face=(-0.25, 1), s0=70, speed=0.9)
T.act(gan, "13_26", S["E"][0] + 71, S["F"][1], pos=(1.3, STAGE.y - 1.8), face=(-0.2, -1), s0=100, speed=0.8)
T.vis(par, [(S["E"][0], 960)])
T.vis(gan, [(S["E"][0], 960)])

# third eye flickers with the dance; petals of blessing at the end
te = shiva["props"]["third_eye"].data.materials[0].node_tree.nodes["Principled BSDF"]
X._key_socket(te.inputs["Emission Strength"], [(1, 0.0), (S["B"][0], 10.0), (S["C"][0] + 60, 60.0), (S["C"][1], 80.0),
                                              (S["D"][1], 5.0), (S["E"][0], 0.0)])
X.petals("Pushpa", center=(0, -0.5, 7), area=(7, 6), frames=(S["E"][0] + 40, 960), count=500 if T.PREVIEW else 1100)
glow = T.light("Blessing", "POINT", loc=(0, 0.6, 2.2), color=(1.0, 0.8, 0.5), energy=0, size=1.0)
T.key(glow.data, "energy", [(S["E"][0], 0), (S["E"][0] + 60, 300), (960, 400)])

# ---------------- cameras
cam, tgt = E.camera()
H = SEAT + 0.8
E.shot(cam, tgt, *S["A"], (2.5, -12, 2.6), (0, 2.5, 1.8), (0.8, -3.0, 1.0), (0, 2.2, H), lens=30, lens1=40, fstop=2.8)
# B: three angles of the dance
b0, b1 = S["B"]; bm = (b0 + b1) // 2
E.shot(cam, tgt, b0, bm, (0.5, -5.5, 1.1), (0, 2.4, 1.4), (1.5, -5.0, 1.0), (0, 2.4, 1.5), lens=28, fstop=2.8)
T.follow(tgt, shiva, "spine_02", b0, bm, offset=(0, 0, 0.1))
E.shot(cam, tgt, bm + 1, b1, (-3.5, -2.5, 0.6), (0, 2.3, 1.6), (-3.0, -3.2, 0.7), (0, 2.3, 1.5), lens=24, fstop=4)
T.follow(tgt, shiva, "spine_02", bm + 1, b1, offset=(0, 0, 0.1))
# C: orbit around the dancer
c0, c1 = S["C"]
for k, f in enumerate(range(c0, c1 + 1, 24)):
    a = -math.pi / 2 + (f - c0) / (c1 - c0) * math.pi * 1.1
    cam.location = (STAGE.x + 4.2 * math.cos(a), STAGE.y - 0.3 + 4.2 * math.sin(a) - 0.0, 1.5 + 0.4 * math.sin(k))
    cam.keyframe_insert("location", frame=f)
    cam.data.lens = 26; cam.data.keyframe_insert("lens", frame=f)
T.follow(tgt, shiva, "spine_02", c0, c1, offset=(0, 0, 0.15))
E._interp(cam, c0, "BEZIER")
E.shot(cam, tgt, *S["D"], (0.4, -3.0, 1.6), (0, 2.2, 1.6), (0.2, -6.0, 1.9), (0, 2.2, 1.7), lens=35, fstop=2.8)
T.follow(tgt, shiva, "head", *S["D"])
E.shot(cam, tgt, *S["E"], (-0.5, -11, 1.6), (0, -3, 1.1), (0.3, -6.5, 1.5), (0, 1.3, 1.4), lens=30, fstop=4)
E.shot(cam, tgt, *S["F"], (0.0, -4.6, 1.45), (0, STAGE.y - 1.4, 1.45), (0.3, -14, 4.5), (0, STAGE.y, 3.0),
       lens=35, lens1=28, fstop=4)

X.bake_particles()
T.save()
