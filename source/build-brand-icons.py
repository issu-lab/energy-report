#!/usr/bin/env python3
"""Build Energy Report brand icons from the approved iSSU signal asset."""

from pathlib import Path
from shutil import copyfile

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "issu-signal-icon.png"
WORDMARK_SOURCE = ROOT / "source" / "issu-lab-wordmark-nodus-magenta-high-resolution.png"
WORDMARK_OUTPUT = ROOT / "assets" / "issu-lab-wordmark-nodus-magenta-high-resolution.png"
OUTPUTS = {
    ROOT / "custom_components" / "energy_report" / "brand" / "icon.png": 256,
    ROOT / "custom_components" / "energy_report" / "brand" / "icon@2x.png": 512,
}
ICON_CROP = 128


def main() -> None:
    image = Image.open(SOURCE).convert("RGB")
    image = image.crop(
        (
            ICON_CROP,
            ICON_CROP,
            image.width - ICON_CROP,
            image.height - ICON_CROP,
        )
    )
    for path, size in OUTPUTS.items():
        resized = image.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(path, "PNG", optimize=True, compress_level=9)
        print(f"Wrote {path.relative_to(ROOT)} ({size}x{size})")
    copyfile(WORDMARK_SOURCE, WORDMARK_OUTPUT)
    print(f"Wrote {WORDMARK_OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
