"""Export the edited Blender oaks in metres relative to each collection origin."""

from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix


def game(v):
    return v.x, v.z, -v.y


out = {}
sites = {}
deps = bpy.context.evaluated_depsgraph_get()
for group in bpy.context.scene.collection.children:
    if "oak" not in group:
        continue
    number = group["oak"]
    key = ("garden" if group["foreground"] else "skyline") + str(number)
    if group["foreground"]:
        pos = game(group.instance_offset)
        sites[number] = (pos[0], pos[2], group["height"], group["radius"])
    per_mat = {"oak_bark": [], "twig": []}
    for ob in group.all_objects:
        if ob.type != "MESH" or ob.hide_render:
            continue
        evaluated = ob.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        xf = Matrix.Translation(-group.instance_offset) @ evaluated.matrix_world
        normal = xf.to_3x3().inverted().transposed()
        points = [game(xf @ v.co) for v in mesh.vertices]
        norms = [game((normal @ n.vector).normalized()) for n in mesh.corner_normals]
        coords = [(uv.uv.x, 1.0 - uv.uv.y) for uv in mesh.uv_layers.active.data]
        order = (0, 2, 1) if xf.is_negative else (0, 1, 2)
        for tri in mesh.loop_triangles:
            if tri.area < 1e-10:
                continue
            mat = mesh.materials[tri.material_index]
            per_mat[mat.name].append(
                [(*points[tri.vertices[i]], *norms[tri.loops[i]], *coords[tri.loops[i]]) for i in order]
            )
        evaluated.to_mesh_clear()
    for mat, faces in per_mat.items():
        assert faces, (key, mat)
        out[key + mat] = np.array(faces, dtype="f")
    print(group.name, *(len(a) for a in per_mat.values()))
assert len(sites) == 10 and len(out) == 30
out["sites"] = np.array([sites[i] for i in range(len(sites))])
cache = Path(__file__).resolve().parent / "cache"
cache.mkdir(exist_ok=True)
np.savez(cache / "trees.npz", **out)
