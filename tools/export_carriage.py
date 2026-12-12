"""Read the editable, bevelled Blender meshes, lamps and collision proxies."""

import json
from pathlib import Path
import bpy
from mathutils import Matrix, Vector


def game(v):
    return v.x, v.z, -v.y


out = {}
deps = bpy.context.evaluated_depsgraph_get()
for collection in bpy.context.scene.collection.children:
    if "kit" not in collection:
        continue
    key = collection["kit"] or collection.name
    bundle = out[key] = dict(faces=[], solids=[], lamps=[])
    for original in collection.all_objects:
        obj = original.evaluated_get(deps)
        transform = Matrix.Translation(-collection.instance_offset) @ obj.matrix_world
        if "size" in obj:
            bundle["solids"].append(
                (game(transform.translation), list(obj["size"]), transform.to_euler().z, obj["pitch"])
            )
        elif "lamp" in obj:
            bundle["lamps"].append((game(transform.translation), *obj["lamp"]))
        elif obj.type == "MESH" and not obj.hide_render:
            mesh = obj.data
            normal = transform.to_3x3().inverted().transposed()
            verts = [game(transform @ v.co) for v in mesh.vertices]
            tex = mesh.uv_layers.active.data
            uvs = [(v.uv.x, 1 - v.uv.y) for v in tex]
            # The lightmap packer parameterises rectangles only. Bevel corners,
            # tapered staves and the round fittings use vertex colours.
            triangles = {}
            for tri in mesh.loop_triangles:
                if len(mesh.polygons[tri.polygon_index].vertices) > 4:
                    triangles.setdefault(tri.polygon_index, []).append(tri.loops[:])
            for f in mesh.polygons:
                mat = mesh.materials[f.material_index]
                n = game((normal @ f.normal).normalized())
                for loop in triangles.get(f.index, [f.loop_indices]):
                    pts = [verts[mesh.loops[i].vertex_index] for i in loop]
                    uv = [uvs[i] for i in loop]
                    lm = obj.get("density", 0.0)
                    if lm and len(pts) == 4:
                        a, b, c, d = map(Vector, pts)
                        if (c - b - d + a).length > 0.0001:
                            lm = 0.0
                    bundle["faces"].append(
                        (mat["surface"], pts, list(mat["tint"]), uv, n, lm, obj.get("cast", True))
                    )

name = "station" if Path(bpy.data.filepath).stem == "Rook" else "carriage"
print(name, [(key, len(batch["faces"])) for key, batch in out.items()])
Path(f"tools/cache/{name}.json").write_text(json.dumps(out, separators=(",", ":")))
