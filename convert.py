from pathlib import Path
import shutil
import logging

from PIL import Image, ImageOps, ExifTags
import pillow_heif

pillow_heif.register_heif_opener()

OUTPUT_DIR_NAME = "output"
LOG_FILE_NAME = "conversion.log"
JPEG_QUALITY = 95

# Find the EXIF tag ID for image orientation
ORIENTATION_TAG = next(
    tag_id for tag_id, tag_name in ExifTags.TAGS.items() if tag_name == "Orientation"
)


def setup_logging(log_path: Path) -> None:
    """Configure logging to write to a file."""
    logging.basicConfig(
        filename=log_path,
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )


def make_unique_path(path: Path) -> Path:
    """Return a unique file path by appending _1, _2, etc. if needed."""
    if not path.exists():
        return path

    parent = path.parent
    stem = path.stem
    suffix = path.suffix
    counter = 1

    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def copy_file(src: Path, dst_dir: Path, reason: str) -> None:
    """Copy a file to the output directory and log the reason."""
    target = make_unique_path(dst_dir / src.name)
    shutil.copy2(src, target)
    logging.info(f"COPIED: {src.name} -> {target.name} | {reason}")
    print(f"COPY: {src.name}")


def convert_heic_to_jpg(src: Path, dst_dir: Path) -> bool:
    """
    Convert a HEIC image to JPG while preserving EXIF and ICC profile when possible.
    Automatically applies EXIF orientation.
    """
    target = make_unique_path(dst_dir / f"{src.stem}.jpg")

    try:
        with Image.open(src) as img:
            # Preserve metadata when available:
            # - EXIF may contain e.g. DateTimeOriginal and GPS data
            # - ICC profile preserves color profile information
            raw_exif = img.info.get("exif")
            icc_profile = img.info.get("icc_profile")

            # Apply rotation based on EXIF orientation
            img = ImageOps.exif_transpose(img)

            # After transposing, reset Orientation to 1
            # so the saved JPEG does not keep outdated rotation info
            exif = img.getexif()
            if exif:
                exif[ORIENTATION_TAG] = 1
                raw_exif = exif.tobytes()

            # JPEG requires RGB mode
            if img.mode != "RGB":
                img = img.convert("RGB")

            save_kwargs = {
                "format": "JPEG",
                "quality": JPEG_QUALITY,
                "optimize": True,
            }

            if raw_exif:
                save_kwargs["exif"] = raw_exif

            if icc_profile:
                save_kwargs["icc_profile"] = icc_profile

            img.save(target, **save_kwargs)

        logging.info(f"CONVERTED: {src.name} -> {target.name}")
        print(f"OK  : {src.name} -> {target.name}")
        return True

    except Exception as exc:
        logging.exception(f"CONVERSION ERROR: {src.name} | {exc}")
        print(f"ERR : {src.name} -> {exc}")
        return False


def main() -> None:
    """Process files in the script directory and save results to the output folder."""
    base_dir = Path(__file__).resolve().parent
    output_dir = base_dir / OUTPUT_DIR_NAME
    log_file = base_dir / LOG_FILE_NAME

    output_dir.mkdir(exist_ok=True)
    setup_logging(log_file)

    logging.info(f"Processing started in directory: {base_dir}")
    logging.info(f"Output directory: {output_dir}")

    processed = 0
    converted = 0
    copied = 0
    failed = 0

    script_name = Path(__file__).name

    for item in base_dir.iterdir():
        if item.is_dir():
            continue
        if item.name in {LOG_FILE_NAME, script_name}:
            continue

        processed += 1

        if item.suffix.lower() == ".heic":
            success = convert_heic_to_jpg(item, output_dir)
            if success:
                converted += 1
            else:
                failed += 1
                copy_file(
                    item,
                    output_dir,
                    "original HEIC file copied after failed conversion",
                )
                copied += 1
        else:
            copy_file(item, output_dir, "file skipped by converter")
            copied += 1

    summary = (
        f"Finished. Processed: {processed}, "
        f"converted HEIC->JPG: {converted}, "
        f"copied without changes: {copied}, "
        f"conversion errors: {failed}"
    )

    logging.info(summary)
    print("\n" + summary)
    print(f"Log saved to: {log_file}")
    print(f"Output files are in: {output_dir}")


if __name__ == "__main__":
    main()