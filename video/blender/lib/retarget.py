"""Retarget CMU (Ecstasy/Poser-friendly) BVH motion onto an MPFB 'game_engine' rig.

World-space method: for every mapped bone, the source bone's rotation change from its rest pose
is applied to the target bone after the target's rest direction has been aligned with the
source's rest direction (so T-pose vs A-pose rests do not matter). Pelvis translation is scaled
by the ratio of hip heights. Result is baked as keyframes (quaternions) on the target rig.

usage (inside Blender):
    from retarget import retarget_bvh
    retarget_bvh(rig, "/path/02_07.bvh", frame_start=1, src_start=0, src_end=None, fps=24,
                 yaw=0.0, offset=(0,0,0))
"""
import bpy
from mathutils import Matrix, Quaternion, Vector

# source (CMU Poser BVH) -> target (MPFB game_engine)
BONE_MAP = {
    "hip": "pelvis", "abdomen": "spine_01", "chest": "spine_02", "neck": "neck_01", "head": "head",
    "lCollar": "clavicle_l", "lShldr": "upperarm_l", "lForeArm": "lowerarm_l", "lHand": "hand_l",
    "rCollar": "clavicle_r", "rShldr": "upperarm_r", "rForeArm": "lowerarm_r", "rHand": "hand_r",
    "lThigh": "thigh_l", "lShin": "calf_l", "lFoot": "foot_l",
    "rThigh": "thigh_r", "rShin": "calf_r", "rFoot": "foot_r",
}

_bvh_cache = {}


def _import_bvh(path):
    """Import once per path; returns the (hidden) source armature object."""
    if path in _bvh_cache and _bvh_cache[path].name in bpy.data.objects:
        return _bvh_cache[path]
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path, axis_forward="-Z", axis_up="Y", rotate_mode="QUATERNION",
                            use_fps_scale=False, update_scene_fps=False, update_scene_duration=False,
                            global_scale=1.0)
    src = [o for o in bpy.data.objects if o not in before][0]
    src.hide_render = True
    _bvh_cache[path] = src
    return src


def _rest_world(arm, name):
    return (arm.matrix_world @ arm.data.bones[name].matrix_local)


def _order(rig):
    out = []
    def walk(b):
        out.append(b.name)
        for c in b.children:
            walk(c)
    for b in rig.data.bones:
        if b.parent is None:
            walk(b)
    return out


def retarget_bvh(rig, path, frame_start=1, src_start=0, src_end=None, fps=24, src_fps=30,
                 yaw=0.0, offset=(0.0, 0.0, 0.0), speed=1.0, ground=True):
    """Bake BVH frames [src_start, src_end] onto `rig` starting at scene frame `frame_start`.
    yaw rotates the whole motion about Z (radians); offset moves it. Returns last frame written."""
    sc = bpy.context.scene
    src = _import_bvh(path)
    act = src.animation_data.action
    s_first, s_last = [int(x) for x in act.frame_range]
    if src_end is None:
        src_end = s_last - s_first
    n_src = src_end - src_start

    # global orientation: source world -> target world, plus user yaw
    yawm = Matrix.Rotation(yaw, 4, "Z")

    # rest data
    s_rest = {s: _rest_world(src, s).to_quaternion() for s in BONE_MAP}
    t_rest = {t: _rest_world(rig, t) for t in BONE_MAP.values()}
    align = {}
    for s, t in BONE_MAP.items():
        sd = (_rest_world(src, s).to_3x3() @ Vector((0, 1, 0))).normalized()
        sd = (yawm.to_3x3() @ sd).normalized()
        td = (t_rest[t].to_3x3() @ Vector((0, 1, 0))).normalized()
        a = td.rotation_difference(sd)
        align[t] = a @ t_rest[t].to_quaternion()

    # hip height ratio for translation
    s_hip0 = _rest_world(src, "hip").translation
    t_hip0 = t_rest["pelvis"].translation
    s_floor = min(_rest_world(src, f).translation.z for f in ("lFoot", "rFoot"))
    t_floor = min(_rest_world(rig, f).translation.z for f in ("foot_l", "foot_r"))
    scale = (t_hip0.z - t_floor) / max(1e-6, (s_hip0.z - s_floor))

    order = _order(rig)
    inv_map = {t: s for s, t in BONE_MAP.items()}
    rig_inv = rig.matrix_world.inverted()
    bones = rig.data.bones
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    n_out = int(n_src / src_fps * fps / speed)
    first_root = None
    for i in range(n_out + 1):
        sf = s_first + src_start + i * src_fps / fps * speed
        sc.frame_set(int(sf), subframe=sf - int(sf))
        # world rotations / hip position of source
        sw = {}
        for s in BONE_MAP:
            m = src.matrix_world @ src.pose.bones[s].matrix
            sw[s] = m
        hip = (yawm @ sw["hip"]).translation
        if first_root is None:
            first_root = hip.copy()
        # target armature-space pose matrices
        pose = {}
        for name in order:
            b = bones[name]
            rest = b.matrix_local
            if name in inv_map:
                s = inv_map[name]
                delta = (yawm.to_quaternion() @ sw[s].to_quaternion() @ s_rest[s].inverted()
                         @ yawm.to_quaternion().inverted())
                wq = delta @ align[name]
                # back to armature space
                aq = rig_inv.to_quaternion() @ wq
                m = aq.to_matrix().to_4x4()
                if b.parent:
                    par = pose[b.parent.name]
                    head = par @ (b.parent.matrix_local.inverted() @ rest).translation
                else:
                    head = rest.translation.copy()
                m.translation = head
                pose[name] = m
            else:
                if b.parent:
                    pose[name] = pose[b.parent.name] @ (b.parent.matrix_local.inverted() @ rest)
                else:
                    pose[name] = rest.copy()
        # pelvis translation
        d = (hip - first_root) * scale
        d = rig_inv.to_3x3() @ d
        root_z = (hip.z - s_floor) * scale + t_floor if ground else None
        f = frame_start + i
        for name in order:
            if name not in inv_map:
                continue
            b = bones[name]
            pb = rig.pose.bones[name]
            if b.parent:
                parent_pose = pose[b.parent.name]
                local_rest = b.parent.matrix_local.inverted() @ b.matrix_local
                basis = (parent_pose @ local_rest).inverted() @ pose[name]
            else:
                basis = b.matrix_local.inverted() @ pose[name]
            q = basis.to_quaternion()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if name == "pelvis":
                # translation in bone-local space
                tgt = t_hip0.copy()
                tgt.x += d.x + offset[0]
                tgt.y += d.y + offset[1]
                tgt.z = (root_z if root_z is not None else t_hip0.z + d.z) + offset[2]
                tgt_arm = rig_inv @ tgt
                if b.parent:
                    pp = pose[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local)
                else:
                    pp = b.matrix_local
                loc = pp.inverted() @ tgt_arm
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
    return frame_start + n_out
