# Line-up render of the cast: blender -b --python cast_test.py -- OUT.png HDRI
import bpy, sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
import cast as K
args = sys.argv[sys.argv.index("--") + 1:]
out, hdri = args[0], args[1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
t0 = time.time()
sh = K.shiva(x=-1.6); print("shiva", time.time() - t0)
pa = K.parvati(x=-0.5); print("parvati", time.time() - t0)
gb = K.ganesha_boy(x=0.45); print("boy", time.time() - t0)
ga = K.ganesha(x=1.35); print("ganesha", time.time() - t0)
gn = K.gana(1, x=2.4); print("gana", time.time() - t0)
sh["props"]["trishul"].location = (-2.05, 0.05, 0)
gb["props"]["staff"].location = (0.8, 0.05, 0)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.cycles.device = "CPU"
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree; env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdri)
nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
nt.nodes["Background"].inputs["Strength"].default_value = 1.0
bpy.ops.mesh.primitive_plane_add(size=40)
fl = bpy.context.active_object; fl.data.materials.append(K.C.mat("Stone", (0.35, 0.33, 0.31), 0.7))
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 40; cam.location = (0.3, -6.2, 1.25); cam.rotation_euler = (1.5, 0, 0.0)
key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA")); key.data.energy = 1500; key.data.size = 3
key.location = (-3, -4, 4); key.rotation_euler = (0.9, 0, -0.6); sc.collection.objects.link(key)
rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "AREA")); rim.data.energy = 1200; rim.data.size = 3
rim.data.color = (1, 0.75, 0.5); rim.location = (2, 4, 3.5); rim.rotation_euler = (-0.9, 0, 3.4); sc.collection.objects.link(rim)
bpy.ops.wm.save_as_mainfile(filepath=out.replace(".png", ".blend"))
t1 = time.time()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDER_SECONDS", time.time() - t1)
