"""Moving parts for the guns, worked into the models export_prop.py writes.

Kite's slide comes off its frame, with a barrel for it to run back along. Jackal's pump sits
further up the magazine tube, for a longer stroke.

Run python3 tools/action.py at the project root, after export_prop.py. A finished model is left
alone.
"""
import json
import struct
from pathlib import Path

import numpy as np

PROPS = Path("vr/props")
# Kite. Everything above the rail is slide, except the barrel's end inside the muzzle bushing.
RAIL = .04335
BORE = .0563
BARREL = .0085
MUZZLE = -.1342
BREECH = -.06
# The bright ring at the muzzle in the texture: its middle and its radius.
STEEL = (.8565, .6705), .0325
# Jackal. How far the pump moves up the tube, and its whole stroke back to the receiver.
FORWARD = .05
STROKE = .092


class Model:
    def __init__(self, path):
        self.path = path
        data = path.read_bytes()
        size = struct.unpack("<I", data[12:16])[0]
        self.tree = json.loads(data[20:20+size])
        blob = data[28+size:]
        self.meshes = {}
        for mesh in self.tree["meshes"]:
            (part,) = mesh["primitives"]
            arrays = []
            for key, kind, width in [("POSITION", "<f4", 3), ("NORMAL", "<f4", 3), ("TEXCOORD_0", "<f4", 2), (None, "<u2", 3)]:
                accessor = self.tree["accessors"][part["attributes"][key] if key else part["indices"]]
                count = accessor["count"] * (width if key else 1)
                start = self.tree["bufferViews"][accessor["bufferView"]].get("byteOffset", 0)
                arrays.append(np.frombuffer(blob, kind, count, start).reshape(-1, width).copy())
            self.meshes[mesh["name"]] = arrays

    def node(self, name):
        (found,) = [n for n in self.tree["nodes"] if n["name"] == name]
        return found

    def move(self, name, z):
        spot = self.node(name).setdefault("translation", [0, 0, 0])
        spot[2] = round(spot[2] + z, 5)

    def save(self):
        blob = b""
        views, accessors, meshes = [], [], []
        for name, arrays in self.meshes.items():
            refs = []
            for i, a in enumerate(arrays):
                last = i == 3
                view = {"buffer": 0, "byteLength": a.nbytes, "byteOffset": len(blob), "target": 34963 if last else 34962}
                accessor = {"bufferView": len(views), "componentType": 5123 if last else 5126,
                            "count": a.size if last else len(a), "type": "SCALAR" if last else "VEC%d" % a.shape[1]}
                if i == 0:
                    accessor |= {"max": a.max(0).tolist(), "min": a.min(0).tolist()}
                refs.append(len(accessors))
                views.append(view)
                accessors.append(accessor)
                blob += a.tobytes()
                blob += b"\0" * (-len(blob) % 4)
            meshes.append({"name": name, "primitives": [{"attributes": dict(zip(["POSITION", "NORMAL", "TEXCOORD_0"], refs)), "indices": refs[3]}]})
        order = list(self.meshes)
        for node in self.tree["nodes"]:
            if "mesh" in node:
                node["mesh"] = order.index(node["name"])
        self.tree |= {"meshes": meshes, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
        text = json.dumps(self.tree, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob
        self.path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)


def pieces(at, faces):
    """Which connected piece each vertex belongs to. Vertices in one place count as one."""
    _, same = np.unique(np.round(at, 6), axis=0, return_inverse=True)
    label = same.ravel()
    while True:
        low = label.copy()
        np.minimum.at(low, faces.ravel(), np.repeat(label[faces].min(1), 3))
        # Share the lowest label between vertices in one place.
        best = np.full(same.max() + 1, len(at))
        np.minimum.at(best, same.ravel(), low)
        low = best[same.ravel()]
        if (low == label).all():
            return label
        label = low


def pick(arrays, wanted):
    """The part of a mesh made of the wanted vertices."""
    *points, faces = arrays
    new = np.cumsum(wanted) - 1
    return [p[wanted] for p in points] + [new[faces[wanted[faces[:, 0]]]].astype("<u2")]


def barrel(sides=24):
    turn = np.linspace(0, 2*np.pi, sides + 1)
    out = np.stack([np.cos(turn), np.sin(turn), 0*turn], 1)
    ends = [out*BARREL + (0, BORE, z) for z in (MUZZLE, BREECH)]
    (u, v), size = STEEL
    paint = [np.stack([u + size*r*np.cos(turn), v + size*r*np.sin(turn)], 1) for r in (.97, .9)]
    k = np.arange(sides)
    front, back = k, k + sides + 1
    faces = np.concatenate([np.stack([front, front + 1, back + 1], 1), np.stack([front, back + 1, back], 1)])
    return [np.concatenate(x).astype("<f4") for x in (ends, [out, out], paint)] + [faces.astype("<u2")]


def kite():
    model = Model(PROPS / "kite/visual.glb")
    if "Slide" in model.meshes:
        return print("Kite is done already")
    whole = model.meshes["Display"]
    at = whole[0]
    label = pieces(at, whole[3])
    slide = np.zeros(len(at), bool)
    for piece in np.unique(label):
        mine = label == piece
        low, high = at[mine].min(0), at[mine].max(0)
        # Rings in front of the slide's face and narrower than its bushing belong to the barrel.
        ring = high[2] < -.134 and high[0] < .0095
        slide[mine] = low[1] > RAIL and not ring
    frame, tube = pick(whole, ~slide), barrel()
    tube[3] = tube[3] + len(frame[0])
    model.meshes = {"Display": [np.concatenate(pair).astype(pair[0].dtype) for pair in zip(frame, tube)], "Slide": pick(whole, slide)}
    model.node("Display")["children"].append(len(model.tree["nodes"]))
    model.tree["nodes"].append({"name": "Slide", "mesh": 0})
    model.save()
    print("Kite: %d triangles in the slide, %d left" % (len(model.meshes["Slide"][3]), len(model.meshes["Display"][3])))


def jackal():
    model = Model(PROPS / "jackal/visual.glb")
    travel = model.node("Travel")["translation"]
    if travel[2] >= STROKE - .001:
        return print("Jackal is done already")
    model.meshes["Slider"][0][:, 2] -= FORWARD
    # The hand's grip on the pump and the collider round it go along.
    model.move("Secondary", -FORWARD)
    model.move("Bounds03", -FORWARD)
    was, travel[2] = travel[2], STROKE
    model.save()
    print("Jackal: the pump moves %d mm, up from %d" % (STROKE*1000, was*1000))


kite()
jackal()
