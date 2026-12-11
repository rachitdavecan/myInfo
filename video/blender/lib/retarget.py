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
                 yaw=0.0, offset=(0.0, 0.0, 0.0), speed=1.0, ground=True, face=None, pos=None,
                 frame_end=None, face_from=0):
    """Bake BVH frames [src_start, src_end] onto `rig` starting at scene frame `frame_start`.
    face=(x, y): world direction the character faces at the first frame (overrides yaw).
    pos=(x, y): world position of the hips at the first frame (overrides offset x/y).
    face_from: source frame (relative to src_start) where the facing is measured.
    frame_end: stop baking at this scene frame. Returns last frame written."""
    import math
    sc = bpy.context.scene
    src = _import_bvh(path)
    act = src.animation_data.action
    s_first, s_last = [int(x) for x in act.frame_range]
    if src_end is None:
        src_end = s_last - s_first
    n_src = src_end - src_start
    n_used = n_src
    if frame_end is not None:
        n_used = max(1, min(n_src, int((frame_end - frame_start) * src_fps / fps * speed)))
    if face is not None:
        # average facing over the first second of the used range (robust to turns)
        ax = ay = 0.0
        k0 = min(face_from, max(0, n_used - 1))
        for k in range(k0, k0 + max(1, min(n_used - k0, 30)) + 1, 3):
            sc.frame_set(s_first + src_start + k)
            lt = src.matrix_world @ src.pose.bones["lThigh"].head
            rt = src.matrix_world @ src.pose.bones["rThigh"].head
            lv = (lt - rt)
            ln = math.hypot(lv.x, lv.y) or 1.0
            ax += lv.y / ln; ay += -lv.x / ln
        yaw = math.atan2(face[1], face[0]) - math.atan2(ay, ax)

    # global orientation: source world -> target world, plus user yaw
    yawm = Matrix.Rotation(yaw, 4, "Z")

    # rest data
    s_rest = {s: _rest_world(src, s).to_quaternion() for s in BONE_MAP}
    t_rest = {t: _rest_world(rig, t) for t in BONE_MAP.values()}
    align = {}
    for s, t in BONE_MAP.items():
        sd = (_rest_world(src, s).to_3x3() @ Vector((0, 1, 0))).normalized()
        td = (t_rest[t].to_3x3() @ Vector((0, 1, 0))).normalized()
        a = td.rotation_difference(sd)
        align[t] = a @ t_rest[t].to_quaternion()

    if pos is not None:
        t_hip_w = _rest_world(rig, "pelvis").translation
        offset = (pos[0] - t_hip_w.x, pos[1] - t_hip_w.y, offset[2])
    # hip height ratio for translation
    s_hip0 = _rest_world(src, "hip").translation
    t_hip0 = t_rest["pelvis"].translation
    # floor of the clip itself: lowest ankle over the used range
    s_rest_floor = min(_rest_world(src, f).translation.z for f in ("lFoot", "rFoot"))
    s_floor = None
    for k in range(0, n_used + 1, 3):
        sc.frame_set(s_first + src_start + k)
        for fb in ("lFoot", "rFoot"):
            z = (yawm @ src.matrix_world @ src.pose.bones[fb].head).z
            s_floor = z if s_floor is None else min(s_floor, z)
    t_floor = min(_rest_world(rig, f).translation.z for f in ("foot_l", "foot_r"))
    scale = (t_hip0.z - t_floor) / max(1e-6, (s_hip0.z - s_rest_floor))

    order = _order(rig)
    inv_map = {t: s for s, t in BONE_MAP.items()}
    rig_inv = rig.matrix_world.inverted()
    bones = rig.data.bones
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    n_out = int(n_src / src_fps * fps / speed)
    if frame_end is not None:
        n_out = min(n_out, frame_end - frame_start)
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
                wq = yawm.to_quaternion() @ sw[s].to_quaternion() @ s_rest[s].inverted() @ align[name]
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
                # ground contact: pin the lowest ankle to the floor unless clearly airborne
                rest_head = pose["pelvis"].translation
                dz = tgt_arm.z - rest_head.z
                ank = min(pose["foot_l"].translation.z, pose["foot_r"].translation.z) + dz
                floor_arm = (rig_inv @ Vector((0, 0, t_floor))).z
                excess = ank - floor_arm
                if ground and excess < 0.22:
                    tgt_arm.z -= excess
                loc = pp.inverted() @ tgt_arm
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
    return frame_start + n_out


# ---------------------------------------------------------------- hand-made poses
def pose_dirs(rig, dirs, pelvis_world=None, frame=None, keep=False):
    """Pose bones so each bone's head->tail axis points along a WORLD direction.
    dirs: {bone: (x, y, z)} applied parent-first. pelvis_world: world position for the pelvis head.
    keep=True starts from the current pose instead of rest. Keys rotation (and pelvis location) at `frame`."""
    from mathutils import Matrix, Vector
    vl = bpy.context.view_layer
    if not keep:
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    vl.update()
    rinv = rig.matrix_world.inverted()
    if pelvis_world is not None:
        pb = rig.pose.bones["pelvis"]
        m = pb.matrix.copy(); m.translation = rinv @ Vector(pelvis_world)
        pb.matrix = m; vl.update()
    for name in _order(rig):
        if name not in dirs:
            continue
        pb = rig.pose.bones[name]
        want = (rinv.to_3x3() @ Vector(dirs[name])).normalized()
        cur = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
        q = cur.rotation_difference(want)
        m = pb.matrix.copy()
        t = m.translation.copy()
        m = q.to_matrix().to_4x4() @ m
        m.translation = t
        pb.matrix = m
        vl.update()
    if frame is not None:
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame)


def lotus(rig, x, y, face=(0, -1), frames=(1,), floor=0.0, breath=0.0, overrides=None):
    """Padmasana: seated cross-legged, hands on knees (jnana mudra). face = world facing.
    overrides: {bone: dir} in the character's local frame (facing -Y), e.g. a raised blessing hand."""
    import math
    from mathutils import Vector, Matrix
    ang = math.atan2(face[1], face[0]) - math.atan2(-1, 0)
    R = Matrix.Rotation(ang, 3, "Z")
    def d(v): return tuple(R @ Vector(v))
    hip_h = _rest_world(rig, "pelvis").translation.z
    for i, f in enumerate(frames):
        b = breath * math.sin(i * 1.3)
        base = {
            "thigh_l": (0.78, -0.58, -0.12), "calf_l": (-0.9, -0.28, 0.05), "foot_l": (-0.85, 0.15, 0.3),
            "thigh_r": (-0.78, -0.58, -0.12), "calf_r": (0.9, -0.3, 0.13), "foot_r": (0.85, 0.15, 0.35),
            "spine_01": (0, 0.03, 1), "spine_02": (0, 0.01, 1), "spine_03": (0, -0.02 - 0.02 * b, 1),
            "neck_01": (0, -0.08, 1), "head": (0, -0.05, 1),
            "clavicle_l": (1, 0.05, -0.08), "clavicle_r": (-1, 0.05, -0.08),
            "upperarm_l": (0.32, -0.12, -0.94), "upperarm_r": (-0.32, -0.12, -0.94),
            "lowerarm_l": (0.3, -0.72, -0.62), "lowerarm_r": (-0.3, -0.72, -0.62),
            "hand_l": (0.15, -0.55, -0.82), "hand_r": (-0.15, -0.55, -0.82),
        }
        if overrides:
            base.update(overrides)
        pw = (x, y, floor + 0.2 * hip_h / 0.9 - 0.065 + 0.004 * b)
        pose_dirs(rig, {k: d(v) for k, v in base.items()}, pelvis_world=pw, frame=f)


ABHAYA_R = {"upperarm_r": (-0.55, -0.3, -0.78), "lowerarm_r": (-0.08, -0.5, 0.86), "hand_r": (-0.02, -0.2, 1.0)}
