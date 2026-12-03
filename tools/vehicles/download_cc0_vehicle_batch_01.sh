#!/usr/bin/env bash
set -euo pipefail
ROOT="assets/models/external/cc0_vehicles"
mkdir -p "$ROOT/static" "$ROOT/animated"
while read -r name digest; do
  curl --fail --location --retry 3 "https://cdn.mint.gg/owned-artifacts/$digest" -o "$ROOT/static/$name.glb"
  test "$(stat -c%s "$ROOT/static/$name.glb")" -gt 500000
  test "$(head -c 4 "$ROOT/static/$name.glb")" = "glTF"
done <<'MODELS'
black_suv 888cbe2c9ab99868c0c5ee4f7e2a43b6dc75972c53bccf013422f2a2be323089
yellow_taxi_cab 6b6203883c279bfad13d080cf069b777eb0ae4cc70e04533f9e52360c744ad91
white_ambulance cfcac5c511c1bbb21b9449bbd56a5256b29c31762946c5b8ced3b1f7339da50b
red_sports_car a48562173ee793d79703636cb0ccc623ae9b75bd3299837797fbad45f7dc6946
city_transit_bus 61cc50d5a53f04b70873b4048280e19dcd3c07806ef19a7b7fe96adb1ad4b49a
blue_pickup_truck 94cdd5d52a8cc9f94a3f8f31dc74f6e0e10eb6575ed735cc589f81312bd512d8
white_electric_car 77b77d454a8524b0ad2477b22bda11a5035b9eb7b6164c465ea7f66b03962448
MODELS
curl --fail --location --retry 3 "https://mint.gg/examples/free-model-options/patrol-cruiser.glb" -o "$ROOT/animated/patrol_cruiser_wheel_roll.glb"
test "$(stat -c%s "$ROOT/animated/patrol_cruiser_wheel_roll.glb")" -gt 500000
test "$(head -c 4 "$ROOT/animated/patrol_cruiser_wheel_roll.glb")" = "glTF"
cat > "$ROOT/CC0_LICENSES.md" <<'EOF'
# CC0 vehicle asset sources

The seven static display/traffic models and the animated patrol cruiser are published by Mint as CC0 1.0 Universal assets for commercial use. The static models have one mesh each; they are suitable for display and traffic dressing until their wheel geometry is separated and vehicle physics is configured. The patrol cruiser includes four independently rotatable wheels and a wheel-roll animation clip.

- Black SUV: https://mint.gg/free-3d-models/black-suv
- Yellow Taxi Cab: https://mint.gg/free-3d-models/yellow-taxi-cab
- White Ambulance: https://mint.gg/free-3d-models/white-ambulance
- Red Sports Car: https://mint.gg/free-3d-models/red-sports-car
- City Transit Bus: https://mint.gg/free-3d-models/city-transit-bus
- Blue Pickup Truck: https://mint.gg/free-3d-models/blue-pickup-truck
- White Electric Car: https://mint.gg/free-3d-models/white-electric-car
- Animated patrol cruiser: https://mint.gg/free-3d-models/black-and-white-police-car

CC0 1.0 permits commercial use, modification and redistribution without attribution. Source links are retained for provenance.
EOF
echo "Downloaded and validated 8 CC0 vehicle GLBs."
