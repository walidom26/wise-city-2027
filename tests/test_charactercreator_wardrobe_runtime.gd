extends SceneTree
## Verifies the actual wardrobe binding path used by CharacterVisual.

const BODY_PATH := "res://assets/models/characters/charactercreator_cc0/base_body_anim.glb"
const FACTORY = preload("res://scripts/charactercreator_asset_factory.gd")

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var packed := load(BODY_PATH) as PackedScene
    if packed == null:
        _fail("base body could not be loaded")
        return
    var character_root := Node3D.new()
    root.add_child(character_root)
    var body := packed.instantiate() as Node3D
    if body == null:
        _fail("base body instance could not be created")
        return
    character_root.add_child(body)
    await process_frame

    var skeleton := _find_skeleton(body)
    if skeleton == null or skeleton.get_bone_count() < 50:
        _fail("base humanoid skeleton is missing or incomplete")
        return

    var cosmetics := Node3D.new()
    cosmetics.name = "CC0_Wardrobe_Test"
    character_root.add_child(cosmetics)
    var result: Dictionary = FACTORY.apply_outfit(
        character_root,
        skeleton,
        cosmetics,
        {"top": "street_jacket", "bottom": "denim", "shoes": "boots", "hair_style": "short"},
        "male"
    )
    await process_frame

    for slot in ["top", "bottom", "shoes", "hair"]:
        var mesh_instance := result.get(slot) as MeshInstance3D
        if mesh_instance == null or mesh_instance.mesh == null:
            _fail("wardrobe slot did not produce a mesh: " + slot)
            return
        if mesh_instance.skin == null:
            _fail("wardrobe mesh has no skin binding: " + slot)
            return
        var resolved_skeleton := mesh_instance.get_node_or_null(mesh_instance.skeleton) as Skeleton3D
        if resolved_skeleton != skeleton:
            _fail("wardrobe mesh is not bound to the single character skeleton: " + slot)
            return

    var roots: Array = result.get("garment_roots", [])
    if roots.size() < 5:
        _fail("expected underlayer, layered top, bottom, shoes and hair asset roots")
        return
    var male_underwear: Array = result.get("underwear", [])
    if male_underwear.size() != 1 or male_underwear[0] == null:
        _fail("male avatar must receive the matching briefs underlayer")
        return

    var female_cosmetics := Node3D.new()
    female_cosmetics.name = "CC0_Female_Wardrobe_Test"
    character_root.add_child(female_cosmetics)
    var female_result: Dictionary = FACTORY.apply_outfit(
        character_root,
        skeleton,
        female_cosmetics,
        {"top": "dress", "shoes": "sneakers", "hair_style": "bob"},
        "female"
    )
    await process_frame
    var female_underwear: Array = female_result.get("underwear", [])
    if female_underwear.size() != 2:
        _fail("female avatar must receive panties and bra underlayers")
        return
    for underlayer in female_underwear:
        if not underlayer or underlayer.skin == null:
            _fail("female underlayer is missing its skinned mesh")
            return

    var animation_player := _find_animation_player(body)
    if animation_player == null:
        _fail("body AnimationPlayer is missing")
        return
    var walk_clip := _find_clip(animation_player, ["walk", "walk_forward"])
    if walk_clip.is_empty():
        _fail("body walk animation clip is missing")
        return
    var before := skeleton.get_bone_pose_rotation(0)
    animation_player.play(walk_clip)
    for i in range(8):
        await process_frame
    var changed := false
    for i in range(skeleton.get_bone_count()):
        if not skeleton.get_bone_pose_rotation(i).is_equal_approx(skeleton.get_bone_rest(i).basis.get_rotation_quaternion()):
            changed = true
            break
    if not changed:
        _fail("walk animation did not update the shared skeleton pose")
        return

    print("[CharacterCreatorWardrobeTest] PASS: real clothing and hair meshes share one animated 53-bone rig")
    quit(0)

func _find_skeleton(node: Node) -> Skeleton3D:
    if node is Skeleton3D:
        return node as Skeleton3D
    for child in node.get_children():
        var found := _find_skeleton(child)
        if found:
            return found
    return null

func _find_animation_player(node: Node) -> AnimationPlayer:
    if node is AnimationPlayer:
        return node as AnimationPlayer
    for child in node.get_children():
        var found := _find_animation_player(child)
        if found:
            return found
    return null

func _find_clip(player: AnimationPlayer, aliases: Array[String]) -> String:
    for clip in player.get_animation_list():
        var full_name := str(clip).to_lower()
        if full_name in aliases or full_name.get_file() in aliases:
            return str(clip)
    return ""

func _fail(message: String) -> void:
    push_error("[CharacterCreatorWardrobeTest] FAIL: " + message)
    quit(1)
