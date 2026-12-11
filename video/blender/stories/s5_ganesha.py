"""Story 5 (30 s, frames 1-720 local; song 120.0-150.0 s): Shiva and Ganesha yuddh.

Parvati sets her son Ganesha to guard her door on Kailash. Shiva arrives with his ganas and is
refused entry. Ganesha throws back the ganas; Shiva duels him, the third eye blazes, one blow of
the trishul - white flash. Parvati's grief. Shiva gives the boy an elephant's head: Ganesha rises,
reborn, and Shiva blesses him.

blender -b --python stories/s5_ganesha.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import env as E, cast as K, characters as C
from retarget import retarget_bvh

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/s5.blend"
PREVIEW = "--preview" in args
CMU = os.path.join(E.ASSETS, "cmu")
def bvh(c):
    s = c.split("_")[0]
    return os.path.join(CMU, s, c + ".bvh")

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

sc = E.render_setup(samples=8 if PREVIEW else int(os.environ.get("SAMPLES", 28)), res=(640, 360) if PREVIEW else (1280, 720),
                    frame_end=720, mist=(10, 90))
sc.render.motion_blur_position = "START"
E.hdri("snowy_hillside", strength=0.55, rot=0.6)
E.set_haze((0.55, 0.62, 0.75), 0.6)

# ---------------- world
ground = E.terrain(size=360, res=180, height=9, flat_r=16, mat=E.snow_rock(),
                   peaks=[(-60, 140, 70, 70), (40, 170, 80, 95), (120, 110, 60, 55), (-140, 90, 60, 50)])
gate = E.palace_gate(loc=(0, 7.0, 0))
snow = E.snowfall(count=2500 if PREVIEW else 9000, area=(50, 50), z=16, frames=(1, 720))
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 2.2; sun.data.color = (1.0, 0.86, 0.72); sun.data.angle = 0.03
sun.rotation_euler = (math.radians(58), 0, math.radians(-35)); sc.collection.objects.link(sun)
moonfill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
moonfill.data.energy = 900; moonfill.data.size = 8; moonfill.data.color = (0.6, 0.7, 1.0)
moonfill.location = (-8, -10, 7); moonfill.rotation_euler = (math.radians(60), 0, math.radians(-40))
sc.collection.objects.link(moonfill); moonfill.visible_camera = False

# ---------------- cast
shiva = K.shiva(x=0, y=-12)
boy = K.ganesha_boy(x=0, y=3.4)
gan = K.ganesha(x=0, y=40)            # hidden away until the rebirth
par = K.parvati(x=0, y=40)
ganas = [K.gana(i, x=-1.5 + 1.5 * i, y=-15) for i in range(3)]
K.hold(shiva, shiva["props"]["trishul"], "hand_r", loc=(0.0, 0.05, 0.02), rot=(math.pi / 2, 0, 0), grip=0.9)
K.hold(boy, boy["props"]["staff"], "hand_r", loc=(0.0, 0.05, 0.02), rot=(math.pi / 2, 0, 0), grip=0.7)
for g in ganas:
    K.hold(g, g["props"]["spear"], "hand_r", loc=(0, 0.05, 0.02), rot=(math.pi / 2, 0, 0), grip=0.9)

def vis(ch, frames_on):
    """Show a character only inside the given (f0, f1) windows."""
    objs = [ch["body"]] + ch["parts"] + [p for p in ch["props"].values() if hasattr(p, "hide_render")]
    for o in objs:
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for f0, f1 in frames_on:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
            o.hide_render = True; o.keyframe_insert("hide_render", frame=f1 + 1)
        if any(f0 <= 1 for f0, _ in frames_on):
            o.hide_render = False; o.keyframe_insert("hide_render", frame=1)

def act(ch, clip, f0, f1, pos, face, s0=45, speed=1.0, face_from=0):
    retarget_bvh(ch["rig"], bvh(clip), frame_start=f0, src_start=s0, frame_end=f1, pos=pos, face=face,
                 speed=speed, face_from=face_from)

# ---------------- choreography (frame ranges are shots)
S = {"A": (1, 96), "B": (97, 192), "C": (193, 264), "D": (265, 360), "E": (361, 456),
     "F": (457, 504), "G": (505, 528), "H": (529, 600), "I": (601, 648), "J": (649, 720)}
# A: Ganesha on guard at the door
act(boy, "76_04", *S["A"], pos=(0, 3.4), face=(0, -1), s0=5, speed=0.8)
# B: Shiva strides in, ganas behind
act(shiva, "104_02", *S["B"], pos=(0, -11), face=(0, 1), s0=60)
for i, g in enumerate(ganas):
    act(g, "104_02", *S["B"], pos=(-1.6 + 1.6 * i, -13.5 - 0.4 * i), face=(0, 1), s0=52 + 4 * i)
act(boy, "144_07", *S["B"], pos=(0, 3.4), face=(0, -1), s0=200)
# C: the boy bars the way
act(boy, "144_07", *S["C"], pos=(0, 2.6), face=(0, -1), s0=40)
act(shiva, "18_10", *S["C"], pos=(0, -1.2), face=(0, 1), s0=60)
for i, g in enumerate(ganas):
    act(g, "76_04", *S["C"], pos=(-2.2 + 2.2 * i, -3.5), face=(0, 1), s0=5 + 4 * i)
# D: ganas charge; Ganesha throws them back
for i, g in enumerate(ganas):
    act(g, "09_01", S["D"][0], S["D"][0] + 24, pos=(-3 + 3 * i, -5), face=(0.2 * (1 - i), 1), s0=3, speed=1.2)
    act(g, "90_16", S["D"][0] + 25, S["D"][1], pos=(-2.2 + 2.2 * i, 0.2), face=(0, -1), s0=30)
act(boy, "86_01", *S["D"], pos=(0, 2.0), face=(0, -1), s0=60)
act(shiva, "18_10", *S["D"], pos=(0, -4.5), face=(0, 1), s0=200)
# E: the duel
act(shiva, "02_08", *S["E"], pos=(0, -0.6), face=(0, 1), s0=60)
act(boy, "02_09", *S["E"], pos=(0, 1.6), face=(0, -1), s0=60)
for i, g in enumerate(ganas):
    act(g, "113_08", *S["E"], pos=(-3.5 + 3.5 * i, -2.8), face=(0, 1), s0=330, face_from=110)
# F-G: third eye, the blow
act(shiva, "02_07", S["F"][0], S["G"][1], pos=(0, -0.4), face=(0, 1), s0=300)
act(boy, "02_09", S["F"][0], S["G"][1], pos=(0, 1.4), face=(0, -1), s0=150)
# H: Parvati's grief (kneels by the fallen boy - Ganesha lies at the door)
act(gan, "113_08", S["H"][0], S["J"][1], pos=(0.2, 1.6), face=(0, -1), s0=210, face_from=225)
act(par, "23_03", *S["H"], pos=(0.9, 1.2), face=(-1, 0), s0=60)
act(shiva, "40_10", S["H"][0], S["I"][1], pos=(-0.5, -1.8), face=(0, 1), s0=60)
# I-J: elephant head, rebirth, blessing
act(shiva, "13_26", *S["J"], pos=(-0.4, -1.4), face=(0.2, 1), s0=40)
act(par, "40_10", S["I"][0], S["J"][1], pos=(1.6, 1.0), face=(-0.7, -0.5), s0=40)

vis(boy, [(1, S["G"][1])])
vis(gan, [(S["H"][0], 720)])
vis(par, [(S["H"][0], 720)])
for g in ganas:
    vis(g, [(S["B"][0], S["E"][1])])

# third eye: dormant -> blazing in F, flash light
te = shiva["props"]["third_eye"].data.materials[0].node_tree.nodes["Principled BSDF"]
for f, v in ((1, 0.0), (S["F"][0] + 6, 0.0), (S["F"][0] + 20, 60.0), (S["G"][1], 120.0), (S["H"][0], 0.0)):
    te.inputs["Emission Strength"].default_value = v; te.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
# lightning around the duel
for k, f in enumerate((372, 395, 420, 447, 470, 490)):
    x = (-1) ** k * (4 + k)
    E.lightning(f"Bolt{k}", (x, 8 + k, 30), (x * 0.6, 2 + 0.3 * k, 0), f, seed=k)
# white flash at the blow: huge light + world strength
flash = bpy.data.objects.new("Flash", bpy.data.lights.new("Flash", "POINT")); sc.collection.objects.link(flash)
flash.location = (0, 0.6, 1.4); flash.data.shadow_soft_size = 2
for f, e in ((S["G"][0] + 12, 0), (S["G"][0] + 16, 2e6), (S["G"][1], 3e6), (S["G"][1] + 1, 0)):
    flash.data.energy = e; flash.data.keyframe_insert("energy", frame=f)
# rebirth glow: golden light on Ganesha
glow = bpy.data.objects.new("Glow", bpy.data.lights.new("Glow", "POINT")); sc.collection.objects.link(glow)
glow.location = (0.2, 1.2, 1.2); glow.data.color = (1.0, 0.75, 0.3); glow.data.shadow_soft_size = 0.6
for f, e in ((1, 0), (S["I"][0], 0), (S["I"][0] + 20, 220), (S["J"][1], 120)):
    glow.data.energy = e; glow.data.keyframe_insert("energy", frame=f)
# mood: storm sky during the fight, warm at the end
bg = sc.world.node_tree.nodes[sc.world["bg"]]
for f, v in ((1, 0.55), (S["D"][0], 0.35), (S["F"][0], 0.18), (S["H"][0], 0.25), (S["I"][0] + 20, 0.6)):
    bg.inputs["Strength"].default_value = v; bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
for f, v in ((1, 2.2), (S["D"][0], 1.0), (S["F"][0], 0.4), (S["I"][0], 0.6), (S["J"][1], 2.4)):
    sun.data.energy = v; sun.data.keyframe_insert("energy", frame=f)

# ---------------- cameras
cam, tgt = E.camera()
def bone_pos(ch, bone, f):
    sc.frame_set(f)
    r = ch["rig"]
    return tuple(r.matrix_world @ r.pose.bones[bone].head)
E.shot(cam, tgt, *S["A"], (9, -14, 4.5), (0, 4, 2.2), (5, -7, 2.4), (0, 3.6, 1.4), lens=28, lens1=40, fstop=4)
E.shot(cam, tgt, *S["B"], (1.5, -3.5, 0.5), (0, -9, 1.7), (1.2, -4.5, 0.55), (0, -7.5, 1.8), lens=24, fstop=2.2)
E.shot(cam, tgt, *S["C"], (-1.1, -3.6, 2.1), (0, 2.6, 1.2), (-1.0, -3.2, 2.05), (0, 2.6, 1.15), lens=50, fstop=2.0)
E.shot(cam, tgt, *S["D"], (-8, -6, 3.0), (0, 0.5, 1.0), (-7, -3, 2.5), (0, 1.0, 1.0), lens=30, fstop=4)
E.shot(cam, tgt, *S["E"], (5.5, -3.5, 1.2), (0, 0.5, 1.4), (5.0, 3.5, 1.6), (0, 0.5, 1.3), lens=32, fstop=2.8)
sc.frame_set(S["F"][0] + 20)
hp = shiva["rig"].matrix_world @ shiva["rig"].pose.bones["head"].head
E.shot(cam, tgt, *S["F"], (hp.x + 0.9, hp.y + 3.4, hp.z + 0.05), (hp.x, hp.y, hp.z),
       (hp.x + 0.7, hp.y + 2.6, hp.z + 0.05), (hp.x, hp.y, hp.z), lens=55, fstop=2.8)
# keep the face in frame: the aim target follows Shiva's head through the push-in
for f in range(S["F"][0], S["F"][1] + 1, 3):
    tgt.location = bone_pos(shiva, "head", f)
    tgt.keyframe_insert("location", frame=f)
E.shot(cam, tgt, *S["G"], (3.5, 0.5, 1.3), (0, 0.5, 1.2), lens=28, fstop=4)
E.shot(cam, tgt, *S["H"], (2.8, -1.5, 0.8), (0.4, 1.4, 0.6), (2.4, -0.8, 0.7), (0.4, 1.4, 0.55), lens=40, fstop=2.0)
E.shot(cam, tgt, *S["I"], (-1.6, -0.5, 2.6), (0.2, 1.6, 0.4), (-1.2, 0.0, 2.4), (0.2, 1.6, 0.5), lens=35, fstop=2.8)
E.shot(cam, tgt, *S["J"], (0.5, -6.5, 1.0), (0, 1.0, 1.4), (0.3, -8.5, 1.6), (0, 2.0, 1.8), lens=30, fstop=4)
import fx as X
X.bake_particles()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
