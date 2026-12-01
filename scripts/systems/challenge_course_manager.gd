extends Node3D
## Local checkpoint gates for WISE City Challenge League.
## The server validates order and timing; this local sensor only detects entry.
signal checkpoint_reached(checkpoint_index: int)

const COURSE_POINTS := {
    "city_sprint": [
        Vector3(0, 0, -48), Vector3(48, 0, -48), Vector3(72, 0, 0),
        Vector3(48, 0, 48), Vector3(0, 0, 72)
    ],
    "desert_drift": [
        Vector3(335, 0, 270), Vector3(424, 0, 218), Vector3(470, 0, 300),
        Vector3(393, 0, 354), Vector3(350, 0, 325)
    ],
    "precision_park": [
        Vector3(420, 0, -92), Vector3(468, 0, -92), Vector3(468, 0, -45),
        Vector3(420, 0, -45), Vector3(444, 0, 4)
    ],
    "rooftop_parkour": [
        Vector3(-220, 0, 100), Vector3(-190, 0, 100), Vector3(-175, 0, 125),
        Vector3(-205, 0, 150), Vector3(-235, 0, 130)
    ],
    "team_relay": [
        Vector3(-48, 0, 0), Vector3(-48, 0, 48), Vector3(0, 0, 72),
        Vector3(48, 0, 48), Vector3(48, 0, 0)
    ],
    "stunt_arena": [
        Vector3(360, 0, 260), Vector3(410, 0, 245), Vector3(445, 0, 285),
        Vector3(420, 0, 330), Vector3(375, 0, 320)
    ]
}

var _player: Node3D
var _vehicle: Node3D
var _active_event := ""
var _expected_checkpoint := 1
var _gates: Array[Area3D] = []


func configure(player: Node3D, vehicle: Node3D) -> void:
    _player = player
    _vehicle = vehicle


func activate_course(event_id: String) -> bool:
    if not COURSE_POINTS.has(event_id):
        return false
    deactivate_course()
    _active_event = event_id
    _expected_checkpoint = 1
    var points: Array = COURSE_POINTS[event_id]
    for index in range(points.size()):
        var previous: Vector3 = points[maxi(0, index - 1)]
        var following: Vector3 = points[mini(points.size() - 1, index + 1)]
        var tangent := Vector2(following.x - previous.x, following.z - previous.z).normalized()
        var gate_yaw := atan2(-tangent.x, -tangent.y)
        var gate := _create_gate(index + 1, points[index], gate_yaw)
        _gates.append(gate)
    return true


func deactivate_course() -> void:
    for gate in _gates:
        if is_instance_valid(gate):
            gate.queue_free()
    _gates.clear()
    _active_event = ""
    _expected_checkpoint = 1


func confirm_checkpoint(checkpoint_index: int, accepted: bool) -> void:
    if not accepted:
        if checkpoint_index == _expected_checkpoint and checkpoint_index > 0 and checkpoint_index <= _gates.size():
            var retry_gate := _gates[checkpoint_index - 1]
            if is_instance_valid(retry_gate):
                retry_gate.monitoring = true
        return
    if checkpoint_index != _expected_checkpoint:
        return
    if checkpoint_index >= 5:
        deactivate_course()
        return
    _expected_checkpoint += 1
    if checkpoint_index - 1 < _gates.size():
        var previous := _gates[checkpoint_index - 1]
        if is_instance_valid(previous):
            previous.monitoring = false
            previous.visible = false
    if checkpoint_index < _gates.size():
        var next_gate := _gates[checkpoint_index]
        if is_instance_valid(next_gate):
            next_gate.monitoring = true


func _create_gate(index: int, point: Vector3, gate_yaw: float) -> Area3D:
    var area := Area3D.new()
    area.name = "ChallengeGate_%02d" % index
    area.position = point + Vector3(0, 1.65, 0)
    area.rotation.y = gate_yaw
    area.collision_layer = 0
    area.collision_mask = 1
    area.monitoring = index == 1
    area.monitorable = false
    var shape_node := CollisionShape3D.new()
    var shape := BoxShape3D.new()
    shape.size = Vector3(11.0, 3.3, 2.8)
    shape_node.shape = shape
    area.add_child(shape_node)
    var post_material := StandardMaterial3D.new()
    post_material.albedo_color = Color(0.72, 0.55, 0.22)
    post_material.metallic = 0.72
    post_material.roughness = 0.28
    var beam_material := StandardMaterial3D.new()
    beam_material.albedo_color = Color(0.08, 0.16, 0.20)
    beam_material.metallic = 0.55
    beam_material.roughness = 0.35
    for x in [-5.0, 5.0]:
        var post := MeshInstance3D.new()
        var post_mesh := BoxMesh.new()
        post_mesh.size = Vector3(0.24, 3.3, 0.24)
        post.mesh = post_mesh
        post.position = Vector3(x, 0, 0)
        post.material_override = post_material
        area.add_child(post)
    var beam := MeshInstance3D.new()
    var beam_mesh := BoxMesh.new()
    beam_mesh.size = Vector3(10.2, 0.22, 0.28)
    beam.mesh = beam_mesh
    beam.position = Vector3(0, 1.48, 0)
    beam.material_override = beam_material
    area.add_child(beam)
    var number_label := Label3D.new()
    number_label.text = "%02d / 05" % index
    number_label.position = Vector3(0, 2.0, 0)
    number_label.font_size = 42
    number_label.modulate = Color(1.0, 0.86, 0.54)
    area.add_child(number_label)
    area.body_entered.connect(_on_gate_body_entered.bind(index))
    add_child(area)
    return area


func _on_gate_body_entered(body: Node3D, index: int) -> void:
    if _active_event.is_empty() or index != _expected_checkpoint:
        return
    if _active_event == "rooftop_parkour":
        if body != _player:
            return
    else:
        if body != _vehicle or _vehicle == null or not bool(_vehicle.get("drive_enabled")):
            return
    var gate := _gates[index - 1]
    if is_instance_valid(gate):
        gate.monitoring = false
    checkpoint_reached.emit(index)
