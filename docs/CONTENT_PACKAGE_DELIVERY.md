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

## Pre-world bootstrap

The Android startup scene is now `scenes/bootstrap.tscn`, a lightweight
Control scene with no city-world script preloads. When a deployment build
provides an HTTPS manifest URL, this bootstrap validates the manifest,
downloads/resumes packages, checks their SHA-256 digests, mounts verified PCKs,
and only then opens `scenes/main.tscn`. A failed download stays in the bootstrap
and offers retry; the world scene is not instantiated first. The in-world
onboarding downloader skips duplicate work after successful bootstrap delivery.

When no manifest URL is configured, the bootstrap opens the embedded game
content for development compatibility. This is **not** proof of a production
content split. The current export preset still needs a curated dependency
closure and separate asset export, plus a real HTTPS origin and signed-manifest
verification before public rollout. CI runtime checks verify that the bootstrap
scene loads and is configured as the startup scene; Android device download and
installation tests remain separate release gates.
