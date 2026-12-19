"""One asana on the wooden mannequin: six check views, one action in the shared asana .blend, one .glb for the live viewer.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/asana_3d.py -- \
        --asana trikonasana --out DIR [--size 1400] [--samples 64] [--blend PATH] [--no-render]

The pose itself lives in yoga_poses.py (ASANAS), built the same way as the Wyoga poses: joint positions from the
mannequin's bone lengths, two-bone IK, explicit hand and foot frames, one angle solved by bisection, lowest point of
the wood on the floor. Views (no text): front, back, left, right, three-quarter, top -> DIR/<id>_<view>.jpg.
ONE mannequin, every asana a pose of it: the pose is stored as an action named <id> on the "Skeleton" armature of the
shared .blend (default: blender/asanas.blend, created from mannequin.blend the first time, actions kept).
The .glb is the posed wood as one static mesh with a plain wood material (no studio), for the three.js viewer.
"""
import argparse
import math
import os
import shutil
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_mannequin as RM  # noqa: E402
import yoga_poses as YP  # noqa: E402

V = Vector
SIX = {   # camera direction toward the body (after the body is turned), pitch down in degrees
    "front": (V((0, 1, 0)), 6),
    "back": (V((0, -1, 0)), 6),
    "left": (V((-1, 0, 0)), 6),            # seen from the body's left side
    "right": (V((1, 0, 0)), 6),            # seen from the body's right side
    "threequarter": (V((-math.sin(math.radians(40)), math.cos(math.radians(40)), 0)), 12),
    "top": None,                           # straight down, see top_camera
}


def top_camera(cam, pts, margin=0.86):
    """Straight down (orthographic, so the raised hand is not blown up), centred, the body as large as in the others."""
    lo = V((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
    hi = V((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
    cd = cam.data
    cd.type = "ORTHO"
    cd.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) / margin
    cam.location = V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z + 3.0))
    cam.rotation_euler = (0, 0, 0)          # looking down -Z, image up = +Y
    cd.clip_end = 200


def bisect(f, lo, hi):
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        print(f"WARN no sign change: {flo:.3f} {fhi:.3f}", flush=True)
        return lo if abs(flo) < abs(fhi) else hi
    for _ in range(40):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def turn_head(arm, turns):
    """Turn neck and head about their own axis; the sign is chosen so that the face goes up."""
    for bone, d in turns.items():
        pb = arm.pose.bones[bone]
        base = pb.rotation_quaternion.copy()
        best = None
        for sg in (1, -1):
            pb.rotation_quaternion = base @ Quaternion((0, 1, 0), math.radians(sg * d))
            bpy.context.view_layer.update()
            face = (arm.matrix_world @ pb.matrix).to_3x3().col[2]
            if best is None or face.z > best[0]:
                best = (face.z, pb.rotation_quaternion.copy())
        pb.rotation_quaternion = best[1]
    bpy.context.view_layer.update()


def pose_asana(arm, rest, aid):
    title, sk, builder, reach, rng, head, src, side = YP.ASANAS[aid]
    x = bisect(reach, *rng) if reach else None
    spec = builder(x)
    YP.apply_pose(arm, rest, spec)
    objs = YP.parts()
    dz = -YP.min_z(objs)
    J = spec[0]
    for k in J:
        J[k] = J[k] + V((0, 0, dz))
    YP.apply_pose(arm, rest, spec)
    turn_head(arm, head)
    jj = YP.posed_joints(arm)
    for s_ in ("left", "right"):
        for a_, b_, c_ in (("Hip", "Knee", "Ankle"), ("Shoulder", "Elbow", "Wrist")):
            u, w = jj[s_ + a_] - jj[s_ + b_], jj[s_ + c_] - jj[s_ + b_]
            print(f"ANGLE {s_} {b_.lower()} {math.degrees(u.angle(w)):.1f}", flush=True)
    print(f"POSE {aid} theta={'-' if x is None else round(math.degrees(x), 1)} reach_miss="
          f"{'-' if reach is None else round(reach(x), 4)} lowest={YP.min_z(objs):.3f}", flush=True)
    return x


def store_action(arm, aid):
    """Keyframe every bone at frame 1 into an action named after the asana (replacing an older one)."""
    old = bpy.data.actions.get(aid)
    if old:
        bpy.data.actions.remove(old)
    arm.animation_data_create()
    act = bpy.data.actions.new(aid)
    act.use_fake_user = True
    arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert("rotation_quaternion", frame=1)
        pb.keyframe_insert("location", frame=1)
    arm.animation_data.action = None


def render_six(scene, arm, cam, out, aid):
    objs = YP.parts()
    os.makedirs(os.path.join(out, aid), exist_ok=True)
    for view, dp in SIX.items():
        if dp is None:
            YP.VIEWS["front"] = SIX["front"]
            YP.turn_body(arm, "front")
            arm.rotation_euler = (0, 0, math.pi / 2)   # the frontal plane runs up the picture, head end at the top
            bpy.context.view_layer.update()
            top_camera(cam, YP.world_points(objs))
        else:
            YP.VIEWS[view] = dp
            YP.turn_body(arm, view)
            YP.place_camera(cam, YP.world_points(objs), view, margin=0.86)
        scene.render.filepath = os.path.join(out, aid, f"{view}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"STILL {scene.render.filepath}", flush=True)
    arm.rotation_euler = (0, 0, 0)
    cam.data.type = "PERSP"
    bpy.context.view_layer.update()


def export_glb(path):
    """Posed wood -> one static mesh, plain wood colour, glTF binary."""
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    bm = bmesh.new()
    for o in YP.parts():
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    out_me = bpy.data.meshes.new("Mannequin")
    bm.to_mesh(out_me)
    bm.free()
    for p in out_me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("Wood (glb)")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.62, 0.40, 0.21, 1)
    bsdf.inputs["Roughness"].default_value = 0.45
    out_me.materials.append(mat)
    ob = bpy.data.objects.new("Mannequin", out_me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_animations=False)
    bpy.data.objects.remove(ob)
    print(f"GLB {path} {os.path.getsize(path) / 1e6:.2f} MB verts={len(out_me.vertices)}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--asana", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=1400)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--blend", default=os.path.join(HERE, "asanas.blend"))
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args(argv)
    out = os.path.abspath(os.path.expanduser(a.out))
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(a.blend):
        shutil.copyfile(os.path.join(HERE, "mannequin.blend"), a.blend)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    scene = bpy.context.scene
    arm = bpy.data.objects["Skeleton"]
    if arm.animation_data:
        arm.animation_data.action = None
    cam = scene.camera
    rest = RM.rest_from_armature(arm)
    scene.render.resolution_x = scene.render.resolution_y = a.size
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = a.samples
    scene.eevee.use_raytracing = True
    ims = scene.render.image_settings
    ims.media_type = "IMAGE"
    ims.file_format = "JPEG"
    ims.quality = 90

    pose_asana(arm, rest, a.asana)
    store_action(arm, a.asana)
    if not a.no_render:
        render_six(scene, arm, cam, out, a.asana)
    export_glb(os.path.join(out, f"{a.asana}.glb"))
    for pb in arm.pose.bones:   # the file is saved in rest; each asana is an action
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.ops.wm.save_mainfile(filepath=a.blend)
    print(f"BLEND {a.blend} actions={[x.name for x in bpy.data.actions]}", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"ERROR {type(e).__name__}: {e}", flush=True)
        sys.stdout.flush()
        os._exit(1)
    sys.stdout.flush()
    os._exit(0)
