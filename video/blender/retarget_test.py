# blender -b --python retarget_test.py -- BVH OUTPREFIX
import bpy, sys, os, addon_utils
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
addon_utils.enable("io_anim_bvh", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from retarget import retarget_bvh

args = sys.argv[sys.argv.index("--") + 1:]
bvh, outp = args[0], args[1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
D = LocationService.get_user_data()
macro = {"gender": 1.0, "age": 0.45, "muscle": 1.0, "weight": 0.7, "proportions": 0.8, "height": 0.75,
         "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.8, "caucasian": 0.1, "african": 0.1}}
body = HumanService.create_human(macro_detail_dict=macro, scale=0.1)
rig = HumanService.add_builtin_rig(body, "game_engine", import_weights=True)
print("RIG", rig, rig.name if rig else None)
rig = rig or [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
HumanService.set_character_skin(D + "/skins/young_asian_male/young_asian_male.mhmat", body, skin_type="ENHANCED_SSS")
for kind, f in [("Eyes", "eyes/high-poly/high-poly.mhclo"), ("Eyebrows", "eyebrows/eyebrow001/eyebrow001.mhclo"),
                ("Hair", "hair/long01/long01.mhclo")]:
    HumanService.add_mhclo_asset(D + "/" + f, body, asset_type=kind, subdiv_levels=0)

sc = bpy.context.scene
last = retarget_bvh(rig, bvh, frame_start=1, src_start=0, src_end=240)
print("LAST", last)
sc.frame_start, sc.frame_end = 1, last
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 640, 360
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.3, 0.32, 0.4, 1)
bpy.ops.mesh.primitive_plane_add(size=30)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 28; cam.location = (2.5, -6, 1.6)
c = cam.constraints.new("TRACK_TO"); c.target = rig; c.subtarget = "pelvis"; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
sun = bpy.data.objects.new("S", bpy.data.lights.new("S", "SUN")); sun.data.energy = 4; sun.rotation_euler = (0.7, 0.2, 0.5)
sc.collection.objects.link(sun)
bpy.ops.wm.save_as_mainfile(filepath=outp + ".blend")
for k, f in enumerate([1, last // 3, 2 * last // 3, last]):
    sc.frame_set(f)
    sc.render.filepath = f"{outp}_{k}.png"
    bpy.ops.render.render(write_still=True)
print("DONE")
