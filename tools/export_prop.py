"""Export the Blender artwork, grip poses, game effects and collision proxies.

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

# Keep the artist's movable layer separate. Both sets of vertices stay in
# their original rest coordinates for the offline avatar fitting tool.
motion = objects.get("Pump")
moving = [ob for ob in pieces if motion and ob in motion.children_recursive]
fixed = [ob for ob in pieces if ob not in moving]
fx = objects.get("FX_Origin") or objects["FX_Tip"]
boxes = [ob for ob in root.children_recursive if ob.type == "EMPTY" and ob.empty_display_type == "CUBE"
         and ob.name.startswith(("Box_", "Proxy_"))]
assert boxes and (not motion or moving)
travel = motion["travel_game_units"] if motion else 0
markers = [(primary, "Primary"), (secondary, "Secondary"), (fx, "FX")]
placements = [(ob, label, ob.matrix_world.copy()) for ob, label in markers]
# Proxy collections can be excluded from the Blender view layer. Copy their
# transforms to fresh empties so the selection-only export always includes them.
for i, box in enumerate(boxes):
    empty = bpy.data.objects.new("Bound", None)
    bpy.context.collection.objects.link(empty)
    placements.append((empty, "Bounds%02d" % i, box.matrix_world.copy()))
bpy.ops.object.select_all(action="DESELECT")


def layer(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        matrix = ob.matrix_world.copy()
        ob.parent = None
        ob.data = ob.data.copy()
        ob.data.transform(matrix)
        ob.matrix_world = Matrix.Identity(4)
        ob.data.materials.clear()
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    model = bpy.context.active_object
    model.name = model.data.name = name
    return model


model = layer(fixed, "Display")
if moving:
    slider = layer(moving, "Slider")
    slider.parent = model
    end = bpy.data.objects.new("Travel", None)
    bpy.context.collection.objects.link(end)
    placements.append((end, "Travel", Matrix.Translation((0, -travel, 0))))
model.select_set(True)
for obj, name, placement in placements:
    obj.parent = model
    obj.name = name
    obj.matrix_parent_inverse = Matrix.Identity(4)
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
