extends SceneTree
## Verifies that the live CharacterVisual uses the modular MakeHuman body, outfits and hair.

const BODY_PATH := "res://assets/models/characters/makehuman/body/base_body.glb"
const VISUAL_SCRIPT := preload("res://scripts/character_visual.gd")

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var visual := VISUAL_SCRIPT.new() as Node3D
    root.add_child(visual)
    for _frame in range(4):
        await process_frame

    if not bool(visual.get("external_model_active")):
        _fail("CharacterVisual did not activate the imported MakeHuman model")
        return
    if str(visual.get("current_external_model_path")) != BODY_PATH:
        _fail("CharacterVisual default model path is not the MakeHuman body")
        return
    var skeleton := visual.get("external_skeleton") as Skeleton3D
    if skeleton == null or skeleton.get_bone_count() != 53:
        _fail("CharacterVisual is not animating the shared 53-bone MakeHuman skeleton")
        return
    if visual.scale.y < 0.85 or visual.scale.y > 1.25:
        _fail("MakeHuman body was incorrectly scaled by the legacy compact-model factor")
        return

    visual.call("apply_appearance", {
        "gender": "female",
        "faction_id": "civilian",
        "on_duty": false,
        "outfit": {"top": "dress", "shoes": "sneakers"},
        "hair_style": "bob",
        "hair_color": "red",
    })
    await process_frame
    var body_root := _find_makehuman_root(visual)
    if body_root == null or str(body_root.get_meta("character_gender", "")) != "female":
        _fail("female MakeHuman profile was not applied")
        return
    if not _has_blend_shape_value(body_root, "gender_female", 0.9):
        _fail("female body morph was not applied to the MakeHuman mesh")
        return
    if not _has_attached_asset("clothing_dress") or not _has_attached_asset("clothing_shoes") or not _has_attached_asset("hair_bob01"):
        _fail("female appearance did not attach the selected dress, shoes and bob hair")
        return

    visual.call("apply_appearance", {
        "gender": "male",
        "faction_id": "civilian",
        "on_duty": false,
        "outfit": {"top": "hoodie", "bottom": "denim", "shoes": "leather"},
        "hair_style": "short",
        "hair_color": "black",
    })
    await process_frame
    body_root = _find_makehuman_root(visual)
    if body_root == null or str(body_root.get_meta("character_gender", "")) != "male":
        _fail("male MakeHuman profile was not applied")
        return
    if not _has_blend_shape_value(body_root, "gender_male", 0.9):
        _fail("male body morph was not applied to the MakeHuman mesh")
        return
    if not _has_attached_asset("clothing_hoodie") or not _has_attached_asset("clothing_jeans") or not _has_attached_asset("clothing_boots") or not _has_attached_asset("hair_short02"):
        _fail("male appearance did not attach the selected hoodie, jeans, boots and short hair")
        return

    print("[MakeHumanCharacterVisualTest] PASS: civilian player uses a 53-bone MakeHuman rig with gender morphs and real modular outfits/hair")
    quit(0)

func _find_makehuman_root(node: Node) -> Node3D:
    if node is Node3D and node.has_meta("character_rig"):
        return node as Node3D
    for child in node.find_children("*", "Node3D", true, false):
        if child.has_meta("character_rig"):
            return child as Node3D
    return null

func _has_blend_shape_value(character: Node3D, shape_name: String, minimum: float) -> bool:
    for node in character.find_children("*", "MeshInstance3D", true, false):
        var mesh_instance := node as MeshInstance3D
        if mesh_instance == null or mesh_instance.mesh == null:
            continue
        for index in range(mesh_instance.mesh.get_blend_shape_count()):
            if mesh_instance.mesh.get_blend_shape_name(index) == shape_name:
                return mesh_instance.get_blend_shape_value(index) >= minimum
    return false

func _has_attached_asset(asset_name: String) -> bool:
    for node in get_nodes_in_group("makehuman_attached_assets"):
        if str(node.name) == asset_name:
            return true
    return false

func _fail(message: String) -> void:
    push_error("[MakeHumanCharacterVisualTest] FAIL: " + message)
    quit(1)
