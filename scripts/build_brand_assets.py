"""Generate reviewed raster assets from the canonical PROVENYXIS mark geometry.

The SVG remains the authoritative web asset.  This utility only creates the
Windows ICO and preview PNGs needed by native packaging; it does not invent a
second mark or download third-party artwork.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parents[1]
BG = "#111713"
EDGE = "#86A58C"
HIGHLIGHT = "#C4E86B"
IVORY = "#F5F3EE"


def render(size: int) -> Image.Image:
    scale = size / 96
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    rounded = int(24 * scale)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=rounded, fill=BG)
    def p(x: float, y: float) -> tuple[int, int]:
        return round(x * scale), round(y * scale)
    edge = max(1, round(5 * scale))
    highlight = max(1, round(4 * scale))
    draw.line([p(20, 29), p(48, 16), p(76, 29), p(48, 43), p(20, 29)], fill=EDGE, width=edge, joint="curve")
    draw.line([p(20, 29), p(20, 60), p(48, 80), p(48, 43)], fill=EDGE, width=edge, joint="curve")
    draw.line([p(76, 29), p(76, 60), p(48, 80)], fill=EDGE, width=edge, joint="curve")
    draw.line([p(31, 34), p(48, 42), p(65, 34)], fill=HIGHLIGHT, width=highlight, joint="curve")
    draw.line([p(31, 49), p(48, 58), p(65, 49)], fill=HIGHLIGHT, width=highlight, joint="curve")
    draw.ellipse((p(44.5, 38.5), p(51.5, 45.5)), fill=IVORY)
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
