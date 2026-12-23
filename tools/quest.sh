#!/usr/bin/env bash
# Build a sideloadable ARM64 APK. Use a consistent development key if supplied.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}"
: "${JAVA_HOME:?Set JAVA_HOME to a JDK 17 installation}"
test -d addons/godotopenxrvendors || bash tools/vendors.sh
mkdir -p build
touch build/.gdignore
godot --headless --xr-mode off --import
godot --headless --xr-mode off --fixed-fps 72 --script tools/walk_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/road_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/suncrest_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/coast_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/vr_preview.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/zombie_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/door_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/pack_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/weather_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/finds_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/gun_test.gd
if [[ -z "${GODOT_ANDROID_KEYSTORE_RELEASE_PATH:-}" ]]; then
    # Godot creates the development keystore on first editor startup.
    export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="${XDG_DATA_HOME:-$HOME/.local/share}/godot/keystores/debug.keystore"
    export GODOT_ANDROID_KEYSTORE_RELEASE_USER=androiddebugkey
    export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=android
fi
test -f "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH"
apk=build/MorrowHouse.apk
godot --headless --xr-mode off --install-android-build-template --export-release Quest "$apk"
sdk="$ANDROID_HOME/build-tools/36.1.0"
"$sdk/apksigner" verify --verbose "$apk"
"$sdk/aapt" dump xmltree "$apk" AndroidManifest.xml > build/manifest.txt
for tag in android.hardware.vr.headtracking com.oculus.intent.category.VR com.oculus.supportedDevices quest3; do
    grep -qF "$tag" build/manifest.txt
done
if grep -Fq 'EYE_TRACKING' build/manifest.txt; then
    echo 'Unexpected eye-tracking permission' >&2
    exit 1
fi
unzip -Z1 "$apk" >build/contents.txt
for asset in lib/arm64-v8a/libopenxr_loader.so lib/arm64-v8a/libgodotopenxrvendors.so assets/art/{estate,approach,cutting,station,headland,east,suncrest}.scn assets/paving.gdshader assets/tube.gdshader assets/twig.gdshader assets/vr/poses.json assets/headland.gdshader assets/sea.gdshader assets/vr/{room,approach,cutting,station,headland,east,suncrest}_shelter.json assets/vr/finds_{estate,station}.json; do
    grep -Fxq "$asset" build/contents.txt
done
for resource in brands.jpg bitumen.jpg bitumen_relief.jpg slab.jpg slab_relief.jpg enamel.jpg zinc.jpg shale.jpg \
    shutter.jpg blockwork.jpg verge.ogg ballast.ogg station_light.png approach_light.png cutting_light.png headland_light.png \
    shops.jpg suncrest.jpg east_light.png suncrest_light.png east_shelter.png suncrest_shelter.png \
    cliff.jpg cliff_relief.jpg shingle.jpg ripple.png ways.png shore.png footing_coast.png headsigns.jpg surf.ogg swell.ogg cave.ogg foghorn.ogg \
    fieldstone.jpg fieldstone_relief.jpg barnwood.jpg barnwood_relief.jpg gravel.jpg straw.jpg track.jpg oak_bark.jpg trunk.glb kite.wav jackal.wav pump_unlatch.ogg pump_back.ogg pump_forward.ogg pump_lock.ogg land.wav touch.wav twig.png indigo.jpg myrtle.jpg runner.jpg light.png room_light.png LeftHand.glb RightHand.glb visual.glb Rill-04.glb Kestrel-07.glb; do
    grep -Fq "assets/.godot/imported/$resource-" build/contents.txt
done
sha256sum "$apk"
