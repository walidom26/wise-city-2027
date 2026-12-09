#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="v0.4.0"
URL="https://github.com/NodotProject/godot-livekit/releases/download/${VERSION}/godot-livekit-release.zip"
SHA256="8e4bb075f151b4930444baaaa4f25fe8fad8a51cbcec50c4d8692a935e589bed"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if ! command -v curl >/dev/null 2>&1 || ! command -v unzip >/dev/null 2>&1 || ! command -v sha256sum >/dev/null 2>&1; then
    echo "Missing required tools: curl, unzip, sha256sum." >&2
    exit 2
fi

mkdir -p "$ROOT/addons"
if [[ -f "$ROOT/addons/godot-livekit/godot-livekit.gdextension" \
    && -f "$ROOT/addons/godot-livekit/bin/libwebrtc.jar" \
    && -f "$ROOT/addons/godot-livekit/bin/libgodot-livekit.android.arm64.so" ]]; then
    echo "Godot LiveKit ${VERSION} Android arm64 files are already installed."
    exit 0
fi

echo "Downloading verified Godot LiveKit ${VERSION} release (about 130 MB)..."
curl --fail --location --retry 3 --output "$TMP/godot-livekit.zip" "$URL"
echo "${SHA256}  $TMP/godot-livekit.zip" | sha256sum --check -

mkdir -p "$TMP/unpacked"
unzip -q "$TMP/godot-livekit.zip" 'addons/godot-livekit/*' -d "$TMP/unpacked"
ADDON="$TMP/unpacked/addons/godot-livekit"

for required in \
    "$ADDON/godot-livekit.gdextension" \
    "$ADDON/bin/libwebrtc.jar" \
    "$ADDON/bin/libgodot-livekit.android.arm64.so" \
    "$ADDON/bin/android-arm64/liblivekit.so" \
    "$ADDON/bin/android-arm64/liblivekit_ffi.so"; do
    if [[ ! -f "$required" ]]; then
        echo "Release archive is incomplete; missing: ${required#"$ADDON"/}" >&2
        exit 3
    fi
done

rm -rf "$ROOT/addons/godot-livekit"
cp -a "$ADDON" "$ROOT/addons/godot-livekit"
echo "Installed verified Godot LiveKit ${VERSION} into addons/godot-livekit."
echo "Godot 4.5+ required; Android export must use Gradle Build and Record Audio permission."
