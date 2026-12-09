extends Node
## Static role-specific NPC visual library.
## These models are background/interactable display NPCs only; the animated
## crowd and player rigs remain on their existing skeletal asset pipeline.

const ASSET_ROOT := "res://assets/models/role_npcs/"
const ROLE_MODELS := {
    "civilian": "civilian_realistic_male.glb",
    "mechanic": "mechanic.glb",
    "transport": "bus_driver.glb",
    "construction": "construction_worker.glb",
    "ems": "female_doctor.glb",
    "army": "army_soldier.glb",
    "police": "traffic_police.glb",
    "swat": "swat_officer.glb",
}

func get_role_ids() -> PackedStringArray:
    var result := PackedStringArray()
    for role_id in ROLE_MODELS:
        if ResourceLoader.exists(ASSET_ROOT + ROLE_MODELS[role_id]):
            result.append(role_id)
    return result

func has_role(role_id: String) -> bool:
    var normalized := role_id.strip_edges().to_lower()
    return ROLE_MODELS.has(normalized) and ResourceLoader.exists(ASSET_ROOT + ROLE_MODELS[normalized])

func instantiate_visual(role_id: String) -> Node3D:
    var normalized := role_id.strip_edges().to_lower()
    if not ROLE_MODELS.has(normalized):
        push_warning("[RoleNpcAssetLibrary] Unknown role id: " + normalized)
        return null
    var model_path: String = ASSET_ROOT + ROLE_MODELS[normalized]
    if not ResourceLoader.exists(model_path):
        push_warning("[RoleNpcAssetLibrary] Optional CC0 NPC asset is not installed: " + model_path)
        return null
    var packed := load(model_path) as PackedScene
    if packed == null:
        push_warning("[RoleNpcAssetLibrary] GLB did not import as PackedScene: " + model_path)
        return null
    var instance := packed.instantiate() as Node3D
    if instance:
        instance.name = "RoleNPC_" + normalized
    return instance
