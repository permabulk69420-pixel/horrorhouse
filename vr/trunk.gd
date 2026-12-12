extends StaticBody3D

func _ready() -> void:
    var art: Node3D = preload("res://art/trunk.glb").instantiate()
    add_child(art)
    var trim: MeshInstance3D = art.find_child("Trunk", true, false)
    var material := ShaderMaterial.new()
    material.shader = preload("trunk.gdshader")
    material.set_shader_parameter("leather", preload("res://art/hide.jpg"))
    material.set_shader_parameter("brass", preload("res://art/steel.jpg"))
    material.set_shader_parameter("timber", preload("res://art/oak.jpg"))
    trim.material_override = material
