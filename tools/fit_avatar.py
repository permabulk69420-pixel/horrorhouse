"""Fit the Skatepark avatar to static scenery props. Offline, pure visual skinning.

Run from the project root with Python, NumPy and SciPy. The input meshes and
their marker transforms are read-only. Only the avatar pose library changes.
Name props to fit just those and keep the rest of the library.
"""

import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

BASE = Path("vr")
JOINTS = (
    "thumb1 thumb2 thumb3 index1 index2 index3 middle1 middle2 middle3 "
    "ring1 ring2 ring3 pinky0 pinky1 pinky2 pinky3"
).split()


class GLB:
    """Read the uncompressed, tightly packed glTF accessors used in this project."""

    def __init__(self, path, mesh_name=None):
        with open(path, "rb") as f:
            magic, version, _, size, kind = struct.unpack("<4s3I4s", f.read(20))
            assert magic == b"glTF" and version == 2 and kind == b"JSON"
            self.doc = json.loads(f.read(size))
            size, kind = struct.unpack("<I4s", f.read(8))
            assert kind == b"BIN\0"
            self.bin = f.read(size)
        self.nodes = self.doc["nodes"]
        mesh_id = 0
        if mesh_name:
            node = next(n for n in self.nodes if n["name"] == mesh_name)
            # The supplied GLBs store these vertices directly in the parent
            # marker space. Don't silently fit a transformed mesh as-is.
            assert not {"translation", "rotation", "scale", "matrix"}.intersection(node)
            mesh_id = node["mesh"]
        primitive = self.doc["meshes"][mesh_id]["primitives"][0]
        self.attr = primitive["attributes"]
        self.faces = self.array(primitive["indices"]).reshape(-1, 3)
        self.v = self.array(self.attr["POSITION"]).astype(float)

    def array(self, i):
        a = self.doc["accessors"][i]
        b = self.doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in b and "sparse" not in a
        dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        start = b.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(self.bin, dtype, a["count"] * width, start).reshape(-1, width)


class Surface:
    """Local signed distance grid. Rasterize oriented crossings into X columns.

    Winding counts keep overlapping decorative meshes solid. Coordinates in
    the optimizer are millimetres for consistent tolerances on small seams.
    """

    step = 1.4
    center = np.array([54, 88, 88])

    def __init__(self, mesh, marker):
        origin = next(n for n in mesh.nodes if n["name"] == marker).get("translation", [0, 0, 0])
        pts = (mesh.v - origin) * (1000 / self.step) + self.center
        counts = np.zeros(self.center * 2 + 1, np.int16)
        for p, q, r in pts[mesh.faces]:
            u = q - p
            v = r - p
            det = u[1] * v[2] - u[2] * v[1]
            if abs(det) < 1.0e-8:
                continue
            lo = np.maximum(0, np.ceil(np.minimum(np.minimum(p, q), r)).astype(int))
            hi = np.minimum(self.center * 2, np.floor(np.maximum(np.maximum(p, q), r)).astype(int))
            if lo[1] > hi[1] or lo[2] > hi[2]:
                continue
            y, z = np.mgrid[lo[1] : hi[1] + 1, lo[2] : hi[2] + 1]
            b = ((y - p[1]) * v[2] - (z - p[2]) * v[1]) / det
            c = ((z - p[2]) * u[1] - (y - p[1]) * u[2]) / det
            inside = (b >= 0) & (c >= 0) & (b + c <= 1.0)
            x = np.ceil(p[0] + b[inside] * u[0] + c[inside] * v[0]).astype(int)
            counts[x, y[inside], z[inside]] += 1 if det < 0 else -1
        inside = counts.cumsum(axis=0) > 0
        assert inside.any()
        dist = distance_transform_edt(~inside) - distance_transform_edt(inside)
        self.sdf = gaussian_filter(dist * self.step, 0.9)

    def sample(self, p):
        return map_coordinates(self.sdf, (p / self.step + self.center).T, order=1, mode="nearest")


class Avatar(GLB):
    def __init__(self, side):
        super().__init__(BASE / "hands" / (side + "Hand.glb"))
        skin = self.doc["skins"][0]
        count = len(skin["joints"])
        assert skin["joints"] == list(range(count))
        prefix = "b_" + side[0].lower() + "_"
        names = [n["name"] for n in self.nodes]
        self.bones = [names.index(prefix + k) for k in JOINTS]
        self.local = np.tile(np.eye(4), (count, 1, 1))
        self.parents = []
        for i, n in enumerate(self.nodes[:count]):
            self.local[i, :3, 3] = n.get("translation", [0, 0, 0])
            self.local[i, :3, :3] = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).as_matrix()
            for j in n.get("children", []):
                assert j > i
                self.parents.append((j, i))
        self.parents.sort()
        self.bind = self.array(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.offset = np.linalg.inv(self.bind[names.index(prefix + "grip")])[:3, 3]
        self.side = 1 if side == "Right" else -1
        self.basis = Rotation.from_euler("z", -self.side * np.pi / 2).as_matrix()
        self.clip = []
        for label in ("Open", "Grip", "Fist"):
            clip = next(c for c in self.doc["animations"] if c["name"] == label)
            by_id = {
                t["target"]["node"]: self.array(clip["samplers"][t["sampler"]]["output"])[-1]
                for t in clip["channels"]
                if t["target"]["path"] == "rotation"
            }
            quats = np.array([by_id[j] for j in self.bones], float)
            if self.clip:
                quats[(quats * self.clip[-1]).sum(1) < 0] *= -1
            self.clip.append(quats)
        self.clip = np.stack(self.clip)
        self.ar = np.arange(len(JOINTS))
        # Precombine weights and bind matrices for linear blend skinning.
        slots = self.array(self.attr["JOINTS_0"])
        weights = self.array(self.attr["WEIGHTS_0"])
        weights = weights / weights.sum(1, keepdims=True)
        self.weights = np.zeros((len(slots), count))
        for j in range(4):
            self.weights[np.arange(len(slots)), slots[:, j]] += weights[:, j]
        self.v4 = np.column_stack((self.v, np.ones(len(self.v))))
        dominant = slots[np.arange(len(slots)), weights.argmax(1)]
        self.groups = [np.where(dominant == i)[0] for i in [0] + self.bones if (dominant == i).sum() > 4]

    def skin(self, bend):
        seg = (bend > 0.65).astype(int)
        t = np.where(seg, (bend - 0.65) / 0.35, bend / 0.65)
        a = self.clip[seg, self.ar]
        b = self.clip[seg + 1, self.ar]
        angle = np.arccos(np.clip((a * b).sum(1), 0, 1 - 1.0e-9))
        q = a * np.sin((1 - t) * angle)[:, None] + b * np.sin(t * angle)[:, None]
        w = self.local.copy()
        w[self.bones, :3, :3] = Rotation.from_quat(q).as_matrix()
        for j, i in self.parents:
            w[j] = w[i] @ w[j]
        matrices = (w @ self.bind)[:, :3, :].reshape(len(w), 12)
        verts = np.einsum("ijk,ik->ij", (self.weights @ matrices).reshape(-1, 3, 4), self.v4)
        return (verts - self.offset) @ self.basis.T * 1000


def solve(avatar, surface, seed, starts, mirrored=None, wrist=None):
    offset, rotation, flex = seed
    side = avatar.side
    shift = np.array(offset) * [side, 1, 1]
    rot = Rotation.from_euler("xyz", np.array(rotation) * [1, side, side])
    initial = np.repeat(flex, [3, 3, 3, 3, 4])

    def transform(a):
        return Rotation.from_rotvec(a[3:6]) * rot

    def distance(a):
        v = transform(a).apply(avatar.skin(a[6:])) + a[:3]
        # Check the middle of each triangle too. The hands have sparse topology.
        mid = v[avatar.faces].mean(axis=1)
        return surface.sample(np.vstack((v, mid)))

    rest_wrist = -avatar.basis @ avatar.offset * 1000

    def residual(a):
        dist = distance(a)
        # Surface contact alone leaves the hand free to roll around a long
        # prop. Give the avatar wrist a soft, mirrored first-person target.
        alignment = []
        if wrist is not None:
            joint = transform(a).apply(rest_wrist) + a[:3]
            alignment = (joint - np.array(wrist) * [side, 1, 1]) * .65
        # Avoid intersections while retaining believable contact at the pads.
        contact = np.array([np.partition(dist[g], 3)[:4].mean() for g in avatar.groups])
        return np.concatenate(
            (
                np.minimum(dist - 0.45, 0),
                alignment,
                0.68 * np.maximum(contact - 1.45, 0),
                (a[:3] - shift) * 0.28,
                a[3:6] * 13,
                (a[6:] - initial) * 12,
            )
        )

    start = np.r_[shift, np.zeros(3), initial]
    low = np.r_[shift - 19, [-0.47] * 3, np.maximum(initial - 0.34, 0.02)]
    high = np.r_[shift + 19, [0.47] * 3, np.minimum(initial + 0.26, 0.99)]
    options = []
    if mirrored:
        x = start.copy()
        x[:3] = np.array(mirrored["offset"]) * [-1000, 1000, 1000]
        r = Rotation.from_quat(np.array(mirrored["rotation"]) * [1, -1, -1, 1])
        x[3:6] = (r * rot.inv()).as_rotvec()
        x[6:] = list(mirrored["flex"].values())
        options.append(
            least_squares(residual, np.clip(x, low, high), bounds=(low, high), x_scale="jac", max_nfev=64)
        )
    for delta in starts:
        x = start.copy()
        x[:3] += np.array(delta[:3]) * [side, 1, 1]
        x[6:] += np.repeat(delta[3:], [3, 3, 3, 3, 4])
        fit = least_squares(residual, x, bounds=(low, high), x_scale="jac", max_nfev=48, ftol=2e-5)
        options.append(fit)
        if np.min(distance(fit.x)) > -1.8:
            break
    fit = min(options, key=lambda f: f.cost)
    a = fit.x
    for label, x in [("start", start), ("result", a)]:
        d = distance(x)
        print(
            label, "intersections", int((d < -0.75).sum()), "worst mm", round(float(-d.min()), 2), end="   "
        )
    print(flush=True)
    return -distance(a).min(), {
        "offset": (a[:3] / 1000).round(6).tolist(),
        "rotation": transform(a).as_quat().round(7).tolist(),
        "flex": dict(zip(JOINTS, a[6:].round(5).tolist())),
    }


if __name__ == "__main__":
    avatars = {k: Avatar(k) for k in ("Left", "Right")}
    # Original GLBs with embedded maps and an authored grip at the origin.
    imports = {"rill": ("Rill-04.glb", "Housing"), "kestrel": ("Kestrel-07.glb", "Kestrel_Art")}
    finds = ("rounds", "shells", "bandage", "beans", "mag", "shell")
    only = sys.argv[1:]
    library = json.loads((BASE / "poses.json").read_text()) if only else {}
    for name, marker, seed in [
        ("jackal", "Primary", ([6, 9, -6], [-0.60, 0.28, 0], [0.68, 0.33, 0.679, 0.713, 0.739])),
        ("jackal", "Secondary", ([0, -6, 0], [-np.pi / 2, 0, -np.pi / 2], [0.62, 0.64, 0.657, 0.673, 0.699])),
        ("kite", "Primary", ([2, -5, 2], [-0.10, 0, 0], [0.712, 0.696, 0.772, 0.783, 0.792])),
        ("rill", "Primary", ([13, -9, 11], [-1.17, -.16, -.93], [0.71, 0.79, 0.81, 0.83, 0.84])),
        ("kestrel", "Primary", ([13, -9, 9], [-1.17, -.16, -.98], [0.71, 0.76, 0.78, 0.80, 0.82])),
        ("rounds", "Primary", ([14, -8, 26], [-0.10, 0, 0], [0.46, 0.40, 0.42, 0.44, 0.48])),
        ("shells", "Primary", ([20, -8, 26], [-0.10, 0, 0], [0.42, 0.38, 0.40, 0.42, 0.46])),
        ("bandage", "Primary", ([20, -8, 24], [-0.10, 0, 0], [0.46, 0.46, 0.48, 0.50, 0.54])),
        ("beans", "Primary", ([26, -8, 30], [-0.10, 0, 0], [0.40, 0.38, 0.40, 0.42, 0.46])),
        ("mag", "Primary", ([4, -5, 8], [-0.10, 0, 0], [0.62, 0.62, 0.70, 0.74, 0.76])),
        ("shell", "Primary", ([12, 6, 22], [-0.10, 0, 0], [0.62, 0.60, 0.72, 0.78, 0.80])),
    ]:
        if only and name not in only:
            continue
        source, mesh = imports.get(name, ("visual.glb", None))
        if name in ("kite", "jackal"):
            mesh = "Slider" if marker == "Secondary" else "Display"
        folder = BASE / "props" / name
        if name in finds:
            folder, source, mesh = BASE / "props" / "finds", name + ".glb", "Display"
        geometry = GLB(folder / source, mesh)
        surface = Surface(geometry, "Grip_Primary" if name in imports else marker)
        wrist = (64, -9, 51) if name in imports else None
        records = []
        for side, avatar in avatars.items():
            print(name, marker, side, end=" ", flush=True)
            records.append(
                solve(
                    avatar,
                    surface,
                    seed,
                    [
                        [0] * 8,
                        [4, -4, 4, -0.16, -0.17, -0.13, -0.10, -0.11],
                        [6, -8, -7, -0.12, -0.23, -0.099, -0.14, -0.17],
                    ],
                    wrist=wrist,
                )
            )
        if max(entry[0] for entry in records) > 2.0:
            bad = int(records[1][0] > records[0][0])
            other = records[1 - bad][1]
            retry = solve(list(avatars.values())[bad], surface, seed, [], other, wrist)
            if retry[0] < records[bad][0]:
                records[bad] = retry
        library.setdefault(name, {})[marker] = [pose for _, pose in records]
    (BASE / "poses.json").write_text(json.dumps(library, indent=2) + "\n")
