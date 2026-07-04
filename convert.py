#!/usr/bin/env python3
"""
convert_heic_tree.py

Place this file in your project directory, for example:

    /project/convert_heic_tree.py
    /project/photos/

By default, the script:
- reads files from:    ./photos
- writes output to:    ./photos-output
- preserves the original folder structure
- converts .heic/.heif files to .jpg
- copies all other files unchanged
- preserves file metadata where supported by the operating system
- tries to preserve EXIF and ICC metadata during HEIC/HEIF -> JPG conversion

Install dependencies:

    python -m pip install pillow pillow-heif

Run:

    python convert_heic_tree.py

Optional usage:

    python convert_heic_tree.py --input photos --output photos-output --quality 95 --overwrite
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from typing import Iterable

from PIL import Image, UnidentifiedImageError
from pillow_heif import register_heif_opener


HEIC_EXTENSIONS = {".heic", ".heif", ".heics", ".heifs", ".hif"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Recursively converts HEIC/HEIF files to JPG and copies all other "
            "files into an output directory while preserving folder structure."
        )
    )
    parser.add_argument(
        "--input",
        default="photos",
        help="Input folder containing photos and videos. Default: photos",
    )
    parser.add_argument(
        "--output",
        default="photos-output",
        help="Output folder. Default: photos-output",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=95,
        help="JPG quality from 1 to 95. Default: 95",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing files in the output folder.",
    )
    return parser.parse_args()


def iter_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file():
            yield path


def is_heic(path: Path) -> bool:
    return path.suffix.lower() in HEIC_EXTENSIONS


def ensure_parent_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def prepare_destination(path: Path, overwrite: bool) -> bool:
    """
    Returns True if the destination file can be written.
    Returns False if the file already exists and overwrite is disabled.
    """
    ensure_parent_dir(path)

    if path.exists():
        if overwrite:
            path.unlink()
            return True
        return False

    return True


def make_jpeg_compatible(image: Image.Image) -> Image.Image:
    """
    JPEG does not support an alpha channel, so images with transparency are
    flattened onto a white background. Standard phone photos are usually RGB.
    """
    has_alpha = image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    )

    if has_alpha:
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background

    if image.mode not in ("RGB", "L", "CMYK"):
        return image.convert("RGB")

    return image


def convert_heic_to_jpg(src: Path, dst: Path, quality: int, overwrite: bool) -> str:
    if not prepare_destination(dst, overwrite):
        return "skipped_exists"

    try:
        with Image.open(src) as image:
            # HEIC/HEIF files may contain more than one image/frame.
            # For typical phone photos, the first/main image is saved.
            try:
                image.seek(0)
            except EOFError:
                pass

            exif = image.info.get("exif")
            icc_profile = image.info.get("icc_profile")

            output_image = make_jpeg_compatible(image)

            save_kwargs = {
                "format": "JPEG",
                "quality": max(1, min(quality, 95)),
                "optimize": True,
            }

            if exif:
                save_kwargs["exif"] = exif

            if icc_profile:
                save_kwargs["icc_profile"] = icc_profile

            output_image.save(dst, **save_kwargs)

        # Preserve file-level metadata, such as modification time.
        shutil.copystat(src, dst, follow_symlinks=True)
        return "converted"

    except (UnidentifiedImageError, OSError, ValueError) as exc:
        if dst.exists():
            try:
                dst.unlink()
            except OSError:
                pass
        print(f"[ERROR] Failed to convert: {src} -> {dst} ({exc})")
        return "failed"


def copy_file(src: Path, dst: Path, overwrite: bool) -> str:
    if not prepare_destination(dst, overwrite):
        return "skipped_exists"

    try:
        shutil.copy2(src, dst)
        return "copied"
    except OSError as exc:
        if dst.exists():
            try:
                dst.unlink()
            except OSError:
                pass
        print(f"[ERROR] Failed to copy: {src} -> {dst} ({exc})")
        return "failed"


def main() -> int:
    args = parse_args()

    if not 1 <= args.quality <= 95:
        print("[ERROR] --quality must be in the range 1-95.")
        return 2

    project_dir = Path.cwd()
    input_dir = (project_dir / args.input).resolve()
    output_dir = (project_dir / args.output).resolve()

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"[ERROR] Input folder does not exist or is not a directory: {input_dir}")
        return 2

    # Prevent the output directory from being placed inside the input directory,
    # which would make the script process its own generated output.
    try:
        output_dir.relative_to(input_dir)
        print("[ERROR] Output folder must not be located inside the input folder.")
        return 2
    except ValueError:
        pass

    output_dir.mkdir(parents=True, exist_ok=True)

    register_heif_opener()

    stats = {
        "converted": 0,
        "copied": 0,
        "skipped_exists": 0,
        "failed": 0,
    }

    for src in iter_files(input_dir):
        relative_path = src.relative_to(input_dir)

        if is_heic(src):
            dst = output_dir / relative_path.with_suffix(".jpg")
            result = convert_heic_to_jpg(src, dst, args.quality, args.overwrite)
        else:
            dst = output_dir / relative_path
            result = copy_file(src, dst, args.overwrite)

        stats[result] += 1

    print("\nDone.")
    print(f"Input folder:    {input_dir}")
    print(f"Output folder:   {output_dir}")
    print(f"HEIC/HEIF files converted: {stats['converted']}")
    print(f"Other files copied:        {stats['copied']}")
    print(f"Existing files skipped:    {stats['skipped_exists']}")
    print(f"Errors:                    {stats['failed']}")

    return 1 if stats["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
