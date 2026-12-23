# Morrow House

A country estate, petrol station, lighthouse and shopping centre for Meta Quest 3, built in Godot 4.7.2. Start inside the iron gate. Follow the porch lights to the Victorian house or walk out to the crossroads. Turn left for Suncrest, right for Rook Fuel or continue straight to Morrow Head.

![Approach from the driveway, captured in Godot](docs/approach.jpg)

## Try it on Quest

1. Download the signed `MorrowHouse.apk`. For builds from GitHub, open [Quest APK runs](https://github.com/permabulk69420-pixel/horrorhouse/actions/workflows/quest.yml), select a successful run and download the **MorrowHouse.apk** artifact while signed in.
2. Enable Developer Mode for the Quest, connect by USB and accept the debugging prompt in the headset. Sideload using Meta Quest Developer Hub, SideQuest or `adb install -r MorrowHouse.apk`.
3. Launch **Morrow House** under **Unknown Sources**. The left stick moves in the direction you look. The right stick turns smoothly around your current head position.

These are development builds using the release runtime. Fresh CI machines generate different development keys. If Android reports `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, uninstall the previous Morrow House build before installing the replacement. This walkthrough stores no progress. The package ID is `com.permabulk.morrowhouse`.

## Controller hands

Walk a couple of steps forward from the gate. Kite and Jackal are on the travel trunk on the right side of the drive. Point an empty hand within a metre of either pickup and a gold line marks which one will snap to that hand. You can carry one in each hand or use the torch alongside one.

| Control | Result |
| --- | --- |
| **Grip** | Hold to pick up the indicated object. Release to drop it with the motion of the hand. |
| **Controller trigger** | Fire one shot per press. A recorded report, muzzle flash that briefly lights the room, smoke, recoil kick and haptic pulse give feedback, and shots leave sparks, dust and bullet holes. Loose objects can move on contact. |
| **Free grip** at Jackal’s second marker | The second controller drives the pump animation. Completing the animation enables the next shot. Release or move away to detach. |
| **A** or **X** on the controller holding Jackal | Play the same animation one-handed. |
| **A** or **X** on a free hand | Cycle through Rill torch → Kestrel machete → empty. Press the opposite free hand’s button to transfer the accessory. |
| **B** | Switch the Rill beam on or off when the torch is selected in either hand. The beam starts on the first time the torch appears. |
| **Y** or **F3** on desktop | Toggle the performance overlay. |
| **Left stick click** | Run at three times walking speed until you let go of the stick. |
| **Tap the watch** with the right index finger | Open the pack: point the right hand's laser at an item and pull the trigger to take it out. Tap again or choose Close to shut it. The watch shows the time and how full the pack is. |
| **Let go at your chest** | Pack what that hand holds, if it fits. Kite takes 1 of the 6 slots and Jackal 2. A full pack drops it with a double knock. |
| **Let go of Kite at your right hip** | Holster it. Grip at the hip to draw. The machete hangs on the left hip whenever it is not in a hand: grip there to draw it, and grip there again with it to put it back. |
| **Grip** on a wardrobe knob | Hold and pull to swing the door. Let go and it coasts. Locked doors rattle and stay shut. |
| **Left stick click** or **F4** on desktop | While the overlay is open, toggle room culling for a comparison. Closing the overlay restores culling. |

The avatar uses the Touch controllers. As described in [Godot’s OpenXR action map guide](https://docs.godotengine.org/en/stable/tutorials/xr/xr_action_map.html), the orientation of the `grip` pose varies across devices. The hands combine the position of `grip` with the orientation of `aim` in the same tracking space. When the forward pose drops out, the last relative rotation follows the controller until tracking resumes. Optical hand tracking is off.

The Rill light follows its model’s `Beam_Origin` with a 23° half-angle and a 15 m falloff limit. The light and model disappear together on tracking loss or when switching props. The two pickups use arcade effects with unlimited shots. Their shots damage the test zombie at Rook Fuel, and so does a fast swing of the Kestrel machete.

## Suncrest Shopping Centre · v0.17

Leave the estate and turn **left at the Suncrest 400 m sign**. Follow the bends to the tall directory, then cross the car park to the curved canopy. The route from spawn to the doors measures 488 m. Allow about four minutes on foot or a minute and a half at a sprint.

![Suncrest from the car park, captured in Godot](docs/suncrest.jpg)

The centre is closed. Walk along the covered shopfronts past Palace 6 on the right and turn the corner to find the yellow-railed **Roof Access** stair. All three flights lead to the flat roof. The service lane continues around the back past the loading bays and returns on the supermarket side. Cars and trolleys are scenery. There is no interior or scene transition yet.

[Overhead layout with fog hidden](docs/suncrest-plan.jpg) · [Exterior tour](docs/suncrest-tour.jpg) · [After dark](docs/suncrest-night.jpg) · [View from the roof](docs/suncrest-roof.jpg)

## Rook Fuel

Turn around at spawn, walk through the open iron gate and take the right turn marked **Petrol 400 m**. Follow the bends to the neon price sign. The forecourt is 492 m from spawn, about 4 minutes 15 seconds at full walking speed. On the way back, turn left at the Morrow Estate sign.

A test zombie shambles in from the edge of the lot while you are at the servo, one at a time. Two Jackal shots or three Kite shots drop it, and a head shot counts for more. Another one comes a few seconds after the body clears. Its scratch takes a quarter of your health, shown as a red edge that fades as you recover; at zero the view goes black and you get up again with the zombie gone. Its voice comes from artisticdude's CC0 pack. `tools/zombie.py` retargets Quaternius's CC0 zombie walk, scratch, hits and death from `art_source/quaternius` onto `art_source/Wayfarer.glb`, and `tools/zombie_test.gd` checks the spawn, pathfinding, attack and respawn.

Explore the pump islands, enter the shop and walk between the shelves to reach the stockroom. A back passage connects it to the repair bay.

![Rook Fuel at night, including the wet forecourt, shop, repair bay and country road in Godot](docs/rook.jpg)

## Explore the estate

The stone wall now encloses 85 × 90 metres. Turn left just inside the iron gate and follow the gravel wheel tracks past the oaks. Both carriage doors stand open. Climb the stairs on the left to reach the hayloft, or walk through the doorway on the right to the workshop. Its side exit connects to the path behind the house.

The kitchen garden sits beyond the east wing. There are four raised beds, two trellises and a pair of casks. The beds are scenery for now. The path continues north to a closed timber gate.

![The barn, loft, workshop, hay cart, kitchen garden and service gate in Godot](docs/grounds.jpg)

From the parlour, walk into the music room overlooking the drive. From the library, take the garden walk to the north wing for billiards and the study. The scullery and pantry sit off the kitchen in the east wing.

Upstairs there are five bedrooms and a nursery. The Blue room has a private sitting room over the music room, a dressing area and a bathroom. Follow the long gallery north for the Fern and twin bedrooms and a shared bath, or east for the Rose bedroom and another bath. The Gold room and nursery each open onto the landing.

The 21 doors stand open on separate hinge nodes. The walkthrough has no inventory, puzzles or enemies.

[Grounds map](docs/grounds.svg) · [View the scale floor plan](docs/plan.svg) · [See the previous build’s close-ups of the fittings](docs/details.jpg)

![The stairs, balconies, halls, parlour and dining room in Godot](docs/rooms.jpg)

## Run and build

The seven baked scenes and all textures are committed. Desktop development only needs Godot 4.7.2. Run `godot --headless --xr-mode off --import` once, then `godot --xr-mode off`. Use WASD and mouse, or left and right arrows to turn. Escape frees the pointer and a click captures it again.

The [workflow](.github/workflows/quest.yml) builds on pushes to main and manual runs. For a local Linux build, put Godot on PATH, install the matching Android export templates and configure the Android SDK and JDK paths in Godot's editor settings. Set `JAVA_HOME` to JDK 17 and `ANDROID_HOME` to an SDK with Android 36, build tools 36.1.0 and platform tools. Run `bash tools/quest.sh`. It installs the pinned OpenXR Vendors plugin with a SHA-256 check, tests the scene, exports the ARM64 Gradle build, verifies the signature and checks the packaged assets and manifest. The output is `build/MorrowHouse.apk`. The first Gradle build needs network access. Godot's three `GODOT_ANDROID_KEYSTORE_RELEASE_*` environment variables can supply a persistent signing identity.

To test the imported scene, run the command below. It walks the routes with the actual player capsule, checks camera rotation, sweeps all door colliders through their opening arcs, checks furniture footprints and pantry access, and verifies material bindings.

```sh
godot --headless --xr-mode off --fixed-fps 72 --script tools/walk_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/road_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/suncrest_test.gd
godot --headless --xr-mode off --fixed-fps 72 --script tools/coast_test.gd
```

The road test walks from the gate through the shop, stockroom and garage and back. It checks that the estate and station are released at opposite ends and the estate visibility table is restored on return.

The Suncrest test crosses both streaming boundaries, checks rain cover and the closed doors, drops gear on the roof, circles the loading yard and crosses two parking aisles. On the return trip it checks that the centre and its lighting probes have been released.

On a machine with a display, `godot --xr-mode off --audio-driver Dummy --script tools/views.gd -- gate stair parlour` writes PNGs under /tmp. For Suncrest, use `-- turn east pylon carpark plaza suncrest shutters trolleys shops firestairs loading roof`. Add `--night` after the separator to capture the same views at 22:00 on wet ground. Omit the arguments after the script name to capture all views.

## Avatar assets and poses

The hand models, animations and skin textures come from the [Skatepark Godot project](https://github.com/permabulk69420-pixel/Skatepark-godot/tree/c8823eba50a3092c5395ead235f7e8761640e623) on branch `ccr-c564a031-w67ts5`. The [skin provenance and CC0 notice](notices/hand_skin/) apply to the skin assets. The two Blender props were supplied separately. `tools/export_prop.py` exports their geometry, movable layer, texture maps, collision boxes and authored markers. The two Blender source files stay outside the project. The supplied Rill-04 and Kestrel-07 GLBs live in `vr/props` with their authored markers and extracted texture maps.

The offline solver deforms each hand against the imported mesh and saves separate left and right poses. A mirrored wrist target keeps the Rill and Kestrel poses from rolling underneath the models. To regenerate `vr/poses.json`, install NumPy and SciPy and run `OPENBLAS_NUM_THREADS=1 python3 tools/fit_avatar.py` from the project root. Godot blends the saved poses at runtime. The house bake also writes `vr/room_light.png`, which lights the avatar as it moves between rooms.

The player uses collision layer 2, the static estate uses layer 1 and loose props use layer 4. The player can step over them. Tracked props stop colliding until released. A short tracking dropout preserves ownership for 0.45 seconds. A longer loss drops the object at its last tracked pose. The pickup controller uses Godot physics queries independently of the static visibility table.

To regenerate the trunk from the project root, run `blender -b --factory-startup -P tools/trunk.py`. To regenerate the original sound effects, run `python3 tools/foley.py` with NumPy and SciPy installed. The gunshots, footsteps and music are recordings credited in `notices/sounds.txt`. Footsteps follow `art/footing.png`, a map of boards, tile, rugs and gravel written by `tools/footing.py` during the house build.

Run `godot --headless --xr-mode off --fixed-fps 72 --script tools/vr_preview.gd` to check grip selection, release physics, game effects, two-hand animation, the overlay and tracking loss with simulated XR trackers. Omit `--headless` on a machine with a display to capture the poses, beam and overlay under `/tmp/morrow-*.png`.

## Furniture in Blender

Open [Morrow.blend](art_source/Morrow.blend) in Blender 4.3. The scene selector switches between **Bedsteads** and **Parlour**. The studio lights and cameras are for inspecting the models. In the game the furniture picks up light and casts shadows in its own room.

![Blender studio renders of the three beds, settee, chairs, table and lamp](docs/furniture.jpg)

The eight asset collections are the editable source. Their collection offsets mark the placement origins and the custom `yaw` property records the rotation in the studio. The exporter reads the evaluated meshes and curves, UVs, split normals and the `surface` and `tint` material properties. The `detail` flag on small ornaments lets the exporter omit them from distant views.

Save edits to the Blender file and run `bash tools/bake.sh` to rebuild the estate. The exported game uses the baked scene, so the Blender file stays out of the APK.

## Suncrest artwork

The centre is built in metres around (420, −0.6, 54). In `tools/suncrest.py` positive local Z points out of the front doors towards the road and positive X points towards the cinema. The solid main block measures 104 × 56 m. Its roof is 10.5 m above the pavement. `tools/carpark.py` builds the vehicles, trolleys and litter. `tools/suncrest_art.py` draws the shop signs, posters and direction signs with DejaVu fonts.

To rebuild just the new route after exporting the oak library and compiling the Embree baker as in `tools/bake.sh`, run the following from the repository root.

```sh
python3 tools/suncrest_art.py
python3 tools/roads.py approach
python3 tools/roads.py east
python3 tools/suncrest.py
godot --headless --xr-mode off --import
for area in approach east suncrest; do
    godot --headless --xr-mode off --script tools/pack.gd -- "$area"
done
```

## Station and road artwork

Open [Rook.blend](art_source/Rook.blend) in Blender 4.3 with its linked textures in `../art`. Save collection edits there and run `bash tools/bake.sh` to rebuild all seven scenes. Running `tools/rook.py` in Blender recreates the original source and overwrites manual edits.

- `tools/blendkit.py` contains the modelling helpers shared with the barn. `tools/export_carriage.py` exports the evaluated collections. `tools/roads.py` places the station and builds the road, cuttings, verges and lighting.
- `tools/dispenser.py` builds the fuel dispenser as one **Dispenser** collection, which stands behind the yard in Rook.blend. The four pumps on the islands are instances of it, so an edit to that collection changes all four. `tools/ute.py`, `tools/stock.py` and `tools/garage.py` model the ute, the shop stock and the repair bay and yard fittings. The exporter expands collection instances and keeps Blender's split normals on smooth-shaded faces.
- `tools/brands.py` draws the fictional branding, fuel prices, displays, packaging and road signs onto a shared 2K atlas. It uses Pillow, NumPy and DejaVu fonts. `tools/sound.py` synthesizes the roadside wind and electrical hum.
- `tools/textures.py` processes CC0 [Poly Haven](https://polyhaven.com/textures) scans for asphalt, concrete, blockwork, corrugated roofing, metal siding, rock and shutters. The source IDs are `asphalt_02`, `cracked_concrete_02`, `concrete_block_wall`, `worn_corrugated_iron`, `rusty_metal_sheet`, `rock_face_04` and `rusty_metal_shutter`.

## Carriage house and grounds

[CarriageHouse.blend](art_source/CarriageHouse.blend) has editable collections for the barn, its two doors, framing, loft, roof and workshop. The hay cart occupies the east bay. The wheel, cask, hay bale, raised bed, pier and wicket collections alongside the building are reusable. Each collection offset is its placement origin. The Blender file references textures under `../art`. Save edits and run `bash tools/bake.sh`. Running `tools/carriage.py` in Blender recreates the source and overwrites manual edits.

- `tools/export_carriage.py` reads the evaluated Blender meshes, UVs, lamps and collision markers. The game only needs the baked Godot scene.
- [Wardrobes.blend](art_source/Wardrobes.blend) holds the house wardrobes and kitchen presses, a pair-door and a three-door design, each with one collection per door whose offset is its hinge. `tools/wardrobe.py` recreates it. `tools/hinged.py` stands them in the rooms, stops each door's swing short of walls and furniture and locks the ones in the Gold and Fern rooms. `vr/swing.gd` turns the doors in the game.
- `tools/outbuildings.py` places the barn and kit pieces. `BEDS` gives the four plot centres in metres at garden level. Each bed has a 3.2 × 1.4 m timber frame.
- `tools/paths.py` generates the gravel, wheel wear and ground variation mask. The ground is a single surface. `landscape.gdshader` also shades the 2K stone and plank materials with packed tangent normals and roughness.
- The CC0 scans come from Poly Haven’s [Castle Brick 01](https://polyhaven.com/a/castle_brick_01), [Old Planks 02](https://polyhaven.com/a/old_planks_02), [Leaf Scattered Gravel](https://polyhaven.com/a/leaf_scattered_gravel) and [Withered Grass](https://polyhaven.com/a/withered_grass).

## Oaks in Blender

[Oaks.blend](art_source/Oaks.blend) contains ten individually shaped garden oaks in their estate positions, plus five skyline variants used for the 86 trees beyond the wall. The expanded garden reuses the ten oaks at different scales and rotations for ten more trees. Each garden tree has a fused sculpt for its roots, trunk and main forks, a separate upper crown and fixed twig cutouts. The cutouts flex slightly at the tips and thin out at grazing angles using a shared viewpoint for both eyes. The bark texture combines diffuse, ambient occlusion and normal detail from Poly Haven’s [Jolcham Oak Bark 01](https://polyhaven.com/a/jolcham_oak_bark_01) scan (CC0).

Edit the collections in Blender 4.3 and run `bash tools/bake.sh` from the project root. `tools/export_trees.py` reads the saved meshes and their UVs. The collection offset marks the tree base. The game uses a lighter index buffer at a distance for the garden trees and a single 578-triangle silhouette per skyline tree. `tools/oaks.py` recreates the original Blender source from scratch and overwrites edits if run manually.

## Editing the house

- `house.tscn` combines the estate, sky, audio and player. One unit equals one metre. The front faces +Z and the upper floor is 3.6 m above the vestibule.
- `walk.gd` handles local-floor OpenXR tracking, head-relative movement and turn pivot correction. The controller input is the default OpenXR primary axis. The stairs have a smooth collision ramp.
- `art/estate.scn` is generated. Instantiate it in another scene or edit the generators for permanent changes. Each room has batched meshes and solid collision. The `Door_*` pivots contain both leaf geometry and collision. Before adding interactive doors, account for the static shadows baked in their open positions.
- `tools/workshop.py` imports the asset collections, then combines them with the vase, rocking horse and rolled-rim bathtub from the Blender script. `house.py`, `wings.py`, `rooms.py` and `details.py` lay out the architecture and furnishings. `craft.py` shapes the tableware, tap fittings, sconces and chandeliers. `test_geometry.py` checks vessel and tread closure, the curved gate rail and duplicate stair faces during a bake. Run `python3 tools/plan.py` after baking to redraw the plan from the collision data.
- `grounds.py` places the paths and woods. `woodland.py` places the Blender collections and builds the undergrowth. `sprays.py` draws the four twig and leaf patterns that share one cutout texture. `weave.py` draws the hall runner and the bedroom and library rugs.
- `tools/bake.cpp` uses Embree to trace moonlight, lamps and light coming through selected windows. Each light sends out rays to estimate a single diffuse bounce off nearby surfaces. This gives the banisters and doorway edges some light even when the fixture is out of sight. The bake checks for obstructions on both legs of the bounce. `pack.py` packs larger surfaces into a 4096² atlas and shades small props per vertex. `pack.gd` saves a compressed Godot scene. Rebuild with `bash tools/bake.sh` on Linux using Blender 4.3, Python 3.12, NumPy, Pillow, g++ with OpenMP and Embree 4 development files. For a quicker iteration use `QUALITY=2 DENSITY=18 bash tools/bake.sh`. Rerun with the defaults before committing `art/estate.scn`, `art/light.png` and `vr/room_light.png` together. Their lightmap coordinates must match.
- `tools/textures.py` optionally fetches CC0 scans from [Poly Haven](https://polyhaven.com/textures) and combines diffuse, normal and AO detail offline. The source asset IDs are listed in the script. `ornament.py` generates the wallpaper, rug, signage, clock face and cloud noise. `icon.py` draws the launcher icon. `sound.py` synthesizes looping wind, wood, clock and ember sounds. These optional scripts also use SciPy, Liberation Serif, curl and FFmpeg. The four paintings in `art/portraits.png` are original AI-generated artwork. Engine and plugin notices are in `notices/`.

## Room and floor visibility

`world.gd` streams seven areas. Only the estate and approach start loaded. At the crossroads the west cutting leads to Rook Fuel, the east road to Suncrest and the south lane to Morrow Head. The eastern seams are at X = 48 m and X = 336 m. Suncrest starts loading at X = 226 m, after the estate and approach have unloaded. Returning west releases the centre at X = 206 m. Each eastern area carries its own combined day and night probes for moving objects. The camera still clips at 95 m.

While the estate is loaded, a second visibility grid with 2 m cells covers the exit road. Solid wall and floor sections hide groups of meshes, including furniture on other floors. The bake leaves windows, doorways, arches and the stairwell open to sightlines. It accounts for the full swing of each door. If a group might be visible, the renderer keeps it. Collision and sound stay active.

`bash tools/bake.sh` runs `tools/visibility.py` and `tools/visibility.cpp` to calculate visibility from the structural collision spans. Then `tools/pack.gd` batches surfaces with similar sightlines and embeds the table in `art/estate.scn`. Rebake after editing the layout or moving static objects.

`visibility.gd` looks up the tracked camera position in 0.75 m cells across seven height bands. Both eyes use the same result. Each cell extends 21 cm past its boundaries to allow for stereo, head motion and a 7.5 cm buffer against rapid switching. The torch gets its own lookup so hidden objects can still cast shadows around a corner. Outside the grid, the game restores all groups.

Outdoor cells away from the buildings share conservative bounds. In the mist, small undergrowth, wall foliage and barn contents also have distance limits. The building and tree silhouettes stay visible. The offline bake covers the enlarged property, including the loft and workshop.

## Performance checks

The overlay updates twice a second. FPS and milliseconds per frame come from the number of frames Godot draws over elapsed wall time. These are application frame intervals. They include time spent waiting for presentation. Triangles and draw calls come from Godot’s visible and shadow counters for the latest main viewport frame, excluding the 2D text viewport. The renderer determines which passes it reports. When hidden, the panel stops sampling and redrawing.

The build requests 72 Hz when advertised and medium fixed foveation, with 2× MSAA and the OpenGL Compatibility renderer. SpaceWarp is off. On Quest, check frame time and compositor drops with OVR Metrics Tool. A native 72 Hz frame has about 13.9 ms.

In v0.13, the desktop camera at 1152 × 720 with hands hidden recorded the following views. The counts are triangles submitted per frame. Quest stereo performance needs a headset measurement.

| View | Triangles submitted | Draw calls |
| --- | ---: | ---: |
| Station approach | 170,011 | 77 |
| Pump islands | 163,243 | 76 |
| Shop | 113,595 | 44 |
| Repair bay | 328,735 | 132 |
| Front gate | 1,396,867 | 427 |
| Return to the estate | 1,307,286 | 426 |

Reproduce these views with `godot --xr-mode off --audio-driver Dummy --resolution 1152x720 --fixed-fps 72 --script tools/views.gd -- station islands shop garage gate return`.

Across eight single-camera desktop views at 1152 × 720 with hands hidden, v0.9 submitted 25.5% fewer triangles and 31.1% fewer draw calls in total. Godot counts submitted primitives, and all the meshes here use triangles. The comparison includes changes to batching and detail thresholds. To isolate the visibility table on Quest, stand still with the overlay open and click the left stick.

| View | v0.8 triangles | v0.9 triangles | v0.8 calls | v0.9 calls |
| --- | ---: | ---: | ---: | ---: |
| Gate | 1,775,236 | 1,506,611 | 473 | 358 |
| Stairs | 1,422,532 | 1,079,271 | 409 | 262 |
| Gallery | 1,255,486 | 957,934 | 281 | 214 |
| Upstairs passage | 1,352,497 | 589,021 | 342 | 178 |
| Parlour | 579,492 | 485,170 | 105 | 87 |
| Kitchen | 740,522 | 640,192 | 170 | 123 |
| Blue bedroom | 579,492 | 502,717 | 105 | 78 |
| Study | 398,144 | 276,587 | 87 | 58 |

Reproduce the desktop views on each revision with the same Godot version and renderer.

```sh
godot --xr-mode off --audio-driver Dummy --resolution 1152x720 --fixed-fps 72 --script tools/views.gd -- gate stair gallery passage parlour blue study kitchen
```

### Tree rendering in v0.11

The tree column counts submitted triangles for the garden oaks, their undergrowth and the skyline woods. The test subtracts a second frame with those groups masked from the same camera, preserving renderer LOD and room visibility. The full frame also includes the house, grounds and the v0.10 pickups. The figures below are single-view desktop results at 1152 × 720.

| View | Trees v0.10 | Trees v0.11 | Full frame v0.10 | Full frame v0.11 | Calls v0.10 → v0.11 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Front gate | 523,870 | 171,081 | 1,539,367 | 1,186,578 | 362 → 363 |
| West bay | 368,494 | 104,938 | 935,967 | 672,411 | 198 → 195 |
| Roots | 310,630 | 81,560 | 397,537 | 168,467 | 42 → 42 |
| Lower branches | 323,229 | 67,930 | 438,126 | 182,827 | 46 → 43 |
| Carriage lamp | 301,365 | 69,048 | 387,504 | 155,187 | 35 → 34 |
| Main stairs | 211,630 | 63,736 | 1,079,271 | 931,377 | 262 → 259 |
| Upstairs passage | 170,322 | 72,817 | 589,021 | 491,516 | 178 → 181 |

```sh
godot --xr-mode off --audio-driver Dummy --resolution 1152x720 --fixed-fps 72 --script tools/views.gd -- --tree-cost gate oak root branches woods stair passage
```


### First grounds expansion (v0.12)

The wall encloses 7,650 m², up from about 2,991 m². These single-camera desktop counts use the same 1152 × 720 resolution as v0.11, with culling enabled. The Quest overlay is the place to measure headset performance.

| View | Triangles submitted | Draw calls |
| --- | ---: | ---: |
| Front gate | 1,336,236 | 424 |
| West lane | 356,816 | 128 |
| Barn exterior | 251,549 | 84 |
| Barn entrance | 173,799 | 69 |
| Loft looking towards the door | 994,109 | 343 |
| Workshop | 153,530 | 54 |
| Beds looking towards the house | 1,196,019 | 378 |
| Rear wicket | 47,382 | 21 |
| Main staircase | 1,034,286 | 291 |
| Upper passage | 508,009 | 187 |

```sh
godot --xr-mode off --audio-driver Dummy --resolution 1152x720 --fixed-fps 72 --script tools/views.gd -- gate lane carriage barn hayloft bench garden wicket stair passage
```
