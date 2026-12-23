#!/usr/bin/env bash
# Optional offline art rebuild. The APK build uses the committed scene instead.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p tools/cache
blender --background --factory-startup --python-exit-code 1 --python tools/workshop.py
blender --background --disable-autoexec art_source/Oaks.blend --python-exit-code 1 --python tools/export_trees.py
blender --background --disable-autoexec art_source/CarriageHouse.blend --python-exit-code 1 --python tools/export_carriage.py
blender --background --factory-startup --python-exit-code 1 --python tools/lighthouse.py
blender --background --disable-autoexec art_source/Light.blend --python-exit-code 1 --python tools/export_carriage.py
blender --background --factory-startup --python-exit-code 1 --python tools/cove.py
blender --background --disable-autoexec art_source/Cove.blend --python-exit-code 1 --python tools/export_carriage.py
python3 tools/ripples.py
python3 tools/shore_sounds.py
python3 tools/brands.py
python3 tools/suncrest_art.py
python3 tools/bolts.py
python3 tools/finds_art.py
blender --background --factory-startup --python-exit-code 1 --python tools/finds.py
blender --background --disable-autoexec art_source/Wardrobes.blend --python-exit-code 1 --python tools/export_carriage.py
blender --background --disable-autoexec art_source/Rook.blend --python-exit-code 1 --python tools/export_carriage.py
python3 tools/paths.py
python3 tools/test_geometry.py
g++ -std=c++17 -O3 -ffast-math -fopenmp -fPIC -shared tools/bake.cpp -lembree4 -o tools/cache/bake.so
python3 tools/make.py
g++ -std=c++17 -O3 -fopenmp -fPIC -shared tools/visibility.cpp -o tools/cache/visibility.so
python3 tools/visibility.py
for area in approach cutting station east; do python3 tools/roads.py "$area"; done
python3 tools/headland.py
python3 tools/suncrest.py
godot --headless --xr-mode off --import
godot --headless --xr-mode off --script tools/pack.gd
for area in approach cutting station headland east suncrest; do
    godot --headless --xr-mode off --script tools/pack.gd -- "$area"
done
godot --headless --xr-mode off --fixed-fps 72 --script tools/walk_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/road_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/suncrest_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/coast_test.gd
