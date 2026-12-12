"""Export a furnished Blender prop and two author-provided hand markers for Godot.

Run blender -b --disable-autoexec <source> --python-exit-code 1 --python tools/export_prop.py -- <folder>
"""

import sys
from pathlib import Path

import bpy
from mathutils import Matrix

dest = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
dest.mkdir(exist_ok=True, parents=True)
objects = bpy.context.scene.objects
primary = objects["Grip_Primary"]
secondary = objects.get("Grip_Support") or objects["Grip_Offhand"]
root = primary.parent
assert root and secondary in root.children_recursive
pieces = [ob for ob in root.children_recursive if ob.type == "MESH" and not ob.hide_render]
assert pieces
materials = {slot.material for ob in pieces for slot in ob.material_slots}
assert len(materials) == 1
material = materials.pop()
images = [node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE"]
for role, keywords in [
    ("color", ("albedo", "basecolor")),
    ("normal", ("normal",)),
    ("mr", ("_mr", "metallicroughness")),
]:
    (image,) = [im for im in images if any(k in im.name.lower() for k in keywords)]
    assert image.packed_file
    out = dest / (role + Path(image.name).suffix.lower())
    out.write_bytes(image.packed_file.data)

# Keep only one rigid mesh. Studio lighting, scene logic and helpers stay in Blender.
bpy.ops.object.select_all(action="DESELECT")
for ob in pieces:
    matrix = ob.matrix_world.copy()
    ob.parent = None
    ob.data = ob.data.copy()
    ob.data.transform(matrix)
    ob.matrix_world = Matrix.Identity(4)
    ob.data.materials.clear()
    ob.select_set(True)
bpy.context.view_layer.objects.active = pieces[0]
bpy.ops.object.join()
model = bpy.context.active_object
model.name = "Display"
model.data.name = "Display"
for obj, name in [(primary, "Primary"), (secondary, "Secondary")]:
    placement = obj.matrix_world.copy()
    obj.parent = model
    obj.name = name
    obj.matrix_world = placement
    obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(dest / "visual.glb"),
    use_selection=True,
    export_format="GLB",
    export_texcoords=True,
    export_normals=True,
    export_tangents=False,
    export_materials="NONE",
    export_animations=False,
    export_skins=False,
    export_extras=False,
    export_cameras=False,
    export_lights=False,
)
