"""Hand-built steamer trunk for the drive. Run blender -b -t 4 -P tools/trunk.py."""
from pathlib import Path

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
# Vertex channels mix worn hide, brass and stained oak in a single draw.
HIDE = (.78, .0, .0)
BAND = (.17, .012, .0)
BRASS = (.0, .88, .0)
DULL = (.0, .37, .0)
WOOD = (.0, .0, .71)
DARK = (.03, .012, .0)
pieces = []


def finish(obj, material, bevel):
    obj.data.transform(obj.matrix_world)
    obj.location = (0, 0, 0)
    obj.rotation_euler = (0, 0, 0)
    obj.scale = (1, 1, 1)
    if bevel:
        mod = obj.modifiers.new("Rounded edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2 if bevel > .005 else 1
        mod.harden_normals = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    data = obj.data
    if not data.uv_layers.active:
        data.uv_layers.new()
    data.color_attributes.new(name="Tint", type="FLOAT_COLOR", domain="CORNER")
    uv = data.uv_layers.active
    color = data.color_attributes["Tint"]
    for poly in data.polygons:
        x, y, z = map(abs, poly.normal)
        for index in poly.loop_indices:
            v = data.vertices[data.loops[index].vertex_index].co
            u = v.y if x > max(y, z) else v.x
            t = v.y if z > max(x, y) else v.z
            uv.data[index].uv = (u*1.7, t*1.7)
            color.data[index].color = (*material, 1)
    pieces.append(obj)


def block(center, size, mat, bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.scale = size
    bpy.context.view_layer.update()
    finish(obj, mat, bevel)


def rivet(center, axis, mat=BRASS, radius=.009):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=radius, location=center)
    obj = bpy.context.object
    obj.scale[axis] = .45
    bpy.context.view_layer.update()
    finish(obj, mat, 0)


# Recessed lid, leather panels, binding and lid piping.
block((0, 0, .348), (1.276, .691, .596), HIDE, .029)
block((0, 0, .714), (1.276, .691, .146), HIDE, .023)
for z, h, material in [( .058, .057, WOOD), (.615, .048, BAND), (.641, .009, DULL),
                        (.659, .018, DARK), (.673, .012, BRASS), (.764, .036, BAND)]:
    block((0, 0, z), (1.294, .706, h), material, .004)
block((0, 0, .788), (1.168, .607, .02), HIDE, .009)
for sign in (-1, 1):
    x = sign*.405
    block((x, 0, .411), (.082, .716, .779), BAND, .009)
    for edge in [-.033, .033]:
        block((x+edge, 0, .411), (.003, .721, .786), DULL, .001)
    for y in (-.29, .29):
        block((sign*.55, y, .027), (.15, .099, .063), WOOD, .009)
        rivet((x,y,.8), 2)
    for side in (-1, 1):
        # Wrap the corners, with corner protectors on the lid and base.
        block((sign*.6, side*.314, .41), (.096, .091, .742), WOOD, .01)
        for z in (.076, .733):
            block((sign*.592, side*.309, z), (.121, .111, .108), DULL, .016)
            for dx in [-.038, .038]:
                rivet((sign*.592+dx, side*.366, z), 1)
            rivet((sign*.653, side*.317, z), 0)
        for z in (.219, .469):
            block((sign*.649, side*.119, z), (.014, .068, .078), BAND)
            block((sign*.666, side*.119, z), (.043, .032, .034), BRASS)
            rivet((sign*.657, side*.119, z+.025), 0)
        # Buckles, strap tongues and keeper loops.
        for z in (.535, .609):
            block((x, side*.369, z), (.103, .016, .013), BRASS)
        for dx in (-.045, .045):
            block((x+dx, side*.369, .572), (.013, .016, .078), BRASS)
        block((x, side*.369, .51), (.054, .012, .143), BAND)
        block((x, side*.377, .489), (.083, .012, .018), DULL)
        for z in (.162, .331, .713):
            rivet((x, side*.36, z), 1)
    for z in (.219, .469):
        block((sign*.686, 0, z), (.03, .253, .032), BAND, .011)
    # Face plate, lock medallion, stitched batten and lid corners.
    block((0, sign*.359, .592), (.133, .012, .157), DULL, .009)
    block((0, sign*.365, .633), (.079, .011, .119), BRASS, .006)
    rivet((0, sign*.371, .572), 1, BRASS, .033)
    rivet((0, sign*.386, .575), 1, DARK, .008)
    block((0, sign*.386, .564), (.008, .003, .014), DARK, .001)
    for z in (.158, .382):
        block((0, sign*.351, z), (1.146, .013, .039), WOOD, .005)
    block((sign*.598, 0, .785), (.068, .653, .027), WOOD)
    for y in (-.25, 0, .25):
        rivet((sign*.596, y, .799), 2)

bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = pieces[0]
bpy.ops.object.join()
obj = bpy.context.object
obj.name = obj.data.name = "Trunk"
bpy.ops.export_scene.gltf(filepath=str(Path("art/trunk.glb").resolve()), export_format="GLB",
                          export_materials="NONE", export_vertex_color="ACTIVE", export_animations=False)
