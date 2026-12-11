"""Shared scaffolding for the story scripts: args, scene reset, clips, visibility, shots."""
import bpy, sys, os, math
import env as E
from retarget import retarget_bvh

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/story.blend"
PREVIEW = "--preview" in args
CMU = os.path.join(E.ASSETS, "cmu")


def bvh(c):
    return os.path.join(CMU, c.split("_")[0], c + ".bvh")


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def setup(frames=720, mist=(10, 90), samples=28):
    reset()
    samples = int(os.environ.get("SAMPLES", samples))
    sc = E.render_setup(samples=8 if PREVIEW else samples, res=(640, 360) if PREVIEW else (1280, 720),
                        frame_end=frames, mist=mist)
    sc.render.motion_blur_position = "START"
    return sc


def act(ch, clip, f0, f1, pos, face, s0=45, speed=1.0, face_from=0, ground=True):
    retarget_bvh(ch["rig"], bvh(clip), frame_start=f0, src_start=s0, frame_end=f1, pos=pos, face=face,
                 speed=speed, face_from=face_from, ground=ground)


def objs_of(ch):
    return [ch["body"]] + ch["parts"] + [p for p in ch["props"].values() if hasattr(p, "hide_render")]


def vis(ch, frames_on, extra=()):
    """Show a character only inside the given (f0, f1) windows."""
    for o in objs_of(ch) + list(extra):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for f0, f1 in frames_on:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
            o.hide_render = True; o.keyframe_insert("hide_render", frame=f1 + 1)
        if any(f0 <= 1 for f0, _ in frames_on):
            o.hide_render = False; o.keyframe_insert("hide_render", frame=1)


def bone_pos(ch, bone, f):
    bpy.context.scene.frame_set(f)
    r = ch["rig"]
    return r.matrix_world @ r.pose.bones[bone].head


def follow(tgt, ch, bone, f0, f1, step=3, offset=(0, 0, 0)):
    """Key the camera aim target onto a bone through a shot."""
    for f in list(range(f0, f1, step)) + [f1]:
        p = bone_pos(ch, bone, f)
        tgt.location = (p.x + offset[0], p.y + offset[1], p.z + offset[2])
        tgt.keyframe_insert("location", frame=f)


def key(sock_or_obj, path, pairs):
    """key(socket, "default_value", [(frame, value), ...])"""
    for f, v in pairs:
        setattr(sock_or_obj, path, v)
        sock_or_obj.keyframe_insert(path, frame=f)


def light(name, kind="POINT", loc=(0, 0, 0), color=(1, 1, 1), energy=100, size=0.5, rot=(0, 0, 0)):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    l.data.color = color; l.data.energy = energy
    if kind in ("POINT", "SPOT"):
        l.data.shadow_soft_size = size
    elif kind == "AREA":
        l.data.size = size
        l.visible_camera = False
    elif kind == "SUN":
        l.data.angle = size
    l.location = loc; l.rotation_euler = rot
    l.visible_camera = False
    bpy.context.scene.collection.objects.link(l)
    return l


def save():
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("SAVED", OUT)
