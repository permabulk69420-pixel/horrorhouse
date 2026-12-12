# Morrow House

A night-time Victorian estate for Meta Quest 3, built in Godot 4.7.2. Start inside the iron gate, walk between the oaks and follow the porch lights into the stair hall.

![Approach from the driveway, captured in Godot](docs/approach.jpg)

## Try it on Quest

1. Download the signed `MorrowHouse.apk`. For builds from GitHub, open [Quest APK runs](https://github.com/permabulk69420-pixel/horrorhouse/actions/workflows/quest.yml), select a successful run and download the **MorrowHouse.apk** artifact while signed in.
2. Enable Developer Mode for the Quest, connect by USB and accept the debugging prompt in the headset. Sideload using Meta Quest Developer Hub, SideQuest or `adb install -r MorrowHouse.apk`.
3. Launch **Morrow House** under **Unknown Sources**. The left stick moves in the direction you look. The right stick turns smoothly around your current head position.

These are development builds using the release runtime. Fresh CI machines generate different development keys. If Android reports `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, uninstall the previous Morrow House build before installing the replacement. This walkthrough stores no progress. The package ID is `com.permabulk.morrowhouse`.

## Controller hands

You start with empty hands. The torch and the performance overlay are both hidden.

| Control | Result |
| --- | --- |
| **A** on the right or **X** on the left | Cycle through Kite → Jackal → Rill torch → Kestrel machete → empty. Press the opposite side’s button to transfer the current prop. |
| **B** | Switch the Rill beam on or off when the torch is selected in either hand. The beam starts on the first time the torch appears. |
| **Y** or **F3** on desktop | Toggle the performance overlay. |
| Free controller grip | Blend into the second hand pose near Jackal’s other marker. Release or move away to detach. |

The avatar uses the Touch controllers. As described in [Godot’s OpenXR action map guide](https://docs.godotengine.org/en/stable/tutorials/xr/xr_action_map.html), the orientation of the `grip` pose varies across devices. The hands combine the position of `grip` with the orientation of `aim` in the same tracking space. When the forward pose drops out, the last relative rotation follows the controller until tracking resumes. Optical hand tracking is off.

The Rill light follows its model’s `Beam_Origin` with a 23° half-angle and a 15 m falloff limit. The light and model disappear together on tracking loss or when switching props. The remaining props are visual only.

## Explore the estate

From the parlour, walk into the music room overlooking the drive. From the library, take the garden walk to the north wing for billiards and the study. The scullery and pantry sit off the kitchen in the east wing.

Upstairs there are five bedrooms and a nursery. The Blue room has a private sitting room over the music room, a dressing area and a bathroom. Follow the long gallery north for the Fern and twin bedrooms and a shared bath, or east for the Rose bedroom and another bath. The Gold room and nursery each open onto the landing.

The 21 doors stand open on separate hinge nodes. The walkthrough has no inventory, puzzles or enemies.

[View the scale floor plan](docs/plan.svg) · [See the previous build’s close-ups of the fittings](docs/details.jpg)

![The stairs, balconies, halls, parlour and dining room in Godot](docs/rooms.jpg)

## Run and build

The baked estate and all textures are committed. Desktop development only needs Godot 4.7.2. Run `godot --headless --xr-mode off --import` once, then `godot --xr-mode off`. Use WASD and mouse, or left and right arrows to turn. Escape frees the pointer and a click captures it again.

The [workflow](.github/workflows/quest.yml) builds on pushes to main and manual runs. For a local Linux build, put Godot on PATH, install the matching Android export templates and configure the Android SDK and JDK paths in Godot's editor settings. Set `JAVA_HOME` to JDK 17 and `ANDROID_HOME` to an SDK with Android 36, build tools 36.1.0 and platform tools. Run `bash tools/quest.sh`. It installs the pinned OpenXR Vendors plugin with a SHA-256 check, tests the scene, exports the ARM64 Gradle build, verifies the signature and checks the packaged assets and manifest. The output is `build/MorrowHouse.apk`. The first Gradle build needs network access. Godot's three `GODOT_ANDROID_KEYSTORE_RELEASE_*` environment variables can supply a persistent signing identity.

To test the imported scene, run the command below. It walks the routes with the actual player capsule, checks camera rotation, sweeps all door colliders through their opening arcs, checks furniture footprints and pantry access, and verifies material bindings.

```sh
godot --headless --xr-mode off --fixed-fps 72 --script tools/walk_test.gd
```

On a machine with a display, `godot --xr-mode off --audio-driver Dummy --script tools/views.gd -- gate stair parlour` writes PNGs under /tmp. Omit the arguments after the script name to capture all views.

## Avatar assets and poses

The hand models, animations and skin textures come from the [Skatepark Godot project](https://github.com/permabulk69420-pixel/Skatepark-godot/tree/c8823eba50a3092c5395ead235f7e8761640e623) on branch `ccr-c564a031-w67ts5`. The [skin provenance and CC0 notice](notices/hand_skin/) apply to the skin assets. The two Blender props were supplied separately. `tools/export_prop.py` exports their static geometry, maps and authored markers. The two Blender source files stay outside the project. The supplied Rill-04 and Kestrel-07 GLBs live in `vr/props` with their authored markers and extracted texture maps.

The offline solver deforms each hand against the imported mesh and saves separate left and right poses. A mirrored wrist target keeps the Rill and Kestrel poses from rolling underneath the models. To regenerate `vr/poses.json`, install NumPy and SciPy and run `OPENBLAS_NUM_THREADS=1 python3 tools/fit_avatar.py` from the project root. Godot blends the saved poses at runtime. The house bake also writes `vr/room_light.png`, which lights the avatar as it moves between rooms.

Run `godot --headless --xr-mode off --script tools/vr_preview.gd` to check the avatar, control mappings and tracking loss with simulated XR trackers. Omit `--headless` on a machine with a display to capture the poses, beam and overlay under `/tmp/morrow-*.png`.

## Furniture in Blender

Open [Morrow.blend](art_source/Morrow.blend) in Blender 4.3. The scene selector switches between **Bedsteads** and **Parlour**. The studio lights and cameras are for inspecting the models. In the game the furniture picks up light and casts shadows in its own room.

![Blender studio renders of the three beds, settee, chairs, table and lamp](docs/furniture.jpg)

The eight asset collections are the editable source. Their collection offsets mark the placement origins and the custom `yaw` property records the rotation in the studio. The exporter reads the evaluated meshes and curves, UVs, split normals and the `surface` and `tint` material properties. The `detail` flag on small ornaments lets the exporter omit them from distant views.

Save edits to the Blender file and run `bash tools/bake.sh` to rebuild the estate. The exported game uses the baked scene, so the Blender file stays out of the APK.

## Editing the house

- `house.tscn` combines the estate, sky, audio and player. One unit equals one metre. The front faces +Z and the upper floor is 3.6 m above the vestibule.
- `walk.gd` handles local-floor OpenXR tracking, head-relative movement and turn pivot correction. The controller input is the default OpenXR primary axis. The stairs have a smooth collision ramp.
- `art/estate.scn` is generated. Instantiate it in another scene or edit the generators for permanent changes. Each room has batched meshes and solid collision. The `Door_*` pivots contain both leaf geometry and collision. Before adding interactive doors, account for the static shadows baked in their open positions.
- `tools/workshop.py` imports the asset collections, then combines them with the vase, rocking horse and rolled-rim bathtub from the Blender script. `house.py`, `wings.py`, `rooms.py` and `details.py` lay out the architecture and furnishings. `craft.py` shapes the tableware, tap fittings, sconces and chandeliers. `test_geometry.py` checks vessel and tread closure, the curved gate rail and duplicate stair faces during a bake. Run `python3 tools/plan.py` after baking to redraw the plan from the collision data.
- `grounds.py` places the trees and paths. `woodland.py` creates the trunks, roots, branching crowns and understory from a seed at each tree location. Godot uses simpler triangles on the same baked vertices for distant oaks. `sprays.py` draws the four twig and leaf patterns that share one cutout texture. `weave.py` draws the hall runner and the bedroom and library rugs.
- `tools/bake.cpp` uses Embree to trace moonlight, lamps and light coming through selected windows. Each light sends out rays to estimate a single diffuse bounce off nearby surfaces. This gives the banisters and doorway edges some light even when the fixture is out of sight. The bake checks for obstructions on both legs of the bounce. `pack.py` packs larger surfaces into a 4096² atlas and shades small props per vertex. `pack.gd` saves a compressed Godot scene. Rebuild with `bash tools/bake.sh` on Linux using Blender 4.3, Python 3.12, NumPy, Pillow, g++ with OpenMP and Embree 4 development files. For a quicker iteration use `QUALITY=2 DENSITY=18 bash tools/bake.sh`. Rerun with the defaults before committing both `art/estate.scn` and `art/light.png`. Their lightmap coordinates must match.
- `tools/textures.py` optionally fetches CC0 scans from [Poly Haven](https://polyhaven.com/textures) and combines diffuse, normal and AO detail offline. The source asset IDs are listed in the script. `ornament.py` generates the wallpaper, rug, signage, clock face and cloud noise. `icon.py` draws the launcher icon. `sound.py` synthesizes looping wind, wood, clock and ember sounds. These optional scripts also use SciPy, Liberation Serif, curl and FFmpeg. The four paintings in `art/portraits.png` are original AI-generated artwork. Engine and plugin notices are in `notices/`.

## Performance checks

The overlay updates twice a second. FPS and milliseconds per frame come from the number of frames Godot draws over elapsed wall time. These are application frame intervals. They include time spent waiting for presentation. Triangles and draw calls come from Godot’s visible and shadow counters for the latest main viewport frame, excluding the 2D text viewport. The renderer determines which passes it reports. When hidden, the panel stops sampling and redrawing.

The build requests 72 Hz when advertised and medium fixed foveation, with 2× MSAA and the OpenGL Compatibility renderer. SpaceWarp is off. In the earlier estate benchmark with the controller hands hidden, the busiest sampled desktop view drew 1,761,364 triangles in 472 draw calls looking in from the gate at 1152 × 720. Godot counts the primitives submitted for each frame. The meshes here all use triangles, so a primitive counts as one rendered triangle. These figures are for a single desktop view. On Quest, check frame time and compositor drops with OVR Metrics Tool. A native 72 Hz frame has about 13.9 ms.
