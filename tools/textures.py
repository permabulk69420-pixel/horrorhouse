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
    stone="grassy_cobblestone",
    cloth="fabric_pattern_05",
    hide="brown_leather",
    steel="rusty_metal_02",
    tile="worn_tile_floor",
    ivory="grey_plaster",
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

    def channel(k):
        r = data[k]["1k"]["jpg"]
        return Image.open(fetch(r["url"], cache / (asset + k + ".jpg"), r["md5"])).resize((1024, 1024))

    img = np.asarray(channel("Diffuse" if "Diffuse" in data else "col_01").convert("RGB"), float)
    normal = np.asarray(channel("nor_gl").convert("RGB"), float) / 127.5 - 1
    ao = np.asarray(channel("AO").convert("L"), float) / 255 if "AO" in data else 1.0
    shade = np.clip(normal[:, :, 0] * 0.32 + normal[:, :, 1] * 0.57 + normal[:, :, 2], 0.25, 1.35) * (
        0.3 + 0.7 * ao
    )
    color = img * shade[:, :, None]
    Image.fromarray(np.uint8(np.clip(color, 0, 255))).save("art/" + name + ".jpg", quality=94)
    print(name, color.mean((0, 1)), flush=True)


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(process, source.items()))
