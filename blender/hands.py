"""Real hands for the wooden mannequin: a palm block and five fingers with ball knuckles, and hand poses as DATA.

Built by mannequin.py (bones + wood); used by asana and mudra scripts:
    import hands as H
    H.apply_hand(arm, "L", "jnana")          # or a dict, see HAND_POSES
    H.apply_hand(arm, "R", H.mirror_ok)      # the right hand is the left one mirrored: same table for both

Hand-local frame (the hand bone in the yoga pose convention, yoga_poses.hand_foot_frame):
    Y = from the wrist toward the fingers, Z = back of the hand (the palm faces -Z), X = Y x Z.
    The thumb is on +X for the left hand and on -X for the right hand. The right hand is the mirror image (x -> -x).
Sizes are a real hand at 1.75 m: wrist joint to the tip of the middle finger 0.190 m (0.108 x height), palm 0.084 m wide
at the knuckles. The palm's underside is 0.022 m under the wrist axis, as the old mitten (asana_kit.WRIST), so flat
palms on the floor keep the body where it was.

Finger bones are children of hand.L / hand.R, so every body pose keeps working; at rest the hand is flat, fingers
straight and together ("together"), the default hand in the asanas.

A hand pose is a dict (left-hand terms; the right hand is mirrored automatically):
    "index"/"middle"/"ring"/"little": (curl1, curl2, curl3)  0..1 per joint (MCP 90, PIP 105, DIP 80 degrees)
    "spread": degrees the fingers fan apart (index toward the thumb, ring and little away)
    "thumb": {"cmc": (flex, palmar, roll) degrees, "mcp": deg, "ip": deg}
        flex  = the thumb swings toward the index side / across the palm; palmar = out of the palm plane toward the
        palm side; roll = turns the thumb pad toward the fingers (opposition = all three).
"""
import math

from mathutils import Euler, Matrix, Vector

V = Vector
FINGERS = ("index", "middle", "ring", "little")
SEG_MAX = (90.0, 105.0, 80.0)          # finger flexion at curl 1 (MCP, PIP, DIP)

# left hand, hand-local metres: knuckle (MCP) centre, rest direction, three lengths (the last to the tip surface), radius
FINGER_REST = {
    "index":  (V((0.0285, 0.094, -0.0110)), V((0.035, 1, 0)), (0.040, 0.024, 0.019), 0.0098),
    "middle": (V((0.0090, 0.098, -0.0110)), V((0.0, 1, 0)), (0.044, 0.028, 0.020), 0.0102),
    "ring":   (V((-0.0105, 0.094, -0.0110)), V((-0.03, 1, 0)), (0.041, 0.026, 0.020), 0.0094),
    "little": (V((-0.0285, 0.085, -0.0115)), V((-0.07, 1, 0)), (0.032, 0.019, 0.017), 0.0082),
}
THUMB_REST = (V((0.0230, 0.024, -0.0100)), V((0.24, 1, 0.0)), V((0.75, 0, 0.66)),   # CMC, direction, nail normal
              (0.044, 0.032, 0.027), (0.0120, 0.0115, 0.0105))
PALM = {"y0": 0.004, "y1": 0.101, "w0": 0.030, "w1": 0.042, "z": -0.0070, "t": 0.0155}   # half widths / thickness


def _frame(y, z):
    y = y.normalized()
    z = (z - y * z.dot(y)).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed()


def finger_bones(side):
    """[(bone, parent, rest 4x4 in hand-local, length, radius)] for one hand, mirrored for 'R'."""
    m = 1 if side == "L" else -1
    mir = lambda v: V((m * v.x, v.y, v.z))                                  # noqa: E731
    out = []
    for f in FINGERS:
        mcp, d, lens, r = FINGER_REST[f]
        head, y, z = mir(mcp), mir(d).normalized(), V((0, 0, 1))
        parent = "hand." + side
        for i, L in enumerate(lens):
            M = _frame(y, z).to_4x4()
            M.translation = head
            name = f"{f}{i + 1}.{side}"
            out.append((name, parent, M, L, r * (1 - 0.07 * i)))
            parent = name
            head = head + M.col[1].to_3d() * L
    cmc, d, zt, lens, rads = THUMB_REST
    head, y, z = mir(cmc), mir(d).normalized(), mir(zt)
    parent = "hand." + side
    for i, (L, r) in enumerate(zip(lens, rads)):
        M = _frame(y, z).to_4x4()
        M.translation = head
        name = f"thumb{i + 1}.{side}"
        out.append((name, parent, M, L, r))
        parent = name
        head = head + M.col[1].to_3d() * L
    return out


BONE_NAMES = [b[0] for s in ("L", "R") for b in finger_bones(s)]


# ---------------------------------------------------------------- pose data

def _relaxed(c=0.10):
    return {f: (c, c * 1.2, c * 0.8) for f in FINGERS}


HAND_POSES = {
    # the default in the asanas: flat, fingers straight and together (= rest)
    "together": {},
    "open": {"spread": 9.0, "thumb": {"cmc": (-12.0, 8.0, 0.0), "mcp": -5.0, "ip": -5.0}},
    "relaxed": {**_relaxed(0.12), "spread": 2.0, "thumb": {"cmc": (5.0, 10.0, 10.0), "mcp": 8.0, "ip": 8.0}},
    "fist": {"index": (0.92, 0.95, 0.75), "middle": (0.95, 0.95, 0.75), "ring": (0.97, 0.95, 0.75),
             "little": (1.0, 0.95, 0.75), "thumb": {"cmc": (38.0, 22.0, 35.0), "mcp": 40.0, "ip": 25.0}},
    "pointing": {"index": (0.0, 0.0, 0.0), "middle": (0.95, 0.95, 0.75), "ring": (0.97, 0.95, 0.75),
                 "little": (1.0, 0.95, 0.75), "thumb": {"cmc": (38.0, 22.0, 35.0), "mcp": 40.0, "ip": 25.0}},
    # Bihar p.427: index folded, its tip at the inside root of the thumb; the other three straight, relaxed, slightly apart
    # (index curl and thumb solved by solve_mudras(), numbers written here)
    "jnana": None,
    # Bihar p.427: chin = the same hand as jnana, palms up (the placement is the arm's business)
    "chin": None,
    # Anjali (namaskara) mudra: palms and fingers flat and together, thumbs alongside
    "anjali": {"thumb": {"cmc": (-4.0, 0.0, 0.0), "mcp": 0.0, "ip": 0.0}},
    # Bhairava p.431 (dhyana): both palms up in the lap, right on the left, fingers relaxed
    "dhyana": {**_relaxed(0.10), "spread": 1.0, "thumb": {"cmc": (2.0, 6.0, 5.0), "mcp": 5.0, "ip": 6.0}},
    # Y4d-7 (d): fingers wrapped round a heel, ankle, calf or toe, the thumb on the other side (hand holds the body)
    "grip": {"index": (0.55, 0.60, 0.40), "middle": (0.58, 0.62, 0.40), "ring": (0.60, 0.62, 0.40),
             "little": (0.62, 0.62, 0.40), "spread": 1.0, "thumb": {"cmc": (25.0, 45.0, 20.0), "mcp": 15.0, "ip": 15.0}},
    # Yoni p.429, the book's variation: middle, ring and little interlocked, index fingers straight, tips together,
    # thumbs out toward the body, pads together
    "yoni": {"index": (0.04, 0.03, 0.0), "middle": (0.62, 0.62, 0.30), "ring": (0.62, 0.62, 0.30),
             "little": (0.62, 0.62, 0.30), "thumb": {"cmc": (-40.0, 12.0, 0.0), "mcp": -8.0, "ip": -8.0}},
}
# written from solve_mudras() (python: hands.solve_mudras() inside Blender), 19.12.2026
HAND_POSES["jnana"] = {"index": (0.874, 0.989, 0.692), "middle": (0.06, 0.06, 0.04), "ring": (0.07, 0.07, 0.05),
                       "little": (0.08, 0.08, 0.06), "spread": 4.0,
                       "thumb": {"cmc": (19.8, 47.1, 25.0), "mcp": 8.0, "ip": 8.0}}
HAND_POSES["yoni"]["index"] = (0.178, 0.0, 0.0)
HAND_POSES["yoni"]["thumb"] = {"cmc": (-32.2, 65.0, 0.0), "mcp": 0.0, "ip": 0.0}
HAND_POSES["chin"] = HAND_POSES["jnana"]
# Hridaya, Bihar p.432 (solve_hridaya(), 19.12.2026): index tip at the root of the thumb, middle and ring tips on the
# thumb tip side by side, little straight; pads measured 0.0 mm apart in fk
HAND_POSES["hridaya"] = {"index": (0.809, 0.999, 0.699), "middle": (0.567, 0.675, 0.517),
                         "ring": (0.603, 0.649, 0.499), "little": (0.05, 0.05, 0.03), "spread": 4.0,
                         "thumb": {"cmc": (39.816, 42.332, 13.083), "mcp": 15.473, "ip": 17.123}}
# Face mudras, solved on the posed mannequin with YOGA_ASANAS hands/mudras.py --solve (19.12.2026): the finger pads
# on points of its own face (contacts measured 0-2 mm, see hands/renders/<id>/mudra.json)
# Nasagra, Bihar p.379 (right hand): index and middle on the eyebrow centre, thumb by the right nostril, ring by the
# left, little folded
HAND_POSES["nasagra"] = {'index': (0.332, 0.365, 0.232), 'middle': (0.336, 0.37, 0.235), 'ring': (0.564, 0.62, 0.395), 'little': (0.9, 0.99, 0.63), 'spread': -0.294, 'thumb': {'cmc': (13.71, 25.042, -0.299), 'mcp': 36.216, 'ip': 28.973}}
# Shanmukhi, Bihar p.447: thumbs on the ears, index on the eyes, middle on the nostrils, ring and little above and
# below the lips; elbows sideways, at most 0.18 m above the shoulders (little finger 5.9 mm off its point then)
HAND_POSES["shanmukhi"] = {'index': (0.145, 0.16, 0.101), 'middle': (0.228, 0.251, 0.16), 'ring': (0.294, 0.323, 0.206), 'little': (0.364, 0.4, 0.255), 'spread': -1.461, 'thumb': {'cmc': (-48.001, 26.591, -26.069), 'mcp': 60.0, 'ip': 48.0}}
# bhairavi (p.431) = dhyana hands, the left on top (placement only)
HAND_POSES["bhairavi"] = HAND_POSES["dhyana"]


def local_rotations(side, pose):
    """{bone: Euler (x, y, z) radians} in each bone's own frame; the right hand is mirrored (y and z negated)."""
    if isinstance(pose, str):
        pose = HAND_POSES[pose]
    pose = pose or {}
    m = 1 if side == "L" else -1
    sp = math.radians(pose.get("spread", 0.0))
    fan = {"index": -sp, "middle": 0.0, "ring": sp, "little": 1.6 * sp}
    out = {}
    for f in FINGERS:
        curls = pose.get(f, (0.0, 0.0, 0.0))
        for i, c in enumerate(curls):
            rz = fan[f] if i == 0 else 0.0
            out[f"{f}{i + 1}.{side}"] = (-math.radians(c * SEG_MAX[i]), 0.0, m * rz)
    t = pose.get("thumb", {})
    fl, pa, ro = t.get("cmc", (0.0, 0.0, 0.0))
    # thumb frame: Y along the thumb, Z = nail, X = Y x Z (outward and palm-ward): flex about X toward the pad (across
    # the palm, toward the fingers), palmar about Z toward X, roll about Y
    out["thumb1." + side] = (-math.radians(fl), m * math.radians(ro), -m * math.radians(pa))
    out["thumb2." + side] = (math.radians(t.get("mcp", 0.0)) * -1, 0.0, 0.0)
    out["thumb3." + side] = (math.radians(t.get("ip", 0.0)) * -1, 0.0, 0.0)
    return out


def fk(side, pose):
    """Posed bone matrices in hand-local space (the hand bone = identity). {bone: (4x4, length, radius)}"""
    rot = local_rotations(side, pose)
    rest = {b[0]: b for b in finger_bones(side)}
    P = {"hand." + side: Matrix.Identity(4)}
    Rr = {"hand." + side: Matrix.Identity(4)}
    out = {}
    for name, parent, M, L, r in finger_bones(side):
        rx, ry, rz = rot.get(name, (0, 0, 0))
        basis = Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
        P[name] = P[parent] @ (Rr[parent].inverted() @ M) @ basis
        Rr[name] = M
        out[name] = (P[name], L, rest[name][4])
    return out


def tip(F, bone):
    M, L, _ = F[bone]
    return M.translation + M.col[1].to_3d() * L


def apply_hand(arm, side, pose):
    """Set the finger bones of one hand on a posed armature (bones missing in an old .blend: nothing happens)."""
    pbs = arm.pose.bones
    for name, (rx, ry, rz) in local_rotations(side, pose).items():
        pb = pbs.get(name)
        if pb is None:
            return False
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Euler((rx, ry, rz), "XYZ").to_quaternion()
    return True


def reset_hands(arm):
    for name in BONE_NAMES:
        pb = arm.pose.bones.get(name)
        if pb is not None:
            pb.rotation_quaternion = (1, 0, 0, 0)


# ---------------------------------------------------------------- build (called by mannequin.py)

def add_bones(data, rest_frames):
    """In EDIT mode: finger bones under each hand bone. rest_frames = mannequin.rest_frames()."""
    for side in ("L", "R"):
        H = rest_frames["hand." + side][0]
        for name, parent, M, L, _ in finger_bones(side):
            W = H @ M
            eb = data.edit_bones.new(name)
            eb.head = W.translation
            eb.tail = W.translation + W.col[1].to_3d() * L
            eb.align_roll(W.col[2].to_3d())
            eb.parent = data.edit_bones[parent]
            eb.use_connect = False


def superquadric(nu=20, nv=12, e1=0.35, e2=0.45):
    """Unit rounded box (|x|,|y|,|z| <= 1) as bmesh: e1 vertical squareness, e2 horizontal."""
    import bmesh
    bm = bmesh.new()
    f = lambda w, e: math.copysign(abs(w) ** e, w)                          # noqa: E731
    rows = []
    for j in range(nv + 1):
        v = -math.pi / 2 + math.pi * j / nv
        if j in (0, nv):
            rows.append([bm.verts.new((0, 0, math.copysign(1, v)))])
            continue
        rows.append([bm.verts.new((f(math.cos(v), e1) * f(math.cos(2 * math.pi * i / nu), e2),
                                   f(math.cos(v), e1) * f(math.sin(2 * math.pi * i / nu), e2),
                                   f(math.sin(v), e1))) for i in range(nu)])
    for a, b in zip(rows, rows[1:]):
        if len(a) == 1:
            for i in range(nu):
                bm.faces.new((a[0], b[(i + 1) % nu], b[i]))
        elif len(b) == 1:
            for i in range(nu):
                bm.faces.new((a[i], a[(i + 1) % nu], b[0]))
        else:
            for i in range(nu):
                bm.faces.new((a[i], a[(i + 1) % nu], b[(i + 1) % nu], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_parts(part, rest_frames, MQ):
    """Wood for both hands. part(name, bm, matrix_world, bone) makes the object and parents it (mannequin.py)."""
    seg = 14
    for side in ("L", "R"):
        m = 1 if side == "L" else -1
        H = rest_frames["hand." + side][0]
        # palm: rounded slab, wider at the knuckles, slightly domed back; tapered by moving vertices along y
        bm = superquadric()
        P = PALM
        cy, hy = (P["y0"] + P["y1"]) / 2, (P["y1"] - P["y0"]) / 2
        for v in bm.verts:
            x, y, z = v.co
            t = (y + 1) / 2
            w = P["w0"] + (P["w1"] - P["w0"]) * t ** 0.7
            zz = z * P["t"] * (1.0 - 0.12 * (1 - t))
            v.co = V((m * (x * w + 0.001), cy + y * hy, P["z"] + zz + 0.002 * (1 - x * x)))
        part("Hand." + side, bm, H, "hand." + side)
        # thenar pad: the ball of the thumb under the thumb's metacarpal
        cmc, d, _, _, _ = THUMB_REST
        c = V((m * (cmc.x - 0.004), cmc.y + 0.018, cmc.z - 0.002))
        bm = MQ.lathe([(z * 1.0, r * 1.0) for z, r in MQ.ellipsoid_profile(10)], seg)
        for v in bm.verts:
            v.co = V((v.co.x * 0.016, v.co.y * 0.026, v.co.z * 0.0125))
        M = H @ Matrix.Translation(c) @ Matrix.Rotation(-m * math.atan2(d.x, d.y), 4, "Z")
        part("Hand." + side + ".Thenar", bm, M, "thumb1." + side)
        for name, parent, Mb, L, r in finger_bones(side):
            W = H @ Mb
            finger, idx = name.split(".")[0][:-1], int(name.split(".")[0][-1])
            label = f"Hand.{side}.{finger.capitalize()}.{idx}"
            last = idx == 3
            r_next = r * (0.93 if not last else 0.86)
            gap0 = r * 0.30
            length = L - gap0 - (r_next * 0.30 if not last else 0.0)
            prof = MQ.capsule_profile(length, r * 0.97, r_next * (0.95 if not last else 1.0), 0.05, n=6, cap=4)
            bm = MQ.lathe(prof, seg)
            a = W.translation + W.col[1].to_3d() * gap0
            # flatten the finger a little (wider than thick), nail side up
            for v in bm.verts:
                v.co = V((v.co.x * 1.08, v.co.y * 0.90, v.co.z))
            M = Matrix((W.col[0].to_3d(), -W.col[2].to_3d(), W.col[1].to_3d())).transposed().to_4x4()
            M.translation = a
            part(label, bm, M, name)
            bm = MQ.lathe([(z * r * 1.04, rr * r * 1.04) for z, rr in MQ.ellipsoid_profile(8)], seg)
            part(label + ".Knuckle", bm, Matrix.Translation(W.translation), name)


# ---------------------------------------------------------------- solving the mudra numbers (offline, plain python)

def seg_dist(p, a, b):
    """Distance from p to the segment a-b and the place along it (0..1)."""
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length, t


def tip_centre(F, bone):
    M, L, r = F[bone]
    return M.translation + M.col[1].to_3d() * (L - r * 0.9)


def grid_solve(make, ranges, cost, rounds=3, steps=9):
    """Minimise cost(fk) over make(*x) -> hand pose; ranges = [(lo, hi)]; grid, then finer grids around the best."""
    import itertools
    best = None
    rg = list(ranges)
    for _ in range(rounds):
        axes = [[lo + (hi - lo) * i / (steps - 1) for i in range(steps)] for lo, hi in rg]
        for x in itertools.product(*axes):
            c = cost(fk("L", make(*x)))
            if best is None or c < best[0]:
                best = (c, x)
        rg = [(max(lo, b - (hi - lo) / (steps - 1)), min(hi, b + (hi - lo) / (steps - 1)))
              for (lo, hi), b in zip(rg, best[1])]
    return best


def nelder_mead(f, x0, step, lo, hi, iters=3000, tol=1e-7):
    """Minimise f(x) over the box lo..hi (plain python, no scipy in Blender); x0, step, lo, hi are lists."""
    clamp = lambda x: [min(h, max(l, v)) for v, l, h in zip(x, lo, hi)]                # noqa: E731
    n_ = len(x0)
    pts = [clamp(list(x0))]
    for i in range(n_):
        p = list(x0)
        p[i] += step[i]
        pts.append(clamp(p))
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = sorted(range(n_ + 1), key=lambda i: vals[i])
        pts, vals = [pts[i] for i in order], [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = [sum(p[i] for p in pts[:-1]) / n_ for i in range(n_)]
        xr = clamp([c[i] + (c[i] - pts[-1][i]) for i in range(n_)])
        fr = f(xr)
        if fr < vals[0]:
            xe = clamp([c[i] + 2 * (c[i] - pts[-1][i]) for i in range(n_)])
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = clamp([c[i] + 0.5 * (pts[-1][i] - c[i]) for i in range(n_)])
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0]] + [clamp([pts[0][i] + 0.5 * (p[i] - pts[0][i]) for i in range(n_)]) for p in pts[1:]]
                vals = [vals[0]] + [f(p) for p in pts[1:]]
    i = min(range(n_ + 1), key=lambda k: vals[k])
    return vals[i], pts[i]


def restart_solve(f, x0, step, lo, hi, rounds=4):
    """Nelder-Mead restarted from its own best (escapes a collapsed simplex)."""
    best = (f(x0), list(x0))
    for _ in range(rounds):
        best = min(best, nelder_mead(f, best[1], step, lo, hi), key=lambda b: b[0])
    return best


def pad_gap(F, a, b):
    """Gap (m) between the tip pads of two finger bones (tip centres minus both radii)."""
    return (tip_centre(F, a) - tip_centre(F, b)).length - F[a][2] * 0.9 - F[b][2] * 0.9


def hridaya_pose(x):
    i1, i2, m1, m2, m3, r1, r2, r3, fl, pa, ro, mc, ip = x
    return {"index": (i1, i2, i2 * 0.7), "middle": (m1, m2, m3), "ring": (r1, r2, r3), "little": (0.05, 0.05, 0.03),
            "spread": 4.0, "thumb": {"cmc": (fl, pa, ro), "mcp": mc, "ip": ip}}


def solve_hridaya():
    """Bihar p.432: index tip at the root of the thumb (as jnana), middle and ring tips on the thumb tip side by side,
    little straight. Returns (cost, pose dict)."""
    def cost(x):
        F = fk("L", hridaya_pose(x))
        t = tip_centre(F, "index3.L")
        a, b = F["thumb2.L"][0].translation, F["thumb3.L"][0].translation
        d, u = seg_dist(t, a, b)
        want = F["index3.L"][2] * 0.86 + F["thumb2.L"][2] * 0.95
        c = abs(d - want) * 1000 + 3 * abs(u - 0.35)
        c += abs(pad_gap(F, "middle3.L", "thumb3.L")) * 1000 + abs(pad_gap(F, "ring3.L", "thumb3.L")) * 1000
        c += max(0.0, -pad_gap(F, "middle3.L", "ring3.L")) * 1000 + max(0.0, -pad_gap(F, "index3.L", "middle3.L")) * 1000
        return c
    j = HAND_POSES["jnana"]
    x0 = [j["index"][0], j["index"][1], 0.6, 0.7, 0.4, 0.6, 0.7, 0.4, *j["thumb"]["cmc"], 8.0, 8.0]
    st = [0.1, 0.1, 0.15, 0.15, 0.1, 0.15, 0.15, 0.1, 8, 8, 8, 8, 8]
    lo = [0.3, 0.3, 0, 0, 0, 0, 0, 0, -20, 0, -20, -10, -10]
    hi = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 60, 80, 60, 50, 50]
    c, x = restart_solve(cost, x0, st, lo, hi)
    p = hridaya_pose([round(v, 3) for v in x])
    p["index"] = tuple(round(v, 3) for v in p["index"])
    return round(c, 3), p


def solve_mudras():
    """Print the numbers for HAND_POSES (jnana: index tip on the inside of the thumb; yoni: tips on the mid-plane)."""
    out = {"hridaya": solve_hridaya()}
    # jnana / chin: thumb opposed a little, the index tip against the inside (index side) of the thumb's first phalanx,
    # near its root; the middle, ring and little straight and slightly apart
    def jn(c1, c2, pa, fl):
        return {"index": (c1, c2, c2 * 0.7), "middle": (0.06, 0.06, 0.04), "ring": (0.07, 0.07, 0.05),
                "little": (0.08, 0.08, 0.06), "spread": 4.0,
                "thumb": {"cmc": (fl, pa, 25.0), "mcp": 8.0, "ip": 8.0}}

    def jcost(F):
        t = tip_centre(F, "index3.L")
        a, b = F["thumb2.L"][0].translation, F["thumb3.L"][0].translation
        d, u = seg_dist(t, a, b)
        want = F["index3.L"][2] * 0.86 + F["thumb2.L"][2] * 0.95
        return abs(d - want) * 1000 + 3 * abs(u - 0.35) + 0.002 * abs(pa_pref(F))

    pa_pref = lambda F: 0.0                                                        # noqa: E731
    c, x = grid_solve(jn, [(0.3, 1.0), (0.3, 1.0), (0.0, 50.0), (-15.0, 30.0)], jcost)
    out["jnana"] = (round(c, 3), [round(v, 3) for v in x])
    # yoni: palms parallel 0.035 m apart; index pads and thumb pads on the mid-plane; thumbs out to the side (radial),
    # i.e. pointing up when the fingers point forward and down
    mid = -0.0225 - 0.0175

    def yo(c1, fl, pa):
        return {"index": (c1, 0.0, 0.0), "middle": (0.62, 0.62, 0.30), "ring": (0.62, 0.62, 0.30),
                "little": (0.62, 0.62, 0.30), "thumb": {"cmc": (fl, pa, 0.0), "mcp": 0.0, "ip": 0.0}}

    def ycost(F):
        ti, tt = tip_centre(F, "index3.L"), tip_centre(F, "thumb3.L")
        ri, rt = F["index3.L"][2], F["thumb3.L"][2]
        d = (tt - F["thumb1.L"][0].translation).normalized()
        return (abs(ti.z - (mid + ri)) + abs(tt.z - (mid + rt))) * 1000 + 10 * (1 - d.dot(V((0.94, -0.34, 0))))

    c, x = grid_solve(yo, [(0.0, 0.6), (-90.0, 10.0), (-40.0, 100.0)], ycost)
    out["yoni"] = (round(c, 3), [round(v, 3) for v in x])
    for k, v in out.items():
        print("SOLVED", k, v)
    return out


if __name__ == "__main__":
    import sys
    if "solve" in sys.argv:
        solve_mudras()
