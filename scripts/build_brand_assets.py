"""Generate reviewed raster assets from the canonical PROVENYXIS mark geometry.

The SVG remains the authoritative web asset.  This utility only creates the
Windows ICO and preview PNGs needed by native packaging; it does not invent a
second mark or download third-party artwork.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parents[1]
BG = "#121b2b"
WORD = "#7dd3fc"
LINK = "#38bdf8"


def render(size: int) -> Image.Image:
    scale = size / 96
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    rounded = int(24 * scale)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=rounded, fill=BG)
    # The same letterform, nodes and connector geometry as frontend/provenyxis-mark.svg.
    points = [(24, 27), (46, 27), (63, 32), (69, 42), (65, 51), (54, 57), (36, 57), (36, 69), (24, 69)]
    points = [(round(x * scale), round(y * scale)) for x, y in points]
    draw.polygon(points, fill=WORD)
    draw.rectangle((round(36 * scale), round(37 * scale), round(46 * scale), round(47 * scale)), fill=BG)
    draw.ellipse((round(65 * scale), round(20 * scale), round(79 * scale), round(34 * scale)), fill=LINK)
    draw.ellipse((round(65 * scale), round(62 * scale), round(79 * scale), round(76 * scale)), fill=LINK)
    draw.line((round(62 * scale), round(34 * scale), round(72 * scale), round(27 * scale)), fill=LINK, width=max(1, round(4 * scale)))
    draw.line((round(62 * scale), round(55 * scale), round(72 * scale), round(69 * scale)), fill=LINK, width=max(1, round(4 * scale)))
    return image


def main() -> None:
    output = ROOT / "frontend"
    output.mkdir(exist_ok=True)
    for size in (32, 48, 64, 128, 256):
        render(size).save(output / f"provenyxis-mark-{size}.png")
    render(256).save(output / "provenyxis.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(output / "provenyxis.ico")


if __name__ == "__main__":
    main()
