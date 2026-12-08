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
    var actual: String = str(downloader._sha256_file(probe_path))
    DirAccess.remove_absolute(ProjectSettings.globalize_path(probe_path))
    if actual != expected:
        push_error("[ContentDeliveryTest] FAIL: file SHA-256 does not match expected digest")
        quit(1)
        return


    var bootstrap_scene := load("res://scenes/bootstrap.tscn") as PackedScene
    if bootstrap_scene == null:
        push_error("[ContentDeliveryTest] FAIL: lightweight bootstrap scene cannot be loaded")
        quit(1)
        return
    var bootstrap_instance := bootstrap_scene.instantiate()
    if not bootstrap_instance is Control or bootstrap_instance.get_script() == null:
        push_error("[ContentDeliveryTest] FAIL: bootstrap scene does not have its Control script")
        quit(1)
        return
    bootstrap_instance.free()
    if str(ProjectSettings.get_setting("application/run/main_scene", "")) != "res://scenes/bootstrap.tscn":
        push_error("[ContentDeliveryTest] FAIL: project does not start from the lightweight bootstrap")
        quit(1)
        return
    if downloader.get("delivery_complete") != false:
        push_error("[ContentDeliveryTest] FAIL: delivery completion state is missing or has wrong default")
        quit(1)
        return

    var original_public_key: Variant = ProjectSettings.get_setting("wise_city/content_manifest_public_key_pem", "")
    ProjectSettings.set_setting("wise_city/content_manifest_public_key_pem", """-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAlehSWu9HwKaiuo0PyLVn
W1Cry0kr0Ycq0COE20edg2/dzKFDXb3eqbs37LWQG6A+b1L0R0b/b4NBquw2j1w9
GxTSTwADEGfr0aDzJtOGpHOi0/x2rkqwLBkIXWVZ2bAWhOmsZdZ7r1W/PmZsdlHP
pJxa6HDA+Wp6uDkOdGjjz4Q/1hCqOS6wlsSBIuGvZXhJgDhdaHEICbj9LCaln+XG
8ov1hTp3nzi3WzkWYrbw0Wemtx7NquRfCX0wIbI3lyCAyM1n4DbwR/lS0y8SyPn1
Jj2MF0tPquMJ7jicPusCuIyvrU9lP8P+5hxnW0J4I+aSP9Yd9jDipqPBIbjJTvpb
PwfUC9sRaW0PLTepv5Eomln3VD28D3j7AIIY8LKeztIGZtsJZsgUSY/hN6vARPLZ
768H4k+0IcaZwBXEcWBjY1wvL9fg5uTeaDq/IL/SC4xrYDNCIZhGG3ZW0iXSSVh+
GhDEF2gwHF94GtsBXig1h1vEAMdl3W/Q3pNQPvlKXPY3AgMBAAE=
-----END PUBLIC KEY-----""")
    var signed_probe := {
        "schema_version": 1,
        "game_version": "test",
        "packages": [],
        "signature": {
            "algorithm": "rsa-pkcs1v15-sha256",
            "encoding": "base64",
            "payload": "eyJnYW1lX3ZlcnNpb24iOiJ0ZXN0IiwicGFja2FnZXMiOltdLCJzY2hlbWFfdmVyc2lvbiI6MX0=",
            "value": "aFQQ8zEd2gFAvEUM1G/Q8x9Zc6lQUIia2pvNYG/IhHdoA3KTdxB1ECeRHWU3NwX9RfHxMI0e1yZ8lW77VC2Tb1zRWBTXZ0qgJNALrQ9XP8SB+1Oax3fHKQq6A8se0WUStnx8FBog8TmKCSCKf9VKvsvQgc61mslD1wWCyf6g6ts8thBieAUo4a+f3AhXch1EKdDNvYbV1sbOEoXA6Nm6sQ8Hi0Ya6kDbUmVweW9Itu4GjlPdnxGQW5nxYOZ4q6TvaRCMgbXf1ZBgxbqMT+iCiLSOzUX2cnWSi9HtNNF2X2PxnClQ3/Bmh4fWlaoIkdcx+y2Q3ysPBo3wgbcCK4G1FhaWInXqViapkrlD/Dx9Ty6si0pMUsbqy55xthapKjZjmuL0/imDLE0lmfIFcJ4/izGa3b7R2Oc496sw57V0SxuGe+1MtM8eDj8NhFw6PaKscwtnK/+C9l3LenWJskZW6Nf62MVbFJ9XdKeQtkFY+w+IB4eNCxlNgkIrLMx+TvfB"
        }
    }
    if not downloader._verify_manifest_signature(signed_probe):
        push_error("[ContentDeliveryTest] FAIL: valid RSA manifest signature was not accepted")
        quit(1)
        return
    var tampered_probe: Dictionary = signed_probe.duplicate(true)
    tampered_probe["game_version"] = "tampered"
    if downloader._verify_manifest_signature(tampered_probe):
        push_error("[ContentDeliveryTest] FAIL: tampered signed manifest was accepted")
        quit(1)
        return
    if downloader._verify_manifest_signature({"schema_version": 1}):
        push_error("[ContentDeliveryTest] FAIL: unsigned manifest was accepted")
        quit(1)
        return
    ProjectSettings.set_setting("wise_city/content_manifest_public_key_pem", original_public_key)

    print("[ContentDeliveryTest] PASS: validation, RSA signature verification/rejection, streaming SHA-256 and pre-world bootstrap structure")
    quit(0)
