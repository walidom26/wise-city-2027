extends Node
## Resumable, SHA-256-verified and RSA-authenticated content package downloader.
## The manifest URL must be configured by the production deployment; no fake
## endpoint is shipped in the client.

signal manifest_loaded(package_count: int)
signal download_progress(package_id: String, received: int, total: int)
signal package_installed(package_id: String, destination: String)
signal download_failed(package_id: String, reason: String)

const CHUNK_BYTES := 4 * 1024 * 1024
const MAX_RETRIES := 3
const DATA_ROOT := "user://game_data/"
const MANIFEST_URL_SETTING := "wise_city/content_manifest_url"
const MANIFEST_PUBLIC_KEY_SETTING := "wise_city/content_manifest_public_key_pem"

var manifest_url := ""
var packages: Dictionary = {}
var _active_package := ""
var _cancel_requested := false
var scene_reloaded_after_mount := false
var delivery_complete := false

func _ready() -> void:
    manifest_url = str(ProjectSettings.get_setting(MANIFEST_URL_SETTING, "")).strip_edges()

func configure_manifest_url(url: String) -> bool:
    var candidate := url.strip_edges()
    if not candidate.begins_with("https://"):
        return false
    manifest_url = candidate
    return true

func load_manifest() -> bool:
    if not manifest_url.begins_with("https://"):
        push_error("Content manifest URL is not configured for this build.")
        return false
    var request := HTTPRequest.new()
    request.timeout = 30.0
    add_child(request)
    var error := request.request(manifest_url, PackedStringArray(["Accept: application/json"]))
    if error != OK:
        request.queue_free()
        return false
    var response: Array = await request.request_completed
    request.queue_free()
    if response[0] != HTTPRequest.RESULT_SUCCESS or int(response[1]) != 200:
        return false
    var parsed: Variant = JSON.parse_string(response[3].get_string_from_utf8())
    if not parsed is Dictionary:
        return false
    if int(parsed.get("schema_version", 0)) != 1:
        return false
    if str(parsed.get("game_version", "")).strip_edges().is_empty():
        return false
    # Reject unsigned or untrusted manifests before accepting any package URL or hash.
    if not _verify_manifest_signature(parsed):
        push_error("Content manifest signature is missing, invalid, or not trusted by this build.")
        return false
    var manifest_packages: Variant = parsed.get("packages", null)
    if not manifest_packages is Array or manifest_packages.is_empty():
        return false
    var validated: Dictionary = {}
    for entry in manifest_packages:
        if not entry is Dictionary:
            return false
        var package_id := str(entry.get("id", ""))
        var url := str(entry.get("url", ""))
        var destination := str(entry.get("path", ""))
        var size := int(entry.get("size", -1))
        var digest := str(entry.get("sha256", "")).to_lower()
        if not _safe_package_id(package_id) or validated.has(package_id):
            return false
        if not url.begins_with("https://") or not _safe_destination(destination) or not destination.to_lower().ends_with(".pck"):
            return false
        if size <= 0 or not _is_sha256(digest):
            return false
        validated[package_id] = {
            "id": package_id,
            "url": url,
            "path": destination,
            "size": size,
            "sha256": digest
        }
    packages = validated
    manifest_loaded.emit(packages.size())
    return true


func _verify_manifest_signature(manifest: Dictionary) -> bool:
    var signature_block: Variant = manifest.get("signature", null)
    if not signature_block is Dictionary:
        return false
    if str(signature_block.get("algorithm", "")) != "rsa-pkcs1v15-sha256":
        return false
    if str(signature_block.get("encoding", "")) != "base64":
        return false
    var public_key_pem := str(ProjectSettings.get_setting(MANIFEST_PUBLIC_KEY_SETTING, "")).strip_edges()
    if not public_key_pem.begins_with("-----BEGIN PUBLIC KEY-----") or not public_key_pem.contains("-----END PUBLIC KEY-----"):
        return false
    var payload := Marshalls.base64_to_raw(str(signature_block.get("payload", "")))
    var signature := Marshalls.base64_to_raw(str(signature_block.get("value", "")))
    if payload.is_empty() or signature.is_empty():
        return false
    var signed_value: Variant = JSON.parse_string(payload.get_string_from_utf8())
    if not signed_value is Dictionary:
        return false
    var unsigned_manifest := manifest.duplicate(true)
    unsigned_manifest.erase("signature")
    if signed_value != unsigned_manifest:
        return false
    var public_key := CryptoKey.new()
    if public_key.load_from_string(public_key_pem, true) != OK:
        return false
    var hash_context := HashingContext.new()
    if hash_context.start(HashingContext.HASH_SHA256) != OK:
        return false
    hash_context.update(payload)
    var digest := hash_context.finish()
    return Crypto.new().verify(HashingContext.HASH_SHA256, digest, signature, public_key)

func cancel_download() -> void:
    _cancel_requested = true

func download_package(package_id: String) -> bool:
    if _active_package != "" or not packages.has(package_id):
        return false
    _active_package = package_id
    _cancel_requested = false
    var package: Dictionary = packages[package_id]
    var ok := await _download_and_verify(package)
    _active_package = ""
    if not ok:
        var reason := "Download cancelled or transfer/verification failed."
        download_failed.emit(package_id, reason)
        return false
    package_installed.emit(package_id, str(package["path"]))
    return true

func _download_and_verify(package: Dictionary) -> bool:
    var destination := str(package["path"])
    var part_path := destination + ".part"
    var absolute_part := ProjectSettings.globalize_path(part_path)
    var absolute_destination := ProjectSettings.globalize_path(destination)
    var parent := absolute_destination.get_base_dir()
    var mkdir_error := DirAccess.make_dir_recursive_absolute(parent)
    if mkdir_error != OK and mkdir_error != ERR_ALREADY_EXISTS:
        return false

    var received := _file_length(part_path) if FileAccess.file_exists(part_path) else 0
    var total := int(package["size"])
    if received > total:
        DirAccess.remove_absolute(absolute_part)
        received = 0

    while received < total:
        if _cancel_requested:
            return false
        var end_byte := mini(received + CHUNK_BYTES - 1, total - 1)
        var headers := PackedStringArray([
            "Accept: application/octet-stream",
            "Range: bytes=%d-%d" % [received, end_byte]
        ])
        var chunk: PackedByteArray = await _request_chunk(str(package["url"]), headers, received, end_byte, total)
        if chunk.is_empty():
            return false
        var file := FileAccess.open(part_path, FileAccess.READ_WRITE) if FileAccess.file_exists(part_path) else FileAccess.open(part_path, FileAccess.WRITE)
        if file == null:
            return false
        file.seek_end()
        file.store_buffer(chunk)
        file.close()
        received += chunk.size()
        if received > total:
            DirAccess.remove_absolute(absolute_part)
            return false
        download_progress.emit(str(package["id"]), received, total)

    if _sha256_file(part_path) != str(package["sha256"]):
        DirAccess.remove_absolute(absolute_part)
        return false
    if FileAccess.file_exists(destination):
        DirAccess.remove_absolute(absolute_destination)
    if DirAccess.rename_absolute(absolute_part, absolute_destination) != OK:
        return false
    return mount_verified_package(destination, str(package["sha256"]))

func mount_verified_package(path: String, expected_sha256: String) -> bool:
    if not _safe_destination(path) or not path.to_lower().ends_with(".pck"):
        return false
    if not _is_sha256(expected_sha256) or _sha256_file(path) != expected_sha256.to_lower():
        return false
    return ProjectSettings.load_resource_pack(path, true)

func _request_chunk(url: String, headers: PackedStringArray, start_byte: int, end_byte: int, total: int) -> PackedByteArray:
    for attempt in range(MAX_RETRIES):
        if _cancel_requested:
            return PackedByteArray()
        var request := HTTPRequest.new()
        request.timeout = 60.0
        request.body_size_limit = CHUNK_BYTES + 1024
        add_child(request)
        var error := request.request(url, headers)
        if error != OK:
            request.queue_free()
            await get_tree().create_timer(1.0 * (attempt + 1)).timeout
            continue
        var response: Array = await request.request_completed
        request.queue_free()
        var code := int(response[1])
        var body: PackedByteArray = response[3]
        var expected_length := end_byte - start_byte + 1
        var valid_range := false
        for header in response[2]:
            var normalized := str(header).strip_edges().to_lower()
            if normalized.begins_with("content-range:"):
                valid_range = normalized.replace("content-range:", "").strip_edges() == "bytes %d-%d/%d" % [start_byte, end_byte, total]
                break
        if response[0] == HTTPRequest.RESULT_SUCCESS and code == 206 and valid_range and body.size() == expected_length:
            return body
        await get_tree().create_timer(1.0 * (attempt + 1)).timeout
    return PackedByteArray()

func _file_length(path: String) -> int:
    var file := FileAccess.open(path, FileAccess.READ)
    if file == null:
        return 0
    var length := file.get_length()
    file.close()
    return int(length)

func _sha256_file(path: String) -> String:
    var file := FileAccess.open(path, FileAccess.READ)
    if file == null:
        return ""
    var context := HashingContext.new()
    if context.start(HashingContext.HASH_SHA256) != OK:
        file.close()
        return ""
    while not file.eof_reached():
        var block := file.get_buffer(1024 * 1024)
        if block.is_empty():
            break
        context.update(block)
    file.close()
    return context.finish().hex_encode()

func _safe_package_id(value: String) -> bool:
    if value.is_empty() or value.length() > 64:
        return false
    for character in value:
        if not "abcdefghijklmnopqrstuvwxyz0123456789-_".contains(character.to_lower()):
            return false
    return true

func _safe_destination(path: String) -> bool:
    if not path.begins_with(DATA_ROOT) or path.contains("..") or path.contains("\\"):
        return false
    var filename := path.trim_prefix(DATA_ROOT)
    if filename.is_empty() or filename.contains("/") or filename.contains(":"):
        return false
    return true

func _is_sha256(value: String) -> bool:
    if value.length() != 64:
        return false
    for character in value:
        if not "0123456789abcdef".contains(character):
            return false
    return true
