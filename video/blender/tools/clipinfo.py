# Print per-second facing/position/activity of CMU BVH clips:
# blender -b --python tools/clipinfo.py -- CMU_DIR clip1 clip2 ...
import bpy, sys, os, math, addon_utils
addon_utils.enable("io_anim_bvh", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
root, clips = a[0], a[1:]
sc = bpy.context.scene
for c in clips:
    p = os.path.join(root, c.split("_")[0], c + ".bvh")
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=p, axis_forward="-Z", axis_up="Y", rotate_mode="QUATERNION",
                            use_fps_scale=False, update_scene_fps=False, update_scene_duration=False)
    src = [o for o in bpy.data.objects if o not in before][0]
    f0, f1 = [int(x) for x in src.animation_data.action.frame_range]
    rows = []
    prev = None
    for f in range(f0, f1 + 1, 15):
        sc.frame_set(f)
        pb = src.pose.bones
        L = src.matrix_world @ pb["lThigh"].head; R = src.matrix_world @ pb["rThigh"].head
        lv = L - R; fa = math.degrees(math.atan2(-lv.x, lv.y))
        H = src.matrix_world @ pb["hip"].head
        hand = max((src.matrix_world @ pb[h].head).z for h in ("lHand", "rHand")) - H.z
        sp = 0 if prev is None else (H - prev).length / 0.5
        prev = H.copy()
        rows.append(f"{f - f0:4d}:f{fa:5.0f} x{H.x:5.0f} y{H.y:5.0f} z{H.z:4.0f} v{sp:4.0f} h{hand:4.0f}")
    print("CLIP", c, f1 - f0, "frames")
    for i in range(0, len(rows), 4):
        print("   ", " | ".join(rows[i:i + 4]))
    bpy.data.objects.remove(src)
