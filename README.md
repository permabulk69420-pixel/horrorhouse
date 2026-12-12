# Morrow House

A night-time Victorian estate for Meta Quest 3, built in Godot 4.7.2. Start inside the iron gate, walk between the oaks and follow the porch lights into the stair hall.

![Approach from the driveway, captured in Godot](docs/approach.jpg)

## Try it on Quest

1. Download the signed `MorrowHouse.apk`. For builds from GitHub, open [Quest APK runs](https://github.com/permabulk69420-pixel/horrorhouse/actions/workflows/quest.yml), select a successful run and download the **MorrowHouse.apk** artifact while signed in.
2. Enable Developer Mode for the Quest, connect by USB and accept the debugging prompt in the headset. Sideload using Meta Quest Developer Hub, SideQuest or `adb install -r MorrowHouse.apk`.
3. Launch **Morrow House** under **Unknown Sources**. The left stick moves in the direction you look. The right stick turns smoothly around your current head position. Press **A** on the right controller to toggle the headlamp. It starts off.

These are development builds using the release runtime. Fresh CI machines generate different development keys. If Android reports `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, uninstall the previous Morrow House build before installing the replacement. This walkthrough stores no progress. The package ID is `com.permabulk.morrowhouse`.

## Explore the estate

From the parlour, walk into the music room overlooking the drive. From the library, take the garden walk to the north wing for billiards and the study. The scullery and pantry sit off the kitchen in the east wing.

Upstairs there are five bedrooms and a nursery. The Blue room has a private sitting room over the music room, a dressing area and a bathroom. Follow the long gallery north for the Fern and twin bedrooms and a shared bath, or east for the Rose bedroom and another bath. The Gold room and nursery each open onto the landing.

The 21 doors stand open on separate hinge nodes. This build focuses on the house and movement. It has no hand models, inventory, puzzles or enemies.

[View the scale floor plan](docs/plan.svg) · [See the previous build’s close-ups of the fittings](docs/details.jpg)

![Interior views from the desktop renderer, including the twin room with the headlamp off and on](docs/rooms.jpg)

## Run and build

The baked estate and all textures are committed. Desktop development only needs Godot 4.7.2. Run `godot --headless --xr-mode off --import` once, then `godot --xr-mode off`. Use WASD and mouse, or left and right arrows to turn. F toggles the headlamp. Escape frees the pointer and a click captures it again.

The [workflow](.github/workflows/quest.yml) builds on pushes to main and manual runs. For a local Linux build, put Godot on PATH, install the matching Android export templates and configure the Android SDK and JDK paths in Godot's editor settings. Set `JAVA_HOME` to JDK 17 and `ANDROID_HOME` to an SDK with Android 36, build tools 36.1.0 and platform tools. Run `bash tools/quest.sh`. It installs the pinned OpenXR Vendors plugin with a SHA-256 check, tests the scene, exports the ARM64 Gradle build, verifies the signature and checks the packaged assets and manifest. The output is `build/MorrowHouse.apk`. The first Gradle build needs network access. Godot's three `GODOT_ANDROID_KEYSTORE_RELEASE_*` environment variables can supply a persistent signing identity.

To test the imported scene, run the command below. It walks the routes with the actual player capsule, checks camera rotation, sweeps all door colliders through their opening arcs, checks furniture footprints and pantry access, and verifies material bindings.

```sh
godot --headless --xr-mode off --fixed-fps 72 --script tools/walk_test.gd
```

On a machine with a display, `godot --xr-mode off --audio-driver Dummy --script tools/views.gd -- gate stair parlour` writes PNGs under /tmp. Omit the arguments after the script name to capture all views.

## Editing the house

- `house.tscn` combines the estate, sky, audio and player. One unit equals one metre. The front faces +Z and the upper floor is 3.6 m above the vestibule.
- `walk.gd` handles local-floor OpenXR tracking, head-relative movement and turn pivot correction. The controller input is the default OpenXR primary axis. The stairs have a smooth collision ramp.
- `art/estate.scn` is generated. Instantiate it in another scene or edit the generators for permanent changes. Each room has batched meshes and solid collision. The `Door_*` pivots contain both leaf geometry and collision. Before adding interactive doors, account for the static shadows baked in their open positions.
- `tools/workshop.py` models furniture and the rolled-rim bathtub in background Blender. `house.py`, `wings.py`, `rooms.py` and `details.py` lay out the architecture and furnishings. `craft.py` shapes the tableware, tap fittings, sconces and chandeliers. `test_geometry.py` checks the winding and closure of the vessel meshes during a bake. Run `python3 tools/plan.py` after baking to redraw the plan from the collision data.
- `grounds.py` places the trees and paths. `woodland.py` creates the trunks, roots, branching crowns and understory from a seed at each tree location. Godot uses simpler triangles on the same baked vertices for distant oaks. `sprays.py` draws the four twig and leaf patterns that share one cutout texture. `weave.py` draws the hall runner and the bedroom and library rugs.
- `tools/bake.cpp` uses Embree to trace moonlight, 42 local light sources and occlusion. Window frames interrupt the moonlight. Lamps cast light on nearby surfaces with a small amount of fill that falls away in shadow. The headlamp uses a real-time spotlight. Its shadow pass skips the woodland and roof to limit the extra work on Quest. `pack.py` packs larger surfaces into a 4096² atlas and shades small props per vertex. `pack.gd` saves a compressed Godot scene. Rebuild with `bash tools/bake.sh` on Linux using Blender 4.3, Python 3.12, NumPy, Pillow, g++ with OpenMP and Embree 4 development files. For a quicker iteration use `QUALITY=2 DENSITY=18 bash tools/bake.sh`. Rerun with the defaults before committing both `art/estate.scn` and `art/light.png`. Their lightmap coordinates must match.
- `tools/textures.py` optionally fetches CC0 scans from [Poly Haven](https://polyhaven.com/textures) and combines diffuse, normal and AO detail offline. The source asset IDs are listed in the script. `ornament.py` generates the wallpaper, rug, signage, clock face and cloud noise. `icon.py` draws the launcher icon. `sound.py` synthesizes looping wind, wood, clock and ember sounds. These optional scripts also use SciPy, Liberation Serif, curl and FFmpeg. The four paintings in `art/portraits.png` are original AI-generated artwork. Engine and plugin notices are in `notices/`.

## Performance checks

The build requests 72 Hz when advertised and medium fixed foveation, with 2× MSAA and the OpenGL Compatibility renderer. SpaceWarp is off. The busiest sampled desktop view drew 1,609,238 triangles in 455 draw calls at 1152 × 720. Godot counts the primitives submitted for each frame. The meshes here all use triangles, so a primitive counts as one rendered triangle. A shadow pass can draw the same triangles again. These figures are for a single desktop view. On Quest, check frame time and compositor drops with OVR Metrics Tool. A native 72 Hz frame has about 13.9 ms.
