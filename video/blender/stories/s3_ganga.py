"""Story 3 (30 s, frames 1-720; song 60-90 s): Gangavatarana - the descent of Ganga.

King Bhagiratha kneels in penance on a parched land. The heavens split and the celestial Ganga
thunders down - a force that would shatter the earth. Shiva stands on the peak, arms wide, and takes
her full weight in his matted locks; the torrent is tamed. He releases her as a gentle river that
winds down the mountain, across the dry plain, past Bhagiratha, who bows in joy as the land greens.

blender -b --python stories/s3_ganga.py -- OUT.blend [--preview]
"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import story as T
import env as E, cast as K, characters as C, fx as X

sc = T.setup(frames=720, mist=(30, 300))
bg = E.hdri("qwantani_dusk_2_puresky", strength=0.7, rot=4.0)
E.set_haze((0.85, 0.66, 0.5), 0.35)

S = {"A": (1, 108), "B": (109, 216), "C": (217, 324), "D": (325, 444), "E": (445, 588), "F": (589, 720)}

# ---------------- world: dry plain rising to Shiva's peak at +Y
PEAK = (0, 34)
dry = E.pbr("DryEarth", "aerial_rocks_02", 0.08, tint=(0.78, 0.62, 0.45))
ground = E.terrain(size=420, res=220, height=7, flat_r=18, mat=dry, seed=11,
                   peaks=[(PEAK[0], PEAK[1], 26, 16), (-60, 90, 50, 40), (70, 100, 55, 45), (-120, 30, 50, 25)])
def hz(x, y):
    h = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), (x, y, 300), (0, 0, -1))
    return h[1].z if h[0] else 0.0
top = max(((x * 0.5, PEAK[1] + y * 0.5) for x in range(-6, 7) for y in range(-6, 7)), key=lambda p: hz(*p))
TOPZ = hz(*top)
for k, (x, y, r, s) in enumerate([(-5, 4, 0.3, 1.4), (6, 6, 1.2, 1.8), (-8, -6, 2.1, 1.2), (4.5, -9, 0.8, 1.0),
                                  (top[0] + 1.6, top[1] + 0.8, 0.5, 1.2), (top[0] - 1.8, top[1] + 0.5, 1.5, 1.0)]):
    E.model("boulder_01", loc=(x, y, hz(x, y) - 0.3), rot=(0, 0, r), scale=s)
sun = T.light("Sun", "SUN", color=(1.0, 0.7, 0.45), energy=2.5, size=0.03, rot=(math.radians(75), 0, math.radians(120)))

# green tint creeping over the land at the end: mix factor on the ground material
gm = ground.data.materials[0]
nt = gm.node_tree
bsdf = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].links else None
if src:
    mixg = nt.nodes.new("ShaderNodeMix"); mixg.data_type = "RGBA"; mixg.blend_type = "MULTIPLY"
    mixg.inputs[7].default_value = (0.45, 0.9, 0.35, 1)
    nt.links.new(src, mixg.inputs[6]); nt.links.new(mixg.outputs[2], bsdf.inputs["Base Color"])
    X._key_socket(mixg.inputs[0], [(1, 0.0), (S["E"][0] + 60, 0.0), (S["F"][1], 0.75)])

# ---------------- cast
shiva = K.shiva(x=top[0], y=top[1], with_trishul=True)
shiva["rig"].location.z = TOPZ
bpy.context.view_layer.update()
sage = K.sage(x=1.5, y=-4)
tri = shiva["props"]["trishul"]
tri.location = (top[0] + 0.9, top[1] + 0.5, TOPZ - 0.2); tri.rotation_euler = (0.06, -0.1, 0)
halo = X.halo(shiva, "Prabha", color=(1.0, 0.8, 0.45), radius=0.5,
              frames=((1, 0.0), (S["C"][0], 0.2), (S["D"][1], 0.45), (720, 0.35)))

# Shiva: arms wide receiving Ganga (C-D), then stands calm releasing her (E-F)
T.act(shiva, "111_39", S["C"][0], S["D"][1], pos=(top[0], top[1]), face=(0, -1), s0=60, speed=0.45)
T.act(shiva, "40_10", S["E"][0], S["F"][1], pos=(top[0], top[1]), face=(0, -1), s0=100)
# Bhagiratha: kneels in penance (A-D), then bows in joy (F)
T.act(sage, "23_03", 1, S["E"][1], pos=(1.5, -4), face=(0, 1), s0=70, speed=0.3)
T.act(sage, "111_02", S["F"][0], S["F"][1], pos=(1.5, -4), face=(-0.1, 1), s0=10, speed=0.75)
T.vis(shiva, [(S["C"][0], 720)])

# ---------------- Ganga
head = T.bone_pos(shiva, "head", S["C"][0] + 40)
crown = Vector((head.x, head.y + 0.05, head.z + 0.22))
sky_top = Vector((crown.x - 18, crown.y + 60, crown.z + 140))
fall = X.ganga_fall("GangaFall", sky_top, crown, radius=10.0, frames=(S["B"][0] + 10, S["C"][0] + 30), end_radius=0.35)
# taming: the torrent narrows, then is gone into the locks
cu = fall.data
for f, d in ((S["C"][0] + 30, 0.35), (S["D"][0] + 40, 0.3), (S["D"][1] - 10, 0.05)):
    cu.bevel_depth = d; cu.keyframe_insert("bevel_depth", frame=f)
for f, v in ((1, False), (S["D"][1], True)):
    fall.hide_render = v; fall.keyframe_insert("hide_render", frame=f)
spray = X.spray("GangaSpray", crown, frames=(S["C"][0] + 25, S["D"][1] - 20), count=2500 if T.PREVIEW else 6000,
                speed=2.5, size=0.008)
heaven = T.light("Heaven", "SPOT", loc=(sky_top.x * 0.3, sky_top.y * 0.3, 60), color=(0.85, 0.92, 1.0), energy=0, size=3)
heaven.data.spot_size = math.radians(25)
tc = heaven.constraints.new("TRACK_TO"); tc.target = shiva["rig"]; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
T.key(heaven.data, "energy", [(1, 0), (S["B"][0], 0), (S["B"][0] + 30, 1.5e5), (S["D"][1], 8e4), (S["E"][0] + 30, 0)])
# the heavens open: a vast soft glow in the clouds where Ganga pours from
portal = C.prim("cyl", "HeavenGate", vertices=64, radius=40, depth=0.01, location=sky_top + Vector((0, 10, 8)),
                rotation=(math.radians(147), 0, 0))
pm = X.emission_mat("HeavenGate_m", (0.85, 0.92, 1.0), 0.0, alpha_grad="radial")
portal.data.materials.append(pm); portal.visible_shadow = False
X._key_socket(pm.node_tree.nodes[pm["em"]].inputs["Strength"],
              [(1, 0.0), (S["B"][0], 0.0), (S["B"][0] + 30, 3.0), (S["D"][1], 1.5), (S["E"][0] + 40, 0.0)])
for k, f in enumerate((S["B"][0] + 4, S["B"][0] + 22, S["B"][0] + 51, S["C"][0] + 12)):
    x = (-1) ** k * (25 + 6 * k)
    E.lightning(f"Bolt{k}", (x, 120 + 5 * k, 110), (x * 0.5, 60, 20), f, seed=k + 20, strength=40)

# the river released from the locks, winding down the slope, past Bhagiratha, across the plain
pts = []
path = [(crown.x, crown.y - 0.3), (top[0] + 1.0, top[1] - 4), (top[0] - 2.0, top[1] - 10), (2.5, 16), (3.4, 6),
        (3.2, -1), (2.6, -8), (-2, -20), (-10, -40), (-20, -70)]
for (x, y) in path:
    pts.append((x, y, hz(x, y) + 0.06))
pts[0] = (crown.x, crown.y - 0.25, crown.z - 0.6)
riv = X.river("GangaRiver", pts[1:], width=2.6, ground=hz,
              reveal=[(S["E"][0] + 10, 0.0), (S["F"][0] + 50, 1.0)])
stream = X.ganga_fall("GangaStream", (crown.x, crown.y, crown.z + 0.05), pts[1], radius=1.0,
                      frames=(S["E"][0] + 5, S["E"][0] + 25), end_radius=0.09)
for f, v in ((1, True), (S["E"][0] + 5, False)):
    stream.hide_render = v; stream.keyframe_insert("hide_render", frame=f)

X._key_socket(bg.inputs["Strength"], [(1, 0.7), (S["B"][0], 0.25), (S["D"][1], 0.3), (S["F"][0], 0.9)])
T.key(sun.data, "energy", [(1, 2.5), (S["B"][0], 0.6), (S["D"][1], 0.6), (S["F"][0], 3.5)])

# ---------------- cameras
cam, tgt = E.camera()
E.shot(cam, tgt, *S["A"], (7, -13, 2.0), (1.5, -4, 0.8), (4.0, -8.5, 1.2), (1.5, -4, 0.75), lens=32, lens1=45, fstop=2.8)
E.shot(cam, tgt, *S["B"], (-2.5, -9, 1.0), (crown.x, crown.y, crown.z + 25), (-2.0, -8, 0.9), (crown.x, crown.y, crown.z + 8),
       lens=20, fstop=8)
E.shot(cam, tgt, *S["C"], (top[0] + 9, top[1] - 12, TOPZ + 1.5), (crown.x, crown.y, crown.z - 0.6),
       (top[0] + 6, top[1] - 9, TOPZ + 1.8), (crown.x, crown.y, crown.z - 0.4), lens=30, fstop=4)
E.shot(cam, tgt, *S["D"], (crown.x + 0.9, crown.y - 2.6, crown.z - 0.1), (crown.x, crown.y, crown.z - 0.3),
       (crown.x + 0.6, crown.y - 2.0, crown.z + 0.1), (crown.x, crown.y, crown.z - 0.2), lens=45, fstop=2.4)
E.shot(cam, tgt, *S["E"], (top[0] - 3.0, top[1] - 6.5, TOPZ + 3.2), (crown.x, crown.y, crown.z - 0.7),
       (top[0] - 9, top[1] - 24, TOPZ - 5), (3.0, 8, hz(3.0, 8)), lens=30, lens1=24, fstop=5.6)
E.shot(cam, tgt, *S["F"], (6.5, -9, 1.2), (1.5, -4, 0.7), (11, -26, 7), (0, 20, TOPZ * 0.6), lens=30, lens1=24, fstop=5.6)

X.bake_particles()
T.save()
