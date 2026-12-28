"""Makes the two front-page photos from the Library of Congress scans.  python sitegen/photos.py <folder with the two .tif files>

    8a27722a.tif  Auctioneer at horse sale, Eldorado, Texas       https://www.loc.gov/item/2017741448/
    8a27664a.tif  Spectators at a horse sale, Eldorado, Texas     https://www.loc.gov/item/2017741450/

Russell Lee, 1939. Library of Congress, Farm Security Administration collection, no known restrictions.
We crop off the film edge, lift the light parts and print the grey photo in the site's ink and mint. Nothing in it is moved, added or removed.
"""

import sys
from pathlib import Path

from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parents[1] / "site" / "img"
INK, MINT = (13, 26, 20), (196, 230, 203)
# file: name, crop as shares of the scan, darkest and lightest grey kept, widths
JOBS = {
    "8a27722a.tif": ("auctioneer", (0.052, 0.024, 0.940, 0.976), (14, 196), (800, 1300, 2000)),
    "8a27664a.tif": ("crowd", (0.034, 0.175, 0.970, 0.640), (10, 225), (900, 1600, 2600)),
}


def main(folder):
    for file, (name, box, (lo, hi), widths) in JOBS.items():
        im = Image.open(Path(folder) / file).point(lambda v: v / 256).convert("L")
        w, h = im.size
        im = im.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
        im = ImageOps.autocontrast(im, cutoff=0.3).point([min(255, max(0, round(255 * ((v - lo) / (hi - lo)) if v > lo else 0))) for v in range(256)])
        im = ImageOps.colorize(im, INK, MINT)
        for x in widths:
            small = im.resize((x, round(x * im.height / im.width)), Image.LANCZOS)
            small.save(OUT / f"{name}-{x}.webp", quality=74, method=6)
        im.resize((widths[0], round(widths[0] * im.height / im.width)), Image.LANCZOS).save(OUT / f"{name}.jpg", quality=80, optimize=True)
        print(name, [(x, round(x * im.height / im.width), (OUT / f"{name}-{x}.webp").stat().st_size // 1024) for x in widths])


if __name__ == "__main__":
    main(sys.argv[1])
