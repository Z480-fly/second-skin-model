#!/usr/bin/env python3
"""Second Skin knight, v15: regular Minecraft player sizes (head 8x8x8,
body 8x12x4, arms 4x12x4, legs 4x12x4), blindfold-only head (no helmet
parts), no cloth strips, purple hair, cat on the left shoulder with
eyelids and a cat_idle animation (tail wag + blink).

Geometry and texture come straight from v11 (files/base_v11.bbmodel);
only the helmet parts and cloth strips are removed and the cat rig is
added. Run with the pillow venv:
  /tmp/heicvenv/bin/python files/make_second_skin_knight.py
"""
import base64
import io
import json
import math
import os
import uuid

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "base_v11.bbmodel")

base = json.load(open(BASE))
base_elems = {e["name"]: e for e in base["elements"]}
tex_b64 = base["textures"][0]["source"].split(",", 1)[1]
old_img = Image.open(io.BytesIO(base64.b64decode(tex_b64))).convert("RGBA")
old_px = old_img.load()

FACES = ("north", "east", "south", "west", "up", "down")


def face_rect(u, v, dx, dy, dz, face):
    dx, dy, dz = int(round(dx)), int(round(dy)), int(round(dz))
    if face == "north":
        return (u + dz, v + dz, dx, dy)
    if face == "east":
        return (u, v + dz, dz, dy)
    if face == "south":
        return (u + dz + dx + dz, v + dz, dx, dy)
    if face == "west":
        return (u + dz + dx, v + dz, dz, dy)
    if face == "up":
        return (u + dz, v, dx, dz)
    if face == "down":
        return (u + dz + dx, v, dx, dz)
    raise ValueError(face)


# ---------- texture: v11 minus the removed parts ----------
new_img = old_img.copy()
new_px = new_img.load()
CLEAR = (0, 0, 0, 0)
DROP = ("helm_crest", "helm_brow_l", "helm_brow_r", "helm_side_l",
        "helm_side_r", "helm_jaw", "cloth_front", "cloth_back")
for name in DROP:
    e = base_elems[name]
    f, t = e["from"], e["to"]
    dx, dy, dz = t[0] - f[0], t[1] - f[1], t[2] - f[2]
    u, v = e["uv_offset"]
    for x in range(u, u + 2 * dx + 2 * dz):
        for y in range(v, v + dz + dy):
            new_px[x, y] = CLEAR

# ---------- new face: steel cowl, solid void blindfold, purple cloth mask ----------
H_ = (146, 156, 168, 255)
L_ = (104, 112, 124, 255)
M_ = (76, 82, 93, 255)
D_ = (57, 61, 70, 255)
K_ = (39, 42, 48, 255)
V_ = (10, 11, 14, 255)
P1_ = (134, 68, 165, 255)
P2_ = (95, 49, 124, 255)
P3_ = (60, 35, 80, 255)

HEAD_FRONT_ROWS = [
    "HLMMMMLH",
    "MDMMMMDM",
    "DDMPPMDD",
    "DKDDDDKD",
    "VVVVVVVV",
    "VVVVVVVV",
    "MKPPPPKM",
    "DKPDDPKD",
]
HEAD_SYM = {"H": H_, "L": L_, "M": M_, "D": D_, "K": K_, "V": V_,
            "P": P1_, "Q": P2_, "R": P3_}

# head box UV starts at (0, 0), 8x8x8:
# north (8,8) 8x8, east (0,8) 8x8, south (24,8) 8x8, west (16,8) 8x8
for fy in range(8):
    for fx in range(8):
        row = HEAD_FRONT_ROWS[fy].replace("Q", "P")
        new_px[8 + fx, 8 + fy] = HEAD_SYM[row[fx]]


def side_px(fx, fy):
    if fy in (4, 5):
        return V_
    if fy == 6:
        return (P1_, P2_, P1_, P3_, P2_, P1_, P2_, P3_)[fx]
    if fy == 7:
        return (P2_, P3_, P2_, P1_, P3_, P2_, P3_, P1_)[fx]
    if fy == 0:
        return L_ if fx == 0 else M_
    if fy == 1:
        return M_ if fx == 0 else D_
    if fy == 2:
        return D_ if fx % 2 else M_
    if fy == 3:
        return K_ if fx % 2 else D_
    return D_


for fy in range(8):
    for fx in range(8):
        c = side_px(fx, fy)
        new_px[0 + fx, 8 + fy] = c    # east
        new_px[16 + fx, 8 + fy] = c   # west


# ---------- elements: v11 geometry minus dropped parts ----------
NS = uuid.UUID("6b3f7d2e-6a11-4c2b-9d0e-2f7a5c1b8e44")
elems = []
for e in base["elements"]:
    if e["name"] in DROP:
        continue
    elems.append(json.loads(json.dumps(e)))

# ---------- cat eyelids (hidden inside the head, slide out to blink) ----------
# v11 cat head: from [5,30,-2] to [8,33,1]; eye pixels are on the north face
# at rows 1 (y31..32), columns 0 (x5..6) and 2 (x7..8).
LID_UV = [50, 8, 54, 12]
for x in range(50, 54):
    for y in range(8, 12):
        new_px[x, y] = (46, 38, 36, 255)
for side, x0, x1 in (("lid_l", 5, 6), ("lid_r", 7, 8)):
    eid = str(uuid.uuid5(NS, side))
    faces = {f: {"uv": LID_UV, "texture": 0} for f in FACES}
    elems.append({
        "name": side, "box_uv": False, "render_order": "default",
        "locked": False, "export": True, "scope": 0,
        "allow_mirror_modeling": True,
        "from": [x0, 31, -1.9], "to": [x1, 32, -1.6],
        "autouv": 0, "color": 3, "origin": [0, 0, 0],
        "faces": faces, "type": "cube", "uuid": eid,
    })


# ---------- character detail: extra cubes with small painted patches ----------
# palette (same steel / purple as the base texture)
DL_ = (146, 156, 168, 255)
DM_ = (104, 112, 124, 255)
DD_ = (76, 82, 93, 255)
DK_ = (57, 61, 70, 255)
DB_ = (39, 42, 48, 255)
DP1 = (134, 68, 165, 255)
DP2 = (95, 49, 124, 255)
DP3 = (60, 35, 80, 255)
G1_ = (232, 198, 98, 255)
G2_ = (168, 128, 48, 255)

PATCH = {
    "chest": (56, 16, [
        "LMMMML",
        "MDDDDM",
        "DPMMPD",
        "DMPPMD",
        "DPMMPD",
        "MDDDDM",
        "KDDDDK",
    ]),
    "cowl": (56, 24, [
        "PQPR",
        "QRQP",
        "PRQR",
        "RPQR",
    ]),
    "belt": (60, 24, [
        "LMML",
        "MDDM",
        "MPPM",
        "DKKD",
    ]),
    "boot": (56, 28, [
        "MDDM",
        "DKKD",
        "KKKK",
        "LKKL",
    ]),
    "bracer": (60, 28, [
        "LMML",
        "MDDM",
        "DPPD",
        "MDDM",
    ]),
    "buckle": (34, 48, [
        "GP",
        "PG",
    ]),
    "collar": (36, 50, [
        "PQPR",
        "QRQP",
    ]),
    "knee": (34, 52, [
        "LMML",
        "MDDM",
        "MDDM",
        "KDDK",
    ]),
    "bell": (38, 54, [
        "Gg",
        "gG",
    ]),
    "solid": (36, 56, [
        "DD",
        "DD",
    ]),
}
PCOL = {"L": DL_, "M": DM_, "D": DD_, "K": DK_, "B": DB_,
        "P": DP1, "Q": DP2, "R": DP3, "G": G1_, "g": G2_}
for pname, (pu, pv, rows) in PATCH.items():
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            new_px[pu + rx, pv + ry] = PCOL[ch]


def art_rect(name):
    u, v, rows = PATCH[name]
    return [u, v, u + len(rows[0]), v + len(rows)]


def add_detail(name, frm, to, main_art, side_art=None, main_faces=("north", "south")):
    eid = str(uuid.uuid5(NS, "detail_" + name))
    side_uv = art_rect(side_art or "solid")
    main_uv = art_rect(main_art)
    faces = {}
    for f in FACES:
        faces[f] = {"uv": list(main_uv if f in main_faces else side_uv), "texture": 0}
    elems.append({
        "name": name, "box_uv": False, "render_order": "default",
        "locked": False, "export": True, "scope": 0,
        "allow_mirror_modeling": True,
        "from": frm, "to": to, "autouv": 0, "color": 2,
        "origin": [0, 0, 0], "uv_offset": [0, 0],
        "faces": faces, "type": "cube", "uuid": eid,
    })


# chest plate with purple sigil
add_detail("chest_plate", [-3, 15, -2.35], [3, 22, -2.0], "chest", "solid")
# purple cowl around the neck base
add_detail("cowl_front", [-4.2, 22.3, -2.6], [4.2, 23.8, -2.0], "cowl", None, FACES)
add_detail("cowl_back", [-4.2, 22.3, 2.0], [4.2, 23.8, 2.6], "cowl", None, FACES)
# belt and buckle
add_detail("belt_front", [-4.15, 11.6, -2.25], [4.15, 13.0, -2.0], "belt", "solid")
add_detail("belt_back", [-4.15, 11.6, 2.0], [4.15, 13.0, 2.25], "belt", "solid")
add_detail("belt_left", [-4.3, 11.6, -2.0], [-4.0, 13.0, 2.0], "belt", None, FACES)
add_detail("belt_right", [4.0, 11.6, -2.0], [4.3, 13.0, 2.0], "belt", None, FACES)
add_detail("buckle", [-0.9, 11.4, -2.45], [0.9, 13.2, -2.25], "buckle", None, FACES)
# knee guards
add_detail("knee_r", [-3.8, 4.6, -2.3], [-0.2, 7.2, -2.0], "knee", "solid")
add_detail("knee_l", [0.2, 4.6, -2.3], [3.8, 7.2, -2.0], "knee", "solid")
# boots
add_detail("boot_r", [-4.25, 0, -2.45], [0, 2.3, 2.45], "boot", None, FACES)
add_detail("boot_l", [0, 0, -2.45], [4.25, 2.3, 2.45], "boot", None, FACES)
# bracers
add_detail("bracer_r", [-8.3, 12.0, -2.3], [-3.7, 15.0, 2.3], "bracer", None, FACES)
add_detail("bracer_l", [3.7, 12.0, -2.3], [8.3, 15.0, 2.3], "bracer", None, FACES)
# side hair locks framing the face
add_detail("hair_side_l", [-4.5, 24, 3.2], [-3.8, 30, 4.6], "cowl", None, FACES)
add_detail("hair_side_r", [3.8, 24, 3.2], [4.5, 30, 4.6], "cowl", None, FACES)
# cat collar and bell
add_detail("cat_collar", [4.9, 29.9, -2.05], [8.1, 30.6, 1.6], "collar", None, FACES)
add_detail("cat_bell", [6.2, 29.3, -2.45], [6.8, 29.9, -2.05], "bell", None, FACES)

eids = {e["name"]: e["uuid"] for e in elems}

# ---------- groups ----------
TAIL_GROUP_UUID = str(uuid.uuid5(NS, "group_cat_tail"))
LIDS_GROUP_UUID = str(uuid.uuid5(NS, "group_cat_lids"))
tail_group = {
    "name": "cat_tail", "origin": [8.5, 27.5, 1.5], "rotation": [0, 0, 0],
    "color": 0, "export": True, "uuid": TAIL_GROUP_UUID, "isOpen": False,
    "locked": False, "visibility": True, "autouv": 0,
    "children": [eids["cat_tail1"], eids["cat_tail2"]],
}
lids_group = {
    "name": "cat_lids", "origin": [6.5, 31.5, -1.75], "rotation": [0, 0, 0],
    "color": 3, "export": True, "uuid": LIDS_GROUP_UUID, "isOpen": False,
    "locked": False, "visibility": True, "autouv": 0,
    "children": [eids["lid_l"], eids["lid_r"]],
}
outliner = []
groups_placed = False
for e in elems:
    n = e["name"]
    if n.startswith("cat_tail") or n.startswith("lid_"):
        if not groups_placed:
            outliner.extend([tail_group, lids_group])
            groups_placed = True
    else:
        outliner.append(e["uuid"])


# ---------- animation: one keyframe per time, one data point each ----------
def kf(channel, time, x, y, z, uid):
    return {
        "channel": channel, "uuid": str(uuid.uuid5(NS, uid)),
        "time": time, "color": -1, "interpolation": "linear",
        "data_points": [{"x": str(x), "y": str(y), "z": str(z)}],
    }


tail_kfs = []
for i, t in enumerate([0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]):
    y = [0, -40, 0, 40, 0, -40, 0, 40, 0][i]
    tail_kfs.append(kf("rotation", t, 0, y, 0, f"tailwag_{i}"))

lid_kfs = []
for i, (t, z) in enumerate([(0.0, 0), (3.2, 0), (3.25, -0.42),
                            (3.45, -0.42), (3.5, 0), (4.0, 0)]):
    lid_kfs.append(kf("position", t, 0, 0, z, f"blink_{i}"))

cat_idle = {
    "uuid": str(uuid.uuid5(NS, "anim_cat_idle")),
    "name": "animation.second_skin_knight.cat_idle",
    "loop": "loop", "override": False, "length": 4, "snapping": 20,
    "selected": True, "saved": True, "path": "", "scope": 0,
    "snd_event": "", "anim_time_update": "", "blend_weight": "",
    "start_delay": "", "loop_delay": "",
    "animators": {
        TAIL_GROUP_UUID: {
            "name": "cat_tail", "type": "bone", "rotation_global": False,
            "keyframes": tail_kfs,
        },
        LIDS_GROUP_UUID: {
            "name": "cat_lids", "type": "bone", "rotation_global": False,
            "keyframes": lid_kfs,
        },
    },
}

# ---------- save skin png ----------
skin_path = os.path.join(ROOT, "second_skin_knight_skin_64.png")
new_img.save(skin_path)
px = new_img.load()

# ---------- bbmodel ----------
skin_b64 = base64.b64encode(open(skin_path, "rb").read()).decode()
bb = json.loads(json.dumps(base))
bb["elements"] = elems
bb["groups"] = []
bb["outliner"] = outliner
bb["animations"] = [cat_idle]
bb["textures"][0]["source"] = "data:image/png;base64," + skin_b64
bb_path = os.path.join(ROOT, "second_skin_knight.bbmodel")
with open(bb_path, "w") as f:
    json.dump(bb, f, separators=(",", ":"))

# ---------- software preview ----------
def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def vnorm(a):
    l = math.sqrt(vdot(a, a))
    return (a[0] / l, a[1] / l, a[2] / l)


PFACES = {
    "north": ((0, 0, -1), lambda x0, y0, z0, x1, y1, z1: (
        (x0, y1, z0), (x1, y1, z0), (x0, y0, z0))),
    "south": ((0, 0, 1), lambda x0, y0, z0, x1, y1, z1: (
        (x1, y1, z1), (x0, y1, z1), (x1, y0, z1))),
    "east": ((1, 0, 0), lambda x0, y0, z0, x1, y1, z1: (
        (x1, y1, z1), (x1, y1, z0), (x1, y0, z1))),
    "west": ((-1, 0, 0), lambda x0, y0, z0, x1, y1, z1: (
        (x0, y1, z0), (x0, y1, z1), (x0, y0, z0))),
    "up": ((0, 1, 0), lambda x0, y0, z0, x1, y1, z1: (
        (x0, y1, z0), (x1, y1, z0), (x0, y1, z1))),
    "down": ((0, -1, 0), lambda x0, y0, z0, x1, y1, z1: (
        (x0, y0, z1), (x1, y0, z1), (x0, y0, z0))),
}
SHADE = {"north": 0.96, "east": 0.84, "south": 0.80, "west": 0.72,
         "up": 1.06, "down": 0.55}
VISIBLE = [e for e in elems if not e["name"].startswith("lid_")]


def render(cam_dir, pw, ph):
    cam = vnorm(cam_dir)
    right = vnorm(vcross(cam, (0, 1, 0)))
    up = vcross(right, cam)
    if up[1] < 0:
        up = (-up[0], -up[1], -up[2])
        right = (-right[0], -right[1], -right[2])

    quads = []
    for e in VISIBLE:
        x0, y0, z0 = e["from"]
        x1, y1, z1 = e["to"]
        for f, (nrm, corners) in PFACES.items():
            if vdot(nrm, cam) <= 0.001:
                continue
            A, B, D = corners(x0, y0, z0, x1, y1, z1)
            u1, v1, u2, v2 = e["faces"][f]["uv"]
            tx0, ty0 = min(u1, u2), min(v1, v2)
            tw, th = abs(u2 - u1), abs(v2 - v1)
            if tw <= 0 or th <= 0:
                continue
            E = (B[0] + D[0] - A[0], B[1] + D[1] - A[1], B[2] + D[2] - A[2])
            depth = min(vdot(A, cam), vdot(B, cam), vdot(D, cam), vdot(E, cam))
            quads.append((depth, A, B, D, tx0, ty0, tw, th, SHADE[f]))
    quads.sort(key=lambda q: q[0])

    xs0, ys0 = [], []
    for e in VISIBLE:
        for x in (e["from"][0], e["to"][0]):
            for y in (e["from"][1], e["to"][1]):
                for z in (e["from"][2], e["to"][2]):
                    xs0.append(vdot((x, y, z), right))
                    ys0.append(vdot((x, y, z), up))
    minx, maxx, miny, maxy = min(xs0), max(xs0), min(ys0), max(ys0)
    margin = 18.0
    scale = min((pw - 2 * margin) / (maxx - minx),
                (ph - 2 * margin) / (maxy - miny))
    cx = pw / 2.0 - (minx + maxx) / 2.0 * scale
    cy = ph / 2.0 + (miny + maxy) / 2.0 * scale
    canvas = [[(18, 13, 24, 255) for _ in range(pw)] for _ in range(ph)]

    def proj(p):
        return (cx + vdot(p, right) * scale, cy - vdot(p, up) * scale)

    for depth, A, B, D, tx0, ty0, tw, th, shade in quads:
        ax, ay = proj(A)
        bx, by = proj(B)
        dx2, dy2 = proj(D)
        e1x, e1y = bx - ax, by - ay
        e2x, e2y = dx2 - ax, dy2 - ay
        det = e1x * e2y - e1y * e2x
        if abs(det) < 1e-9:
            continue
        xs = [ax, bx, dx2, bx + dx2 - ax]
        ys = [ay, by, dy2, by + dy2 - ay]
        for py in range(max(0, int(min(ys))), min(ph, int(max(ys)) + 2)):
            for pxx in range(max(0, int(min(xs))), min(pw, int(max(xs)) + 2)):
                qx, qy = pxx + 0.5 - ax, py + 0.5 - ay
                lu = (qx * e2y - qy * e2x) / det
                lv = (qy * e1x - qx * e1y) / det
                if 0.0 <= lu < 1.0 and 0.0 <= lv < 1.0:
                    tx = tx0 + min(tw - 1, int(lu * tw))
                    ty = ty0 + min(th - 1, int(lv * th))
                    c = px[tx, ty]
                    a = c[3] / 255.0
                    if a <= 0.0:
                        continue
                    bg = canvas[py][pxx]
                    canvas[py][pxx] = (
                        int(bg[0] + (min(255, int(c[0] * shade)) - bg[0]) * a),
                        int(bg[1] + (min(255, int(c[1] * shade)) - bg[1]) * a),
                        int(bg[2] + (min(255, int(c[2] * shade)) - bg[2]) * a),
                        255)
    return canvas


PW, PH = 400, 470
views = [
    render((1.0, 0.75, -1.25), PW, PH),
    render((0.0, 0.30, -1.0), PW, PH),
    render((1.0, 0.35, -0.10), PW, PH),
    render((-1.0, 0.75, 1.25), PW, PH),
]
preview = Image.new("RGBA", (PW * 2, PH * 2), (0, 0, 0, 255))
ppx = preview.load()
for idx, view in enumerate(views):
    ox = (idx % 2) * PW
    oy = (idx // 2) * PH
    for yy in range(PH):
        for xx in range(PW):
            dx3 = xx - PW / 2.0
            dy3 = yy - PH * 0.52
            d = math.sqrt(dx3 * dx3 + dy3 * dy3) / (PW * 0.62)
            g = max(0.0, 1.0 - d)
            bg = view[yy][xx]
            if bg == (18, 13, 24, 255):
                t = 0.55 * g * g
                bg = (int(18 + (66 - 18) * t), int(13 + (44 - 13) * t),
                      int(24 + (120 - 24) * t), 255)
            ppx[ox + xx, oy + yy] = bg
prev_path = os.path.join(ROOT, "second_skin_knight_preview.png")
preview.save(prev_path)

print("wrote", skin_path, bb_path, prev_path)
print("cubes:", len(elems), "names:", [e["name"] for e in elems])
