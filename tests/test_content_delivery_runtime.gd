extends SceneTree
## Focused runtime checks for the content downloader's validation and file hashing.

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var downloader := root.get_node_or_null("ContentPackages")
    if downloader == null:
        push_error("[ContentDeliveryTest] ContentPackages autoload is missing")
        quit(1)
        return

    var checks := [
        [downloader._safe_package_id("city-core_v1"), true, "valid package id"],
        [downloader._safe_package_id("../city"), false, "path traversal package id"],
        [downloader._safe_package_id(""), false, "empty package id"],
        [downloader._safe_destination("user://game_data/city-core.pck"), true, "valid destination"],
        [downloader._safe_destination("user://game_data/../city.pck"), false, "parent traversal destination"],
        [downloader._safe_destination("user://game_data/sub/city.pck"), false, "nested destination"],
        [downloader._safe_destination("res://city.pck"), false, "resource-root destination"],
        [downloader._is_sha256("0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"), true, "valid SHA-256"],
        [downloader._is_sha256("xyz"), false, "malformed SHA-256"],
        [downloader.configure_manifest_url("http://example.com/manifest.json"), false, "reject insecure manifest URL"],
        [downloader.configure_manifest_url("https://example.com/manifest.json"), true, "accept HTTPS manifest URL"]
    ]
    for check in checks:
        if check[0] != check[1]:
            push_error("[ContentDeliveryTest] FAIL: " + str(check[2]))
            quit(1)
            return

    var probe_path := "user://content-delivery-hash-probe.tmp"
    var probe := FileAccess.open(probe_path, FileAccess.WRITE)
    if probe == null:
        push_error("[ContentDeliveryTest] Could not create hash probe")
        quit(1)
        return
    probe.store_string("WISE CITY content integrity probe")
    probe.close()
    var context := HashingContext.new()
    context.start(HashingContext.HASH_SHA256)
    context.update("WISE CITY content integrity probe".to_utf8_buffer())
    var expected := context.finish().hex_encode()
    var actual := downloader._sha256_file(probe_path)
    DirAccess.remove_absolute(ProjectSettings.globalize_path(probe_path))
    if actual != expected:
        push_error("[ContentDeliveryTest] FAIL: file SHA-256 does not match expected digest")
        quit(1)
        return

    print("[ContentDeliveryTest] PASS: 11 validation checks and streaming file SHA-256")
    quit(0)
