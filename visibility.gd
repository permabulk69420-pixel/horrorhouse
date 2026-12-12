extends Node
## Conservative visibility of static artwork only. The player, collisions,
## sounds, door pivots and lights never get disabled by the visibility grid.
const ALL := -1
const DARK := -2
const INVALID := -3
const MARGIN := .075

var estate: Node3D
@onready var rig = $"../Walker/Origin/Hands"
var batches: Array[MeshInstance3D] = []
var rows: PackedByteArray
var heights: PackedFloat32Array
var start: Vector2i
var width: int
var depth: int
var road: Dictionary
var house_cells: int
var stride: int
var step: float
var eye_cell := INVALID
var lamp_cell := INVALID
var enabled := true

func _ready() -> void:
    # Update after controller transforms and before rendering either eye.
    process_priority = 90
    set_process(false)

func bind_estate(section: Node3D) -> void:
    batches.clear()
    rows.clear()
    estate = section
    eye_cell = INVALID
    lamp_cell = INVALID
    if estate == null or not estate.has_meta("visibility_grid"):
        set_process(false)
        return
    set_process(true)
    var grid: Dictionary = estate.get_meta("visibility_grid")
    rows = estate.get_meta("visibility_rows")
    heights = PackedFloat32Array(grid.heights)
    start = Vector2i(int(grid.x0), int(grid.z0))
    width = int(grid.nx)
    depth = int(grid.nz)
    stride = int(grid.stride)
    step = float(grid.step)
    road = grid.road
    house_cells = width * depth * (heights.size()-1)
    batches.resize(int(grid.size))
    for mesh in estate.find_children("Geometry*", "MeshInstance3D"):
        if mesh.has_meta("visibility_group"):
            batches[mesh.get_meta("visibility_group")] = mesh
    if batches.has(null) or rows.size() != (house_cells + int(road.nx)*int(road.nz)) * stride:
        push_warning("Invalid visibility grid. Keeping all geometry visible.")
        set_process(false)
        batches.clear()

func cell(p: Vector3, previous: int = INVALID) -> int:
    # The bake extends .21 m past every boundary. Use part of that overlap
    # for hysteresis and retain the rest for stereo separation and late poses.
    var x := (p.x - start.x) / step
    var z := (p.z - start.y) / step
    if p.z >= road.z0 and p.y >= road.bottom and p.y < road.top:
        var rx := floori((p.x - float(road.x0)) / float(road.step))
        var rz := floori((p.z - float(road.z0)) / float(road.step))
        if rx >= 0 and rx < road.nx and rz < road.nz:
            return house_cells + rz*int(road.nx) + rx
    if previous >= 0 and previous < house_cells:
        var cx := previous % width
        @warning_ignore("integer_division")
        var cz := (previous / width) % depth
        @warning_ignore("integer_division")
        var level := previous / (width * depth)
        var pad := MARGIN / step
        if x >= cx-pad and x < cx+1+pad and z >= cz-pad and z < cz+1+pad \
                and p.y >= heights[level]-MARGIN and p.y < heights[level+1]+MARGIN:
            return previous
    if x < 0. or z < 0. or x >= width or z >= depth or p.y < heights[0] or p.y >= heights[-1]:
        return ALL
    var level := heights.bsearch(p.y, false) - 1
    return (level * depth + floori(z)) * width + floori(x)

func _process(_delta: float) -> void:
    var camera := get_viewport().get_camera_3d()
    var eye := cell(estate.to_local(camera.global_position), eye_cell) if enabled and camera else ALL
    var lamp := DARK
    if eye != ALL and rig.beam and rig.beam.is_visible_in_tree():
        lamp = cell(estate.to_local(rig.beam.global_position), lamp_cell)
    if eye == eye_cell and lamp == lamp_cell:
        return
    eye_cell = eye
    lamp_cell = lamp
    for i in batches.size():
        var bit := 1 << (i & 7)
        var byte := i >> 3
        var seen := eye == ALL or (rows[eye * stride + byte] & bit) != 0
        # A lamp around a corner can cast a shadow back into view. Keep
        # those occluders in the shadow pass without drawing them to the eye.
        var casts := lamp == ALL or (lamp >= 0 and (rows[lamp * stride + byte] & bit) != 0)
        var mesh := batches[i]
        var show_mesh := seen or casts
        if show_mesh:
            var mode := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
            if not seen:
                mode = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
            elif lamp >= 0 and not casts:
                mode = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            if mesh.cast_shadow != mode:
                mesh.cast_shadow = mode
        if mesh.visible != show_mesh:
            mesh.visible = show_mesh
