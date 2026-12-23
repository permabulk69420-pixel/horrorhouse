"""Download CC0 surface scans and convert them for the game's sRGB shader."""

import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

source = dict(
    oak="wood_table_worn",
    floor="wood_floor_worn",
    panel="dark_paneled_wood",
    paper="decrepit_wallpaper",
    plaster="damaged_plaster",
    brick="brick_wall_006",
    paint="wood_peeling_paint_weathered",
    roof="roof_slates_02",
    soil="brown_mud_leaves_01",
    bark="bark_willow",
    oak_bark="jolcham_oak_bark_01",
    fieldstone="castle_brick_01",
    barnwood="old_planks_02",
    gravel="leaf_scattered_gravel",
    bitumen="asphalt_02",
    slab="cracked_concrete_02",
    blockwork="concrete_block_wall",
    zinc="worn_corrugated_iron",
    enamel="rusty_metal_sheet",
    shale="rock_face_04",
    shutter="rusty_metal_shutter",
    straw="withered_grass",
    stone="grassy_cobblestone",
    cloth="fabric_pattern_05",
    hide="brown_leather",
    steel="rusty_metal_02",
    tile="worn_tile_floor",
    ivory="grey_plaster",
    cliff="cliff_side",
    shingle="ganges_river_pebbles",
)
cache = Path("tools/cache")
cache.mkdir(exist_ok=True)


def fetch(url, file, md5=None):
    if not file.exists():
        subprocess.run(
            ["curl", "-fsSL", "--retry", "3", "-A", "MorrowHouse-Godot-art/1.0", url, "-o", str(file)],
            check=True,
        )
    if md5:
        assert hashlib.md5(file.read_bytes()).hexdigest() == md5
    return file


def process(item):
    name, asset = item
    data = json.loads(
        fetch("https://api.polyhaven.com/files/" + asset, cache / (asset + ".json")).read_text()
    )

    relief = name in ("fieldstone", "barnwood", "bitumen", "slab", "cliff")

    def channel(k):
        large = name == "oak_bark" or relief
        r = data[k]["2k" if large else "1k"]["jpg"]
        path = cache / (asset + k + ("2k.jpg" if large else ".jpg"))
        size = (2048 if relief else 1024, 2048 if large else 1024)
        filtering = Image.Resampling.LANCZOS if large else Image.Resampling.BICUBIC
        return Image.open(fetch(r["url"], path, r["md5"])).resize(size, filtering)

    img = np.asarray(channel("Diffuse" if "Diffuse" in data else "col_01").convert("RGB"), float)
    normal = np.asarray(channel("nor_gl").convert("RGB"), float) / 127.5 - 1
    ao = np.asarray(channel("AO").convert("L"), float) / 255 if "AO" in data else 1.0
    shade = np.clip(normal[:, :, 0] * 0.32 + normal[:, :, 1] * 0.57 + normal[:, :, 2], 0.25, 1.35) * (
        0.3 + 0.7 * ao
    )
    color = img * shade[:, :, None]
    if name == "enamel":
        color = np.repeat(color.mean(axis=2, keepdims=True), 3, axis=2) * 1.41
    if name == "cliff":
        # The scan is red sandstone. The point is grey, with a little warmth left in it.
        grey = img.mean(axis=2, keepdims=True)
        img = (grey + (img - grey) * 0.16) * (1.03, 1.0, 0.96) * 1.12
    if relief:
        # Two-channel OpenGL tangent normal and linear roughness. Keep the
        # ambient occlusion in the colour map for the baked night lighting.
        color = img * (0.34 + 0.66 * ao[:, :, None])
        xy = np.rint((normal[:, :, :2] + 1) * 127.5)
        maps = np.dstack((xy, np.asarray(channel("Rough").convert("L"))))
        Image.fromarray(maps.astype("uint8")).save(
            "art/" + name + "_relief.jpg", quality=96, subsampling=0
        )
    Image.fromarray(np.uint8(np.clip(color, 0, 255))).save("art/" + name + ".jpg", quality=94)
    print(name, color.mean((0, 1)), flush=True)


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(process, source.items()))
