# Test: realistic MakeHuman (MPFB) Shiva, rendered as a portrait to judge quality.
# blender -b --python human_test.py -- OUT.png
import bpy, sys, math, addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

out = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
D = LocationService.get_user_data()

macro = {"gender": 1.0, "age": 0.45, "muscle": 1.0, "weight": 0.7, "proportions": 0.8,
         "height": 0.75, "cupsize": 0.5, "firmness": 0.5,
         "race": {"asian": 0.8, "caucasian": 0.1, "african": 0.1}}
body = HumanService.create_human(macro_detail_dict=macro, scale=0.1)
HumanService.set_character_skin(D + "/skins/young_asian_male/young_asian_male.mhmat", body,
                                skin_type="ENHANCED_SSS")
for kind, f in [("Eyes", "eyes/high-poly/high-poly.mhclo"),
                ("Eyebrows", "eyebrows/eyebrow001/eyebrow001.mhclo"),
                ("Eyelashes", "eyelashes/eyelashes01/eyelashes01.mhclo"),
                ("Hair", "hair/long01/long01.mhclo")]:
    try:
        HumanService.add_mhclo_asset(D + "/" + f, body, asset_type=kind, subdiv_levels=1, set_up_rigging=False)
    except Exception as e:
        print("ASSET FAIL", f, e)

# blue tint on the skin: multiply base colour
for m in body.data.materials:
    nt = m.node_tree
    print("MAT", m.name, [n.bl_idname for n in nt.nodes][:12])

sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.1, 1)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
zs = [(body.matrix_world @ v.co).z for v in ev.to_mesh().vertices]
top = max(zs); print("HEIGHT", top)
cam.location = (0.25, -1.1, top - 0.05)
tgt = bpy.data.objects.new("T", None); sc.collection.objects.link(tgt); tgt.location = (0, 0, top - 0.13)
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
for loc, e, col in [((1.5, -1.5, top + 0.5), 900, (1, .8, .6)), ((-1.5, -0.5, top), 300, (.5, .6, 1)), ((0, 1.5, top + 0.3), 600, (1, .5, .2))]:
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.color = col; l.data.size = 1
    l.location = loc; sc.collection.objects.link(l)
    cc = l.constraints.new("TRACK_TO"); cc.target = tgt; cc.track_axis = "TRACK_NEGATIVE_Z"; cc.up_axis = "UP_Y"
bpy.ops.wm.save_as_mainfile(filepath=out.replace(".png", ".blend"))
sc.render.filepath = out.replace(".png", "_face.png"); bpy.ops.render.render(write_still=True)
cam.data.lens = 35; cam.location = (1.2, -3.6, top * 0.6); tgt.location = (0, 0, top * 0.5)
sc.render.filepath = out.replace(".png", "_body.png"); bpy.ops.render.render(write_still=True)
print("DONE")
