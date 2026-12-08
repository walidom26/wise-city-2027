# WISE CITY content package manifest contract

The client-side downloader is registered as the `ContentPackages` autoload.
It deliberately ships with no production URL. Configure
`wise_city/content_manifest_url` in a deployment build or call
`ContentPackages.configure_manifest_url("https://…")` after obtaining a
trusted endpoint. Do not point production clients at an Actions artifact URL.

Manifest JSON:

```json
{
  "schema_version": 1,
  "game_version": "0.63.0",
  "packages": [
    {
      "id": "city-core-v1",
      "url": "https://downloads.example.invalid/releases/city-core-v1.pck",
      "path": "user://game_data/city-core-v1.pck",
      "size": 123456789,
      "sha256": "64-lowercase-hex-characters"
    }
  ]
}
```

Each package is downloaded with HTTP byte ranges in 4 MiB chunks. Existing
`.part` files are resumed, completed files are SHA-256 checked, and only
verified files are renamed into place. The origin must support HTTPS and
HTTP Range requests (206 Partial Content with a correct Content-Range).
The manifest endpoint itself must be trusted and delivered over HTTPS; package
hashes protect package transfer integrity but do not authenticate a malicious
manifest. A signed manifest and production release origin are still required
before public launch.

CI now exports one standalone Android PCK validation artifact and verifies its SHA-256 checksum. This confirms the Godot pack-export path, but the artifact is not a public download origin and still contains the project's current export-filter resource set.

This change provides the downloader service contract, not a published content
origin, not a production split between launcher and game assets, and not a completed launcher UI.


CI also runs `tests/test_content_delivery_runtime.gd` to exercise package ID/path validation, HTTPS manifest URL enforcement, SHA-256 format checks, and a real file-digest comparison before a build can pass.
