"""Read the editable, bevelled Blender meshes, lamps and collision proxies."""

import json
from pathlib import Path
import bpy
from mathutils import Matrix, Vector


def game(v):
    return v.x, v.z, -v.y


def emit(bundle, obj, transform):
    if "size" in obj:
        bundle["solids"].append(
            (game(transform.translation), list(obj["size"]), transform.to_euler().z, obj["pitch"])
        )
    elif "lamp" in obj:
        bundle["lamps"].append((game(transform.translation), *obj["lamp"]))
    elif "door" in obj:
        # Hinge marker: door kit, hinge position, opening sign, knob in the hinge frame, widest swing.
        bundle.setdefault("doors", []).append(
            (obj["door"], game(transform.translation), obj["swing"], list(obj["handle"]), obj["limit"])
        )
    elif obj.type == "MESH" and not obj.hide_render:
        mesh = obj.data
        normal = transform.to_3x3().inverted().transposed()
        verts = [game(transform @ v.co) for v in mesh.vertices]
        tex = mesh.uv_layers.active.data
        uvs = [(v.uv.x, 1 - v.uv.y) for v in tex]
        # Smooth-shaded faces keep Blender's split normals. Flat faces write one normal.
        corners = mesh.corner_normals if any(p.use_smooth for p in mesh.polygons) else None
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
                ns = n
                if corners is not None and f.use_smooth:
                    ns = [game((normal @ corners[i].vector).normalized()) for i in loop]
                bundle["faces"].append((mat["surface"], pts, list(mat["tint"]), uv, ns, lm, obj.get("cast", True)))


out = {}
deps = bpy.context.evaluated_depsgraph_get()
for collection in bpy.context.scene.collection.children:
    if "kit" not in collection:
        continue
    key = collection["kit"] or collection.name
    bundle = out[key] = dict(faces=[], solids=[], lamps=[])
    offset = Matrix.Translation(-collection.instance_offset)
    instancers = set()
    for original in collection.all_objects:
        if original.instance_type == "COLLECTION" and original.instance_collection:
            instancers.add(original.name)
            continue
        obj = original.evaluated_get(deps)
        emit(bundle, obj, offset @ obj.matrix_world)
    # Collection instances, such as the four dispensers, expand to their parts.
    for inst in deps.object_instances:
        if inst.is_instance and inst.parent and inst.parent.original.name in instancers:
            emit(bundle, inst.object, offset @ inst.matrix_world.copy())

name = {"Rook": "station", "Wardrobes": "wardrobes", "Light": "light", "Cove": "cove"}.get(Path(bpy.data.filepath).stem, "carriage")
print(name, [(key, len(batch["faces"])) for key, batch in out.items()])
Path(f"tools/cache/{name}.json").write_text(json.dumps(out, separators=(",", ":")))
