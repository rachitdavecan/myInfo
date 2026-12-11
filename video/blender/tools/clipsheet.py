"""Quick Cycles contact sheet of CMU clips retargeted onto an MPFB human.
blender -b --python tools/clipsheet.py -- CMU_DIR OUTDIR N clip1 clip2 ...
Writes OUTDIR/<clip>_<frame>.png for N evenly spaced frames per clip (side 3/4 view)."""
import bpy, sys, os, glob, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(here, "lib"))
import addon_utils; addon_utils.enable("bl_ext.user_default.mpfb")
import characters as C
from retarget import retarget_bvh
a = sys.argv[sys.argv.index("--") + 1:]
cmu, out, n, clips = a[0], a[1], int(a[2]), a[3:]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
ch = C.human("T", {"gender": 1.0, "muscle": 0.7}, subdiv=0)
rig = ch["rig"]
sc.render.engine = "CYCLES"; sc.cycles.samples = 6; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 2
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3; sun.rotation_euler = (0.6, 0.2, 0.8)
sc.render.resolution_x, sc.render.resolution_y = 320, 320
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.lens = 35; sc.camera = cam
aim = bpy.data.objects.new("aim", None); sc.collection.objects.link(aim)
tc = cam.constraints.new("TRACK_TO"); tc.target = aim; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
bpy.ops.mesh.primitive_plane_add(size=20)
for c in clips:
    p = glob.glob(os.path.join(cmu, "**", c + ".bvh"), recursive=True)[0]
    rig.animation_data_clear()
    nf = int(open(p).read().split("Frames:")[1].split()[0])
    last = retarget_bvh(rig, p, frame_start=1, src_start=1, face=(0, -1), pos=(0, 0))
    total = int((nf - 2) / 30 * 24)
    for k in range(n):
        f = 1 + int(k * (total - 1) / max(1, n - 1))
        sc.frame_set(f)
        h = rig.matrix_world @ rig.pose.bones["pelvis"].head
        aim.location = (h.x, h.y, 0.85)
        cam.location = (h.x + 1.6, h.y - 2.6, 1.5)
        sc.render.filepath = os.path.join(out, f"{c}_{k:02d}_{int((f - 1) * 1.25):04d}.png")
        bpy.ops.render.render(write_still=True)
