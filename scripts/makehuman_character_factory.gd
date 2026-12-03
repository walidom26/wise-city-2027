extends RefCounted
## Runtime bridge for the CC0 MakeHuman body, modular clothing and rigid hair pack.
## Clothing is accepted only when its exported 53-bone order matches the base rig.
const BODY_PATH := "res://assets/models/characters/makehuman/body/base_body.glb"
const CLOTHING_ROOT := "res://assets/models/characters/makehuman/clothing/"
const HAIR_ROOT := "res://assets/models/characters/makehuman/hair/"
const CLOTHING_IDS := ["boots", "dress", "hoodie", "jacket", "jeans", "shirt", "shoes", "shorts", "skirt", "trenchcoat", "tshirt"]
const HAIR_IDS := ["afro01", "bob01", "bob02", "braid01", "long01", "ponytail01", "short02", "short04"]

static func build_character(parent: Node3D, position: Vector3 = Vector3.ZERO,
        outfit: Array[String] = ["tshirt", "jeans", "shoes"], hair_id: String = "short02",
        gender: String = "male", variant_index: int = 0) -> Node3D:
    if not is_instance_valid(parent):
        return null
    var character := build_character_instance(gender, variant_index)
    if character == null:
        return null
    parent.add_child(character)
    character.position = position
    equip_appearance(character, outfit, hair_id, gender, variant_index)
    return character

static func build_character_instance(gender: String = "male", variant_index: int = 0) -> Node3D:
    var packed := load(BODY_PATH) as PackedScene
    if packed == null:
        push_error("[MakeHuman] Base body GLB could not be loaded.")
        return null
    var character := packed.instantiate() as Node3D
    if character == null:
        return null
    character.name = "MakeHumanCharacter"
    character.set_meta("character_asset_license", "CC0-1.0")
    character.set_meta("character_rig", "MakeHuman game_engine 53-bone")
    character.set_meta("character_gender", gender)
    character.set_meta("character_variant_index", variant_index)
    return character

static func equip_default_appearance(character: Node3D, gender: String = "male", variant_index: int = 0) -> void:
    equip_appearance(character, default_outfit(gender, variant_index), default_hair(gender, variant_index), gender, variant_index)

static func default_outfit(gender: String, variant_index: int) -> Array[String]:
    var male_outfits: Array = [
        ["tshirt", "jeans", "shoes"],
        ["shirt", "jeans", "boots", "jacket"],
        ["hoodie", "jeans", "shoes"],
        ["tshirt", "shorts", "shoes"],
        ["trenchcoat", "jeans", "boots"],
    ]
    var female_outfits: Array = [
        ["shirt", "skirt", "shoes"],
        ["dress", "shoes"],
        ["tshirt", "shorts", "shoes"],
        ["hoodie", "jeans", "shoes"],
        ["trenchcoat", "jeans", "boots"],
    ]
    var source: Array = female_outfits if _is_female(gender) else male_outfits
    var result: Array[String] = []
    for item in source[absi(variant_index) % source.size()]:
        result.append(str(item))
    return result

static func default_hair(gender: String, variant_index: int) -> String:
    var male_hair := ["short02", "afro01", "short04", "braid01"]
    var female_hair := ["long01", "bob01", "bob02", "ponytail01", "afro01", "braid01"]
    var source: Array = female_hair if _is_female(gender) else male_hair
    return str(source[absi(variant_index) % source.size()])

static func apply_profile(visual_root: Node, gender: String, variant_index: int = 0) -> void:
    var character := _find_character_root(visual_root)
    if character == null:
        return
    var female := _is_female(gender)
    var profile := {
        "gender_female": 1.0 if female else 0.0,
        "gender_male": 0.0 if female else 1.0,
        "age_child": 0.0,
        "age_old": 0.0,
        "weight_min": 0.0,
        "weight_max": 0.15 + float(absi(variant_index) % 3) * 0.08,
        "muscle_min": 0.0,
        "muscle_max": 0.10 + float(absi(variant_index) % 2) * 0.10,
        "height_short": 0.0,
        "height_tall": 0.08 if absi(variant_index) % 3 == 2 else 0.0,
        "proportions_ideal": 1.0,
        "proportions_uncommon": 0.0,
        "breast_cup_min": 0.0,
        "breast_cup_max": 0.32 if female else 0.0,
        "breast_firm_min": 0.0,
        "breast_firm_max": 0.42 if female else 0.0,
    }
    for node in character.find_children("*", "MeshInstance3D", true, false):
        var mesh_instance := node as MeshInstance3D
        if mesh_instance == null or mesh_instance.mesh == null:
            continue
        for shape_index in range(mesh_instance.mesh.get_blend_shape_count()):
            var shape_name := mesh_instance.mesh.get_blend_shape_name(shape_index)
            var value := float(profile.get(shape_name, 0.0))
            if shape_name.begins_with("corr_"):
                var pair := shape_name.trim_prefix("corr_").split("__")
                if pair.size() == 2:
                    value = float(profile.get(pair[0], 0.0)) * float(profile.get(pair[1], 0.0))
            mesh_instance.set_blend_shape_value(shape_index, value)
    character.set_meta("character_gender", "female" if female else "male")
    character.set_meta("character_variant_index", variant_index)

static func apply_appearance(visual_root: Node, data: Dictionary) -> void:
    var character := _find_character_root(visual_root)
    if character == null:
        return
    var gender := str(data.get("gender", character.get_meta("character_gender", "male"))).to_lower()
    var variant_index := int(data.get("variant_index", character.get_meta("character_variant_index", 0)))
    var outfit_data: Dictionary = data.get("outfit", {})
    var clothing := _map_outfit(outfit_data, gender, variant_index)
    var hair_style := str(data.get("hair_style", "short")).to_lower()
    var hair_id := _map_hair_style(hair_style, gender, variant_index)
    equip_appearance(character, clothing, hair_id, gender, variant_index)
    _apply_hair_color(character, str(data.get("hair_color", "black")))

static func equip_appearance(character: Node3D, outfit: Array[String], hair_id: String,
        gender: String = "male", variant_index: int = 0) -> void:
    if not is_instance_valid(character):
        return
    _clear_attached_assets(character)
    for clothing_id in outfit:
        if clothing_id in CLOTHING_IDS:
            attach_clothing(character, clothing_id)
    if not hair_id.is_empty():
        attach_hair(character, hair_id)
    apply_profile(character, gender, variant_index)

static func attach_clothing(character: Node3D, clothing_id: String) -> Node3D:
    if clothing_id not in CLOTHING_IDS:
        push_warning("[MakeHuman] Unknown clothing id: " + clothing_id)
        return null
    return _attach_rigged_asset(character, CLOTHING_ROOT + "clothing_" + clothing_id + ".glb", "clothing_" + clothing_id)

static func attach_hair(character: Node3D, hair_id: String) -> Node3D:
    if hair_id not in HAIR_IDS:
        push_warning("[MakeHuman] Unknown hair id: " + hair_id)
        return null
    if not is_instance_valid(character):
        return null
    var target_skeleton := _find_skeleton(character)
    if target_skeleton == null:
        push_error("[MakeHuman] Base body has no Skeleton3D for rigid hair attachment.")
        return null
    var head_index := -1
    for index in range(target_skeleton.get_bone_count()):
        if target_skeleton.get_bone_name(index).to_lower() == "head":
            head_index = index
            break
    if head_index < 0:
        push_error("[MakeHuman] Base body rig has no head bone.")
        return null
    var path := HAIR_ROOT + "hair_" + hair_id + ".glb"
    var packed := load(path) as PackedScene
    if packed == null:
        push_error("[MakeHuman] Could not load rigid hair asset: " + path)
        return null
    var instance := packed.instantiate() as Node3D
    if instance == null:
        return null
    var original_transform := instance.transform
    var head_pose := target_skeleton.get_bone_global_pose(head_index)
    var attachment := BoneAttachment3D.new()
    attachment.name = "MakeHumanHairAttachment_" + hair_id
    attachment.bone_name = target_skeleton.get_bone_name(head_index)
    target_skeleton.add_child(attachment)
    attachment.add_child(instance)
    instance.transform = head_pose.affine_inverse() * original_transform
    instance.name = "hair_" + hair_id
    instance.set_meta("asset_source", path)
    instance.set_meta("asset_license", "CC0-1.0")
    instance.set_meta("asset_origin", "MakeHuman system assets / CharacterCreator generated output")
    instance.add_to_group("makehuman_attached_assets")
    if instance.find_children("*", "MeshInstance3D", true, false).is_empty():
        instance.queue_free()
        attachment.queue_free()
        push_error("[MakeHuman] Rigid hair asset contains no visible mesh: " + path)
        return null
    return instance

static func _attach_rigged_asset(character: Node3D, path: String, instance_name: String) -> Node3D:
    if not is_instance_valid(character):
        return null
    var target_skeleton := _find_skeleton(character)
    if target_skeleton == null:
        push_error("[MakeHuman] Base body has no Skeleton3D.")
        return null
    var packed := load(path) as PackedScene
    if packed == null:
        push_error("[MakeHuman] Could not load " + path)
        return null
    var instance := packed.instantiate() as Node3D
    if instance == null:
        return null
    character.add_child(instance)
    var source_skeleton := _find_skeleton(instance)
    if source_skeleton == null or not _same_bone_order(source_skeleton, target_skeleton):
        instance.queue_free()
        push_error("[MakeHuman] Rig mismatch; refusing to attach " + path)
        return null
    var mesh_count := 0
    for node in instance.find_children("*", "MeshInstance3D", true, false):
        var mesh := node as MeshInstance3D
        if mesh == null or mesh.mesh == null:
            continue
        mesh.skeleton = mesh.get_path_to(target_skeleton)
        mesh_count += 1
    if mesh_count == 0:
        instance.queue_free()
        push_error("[MakeHuman] No visible mesh in " + path)
        return null
    instance.name = instance_name
    instance.set_meta("asset_source", path)
    instance.set_meta("asset_license", "CC0-1.0")
    instance.set_meta("asset_origin", "MakeHuman system assets / CharacterCreator generated output")
    instance.add_to_group("makehuman_attached_assets")
    return instance

static func _clear_attached_assets(character: Node3D) -> void:
    for node in character.find_children("*", "Node3D", true, false):
        if node.is_in_group("makehuman_attached_assets"):
            node.free()
    var skeleton := _find_skeleton(character)
    if skeleton:
        for child in skeleton.get_children():
            if child is BoneAttachment3D and child.name.begins_with("MakeHumanHairAttachment_"):
                child.free()

static func _apply_hair_color(character: Node3D, color_name: String) -> void:
    var colors := {
        "black": Color("#17191d"),
        "brown": Color("#513426"),
        "blonde": Color("#d5b45c"),
        "red": Color("#8b392d"),
    }
    var tint: Color = colors.get(color_name.to_lower(), colors["black"])
    for node in character.find_children("*", "MeshInstance3D", true, false):
        var mesh_instance := node as MeshInstance3D
        if mesh_instance == null or mesh_instance.mesh == null:
            continue
        var ancestor: Node = mesh_instance
        var belongs_to_hair := false
        while ancestor != null and ancestor != character:
            if ancestor.is_in_group("makehuman_attached_assets"):
                belongs_to_hair = str(ancestor.name).begins_with("hair_")
                break
            ancestor = ancestor.get_parent()
        if not belongs_to_hair:
            continue
        for surface in range(mesh_instance.mesh.get_surface_count()):
            var source := mesh_instance.get_active_material(surface)
            if source is StandardMaterial3D:
                var material := (source as StandardMaterial3D).duplicate() as StandardMaterial3D
                material.albedo_color = tint
                mesh_instance.set_surface_override_material(surface, material)

static func _map_outfit(outfit: Dictionary, gender: String, variant_index: int) -> Array[String]:
    if outfit.is_empty():
        return default_outfit(gender, variant_index)
    var result: Array[String] = []
    var top := str(outfit.get("top", "tshirt")).to_lower()
    var bottom := str(outfit.get("bottom", "denim")).to_lower()
    var shoes := str(outfit.get("shoes", "sneakers")).to_lower()
    var top_id := "tshirt"
    match top:
        "street_jacket", "jacket", "vest": top_id = "jacket"
        "shirt": top_id = "shirt"
        "hoodie": top_id = "hoodie"
        "dress": top_id = "dress"
        "trenchcoat": top_id = "trenchcoat"
        "tshirt": top_id = "tshirt"
        _: top_id = "shirt" if _is_female(gender) else "tshirt"
    result.append(top_id)
    if top_id != "dress":
        var bottom_id := "jeans"
        match bottom:
            "cargo", "shorts": bottom_id = "shorts"
            "formal", "skirt": bottom_id = "skirt" if _is_female(gender) else "jeans"
            _: bottom_id = "jeans"
        result.append(bottom_id)
    result.append("boots" if shoes in ["leather", "boots"] else "shoes")
    var outerwear := str(outfit.get("outerwear", "none")).to_lower()
    if outerwear in ["jacket", "trenchcoat"] and outerwear not in result:
        result.append(outerwear)
    return result

static func _map_hair_style(style: String, gender: String, variant_index: int) -> String:
    match style:
        "bald", "none":
            return ""
        "long":
            return "long01"
        "bob":
            return "bob01"
        "ponytail":
            return "ponytail01"
        "braid":
            return "braid01"
        "afro":
            return "afro01"
        "short":
            return "short04" if _is_female(gender) else "short02"
        _:
            return default_hair(gender, variant_index)

static func _find_character_root(node: Node) -> Node3D:
    if node is Node3D and node.has_meta("character_rig"):
        return node as Node3D
    for child in node.find_children("*", "Node3D", true, false):
        if child.has_meta("character_rig"):
            return child as Node3D
    return null

static func find_skeleton(node: Node) -> Skeleton3D:
    return _find_skeleton(node)

static func _find_skeleton(node: Node) -> Skeleton3D:
    if node is Skeleton3D:
        return node as Skeleton3D
    var found := node.find_children("*", "Skeleton3D", true, false)
    if found.is_empty():
        return null
    return found[0] as Skeleton3D

static func _same_bone_order(source: Skeleton3D, target: Skeleton3D) -> bool:
    if source.get_bone_count() != 53 or target.get_bone_count() != 53:
        return false
    for index in range(53):
        if source.get_bone_name(index) != target.get_bone_name(index):
            return false
    return true

static func _is_female(gender: String) -> bool:
    return gender.to_lower() in ["female", "f", "woman", "أنثى", "انثى", "امرأة"]
