#!/usr/bin/env python3
"""
convert_heic_tree.py

Umieść ten plik w katalogu projektu, np.:

    /project/convert_heic_tree.py
    /project/zdjecia/

Domyślnie skrypt:
- czyta pliki z:      ./zdjecia
- zapisuje wynik do: ./zdjecia-output
- zachowuje strukturę podfolderów
- konwertuje .heic/.heif do .jpg
- kopiuje wszystkie pozostałe pliki bez zmian
- zachowuje metadane plikowe tam, gdzie pozwala na to system
- próbuje zachować EXIF i ICC przy konwersji HEIC -> JPG

Instalacja zależności:

    python -m pip install pillow pillow-heif

Uruchomienie:

    python convert_heic_tree.py

Opcjonalnie:

    python convert_heic_tree.py --input zdjecia --output zdjecia-output --quality 95 --overwrite
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image, UnidentifiedImageError
from pillow_heif import register_heif_opener


HEIC_EXTENSIONS = {".heic", ".heif", ".heics", ".heifs", ".hif"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rekursywnie konwertuje HEIC/HEIF do JPG i kopiuje resztę plików do folderu output."
    )
    parser.add_argument(
        "--input",
        default="zdjecia",
        help="Folder wejściowy ze zdjęciami/filmami. Domyślnie: zdjecia",
    )
    parser.add_argument(
        "--output",
        default="zdjecia-output",
        help="Folder wyjściowy. Domyślnie: zdjecia-output",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=95,
        help="Jakość JPG od 1 do 95. Domyślnie: 95",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Nadpisuj istniejące pliki w folderze output.",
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
    Zwraca True, jeżeli można zapisać plik.
    Zwraca False, jeżeli plik istnieje i nie chcemy nadpisywać.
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
    JPEG nie obsługuje kanału alpha, więc dla obrazów z przezroczystością
    spłaszczamy je na białym tle. Standardowe zdjęcia z telefonu zwykle są RGB.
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
            # W HEIC/HEIF może być więcej niż jedna klatka/obraz.
            # Dla typowych zdjęć z telefonu zapisujemy obraz główny/pierwszy.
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

        # Zachowanie metadanych plikowych, np. czasu modyfikacji.
        shutil.copystat(src, dst, follow_symlinks=True)
        return "converted"

    except (UnidentifiedImageError, OSError, ValueError) as exc:
        if dst.exists():
            try:
                dst.unlink()
            except OSError:
                pass
        print(f"[BŁĄD] Nie udało się przekonwertować: {src} -> {dst} ({exc})")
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
        print(f"[BŁĄD] Nie udało się skopiować: {src} -> {dst} ({exc})")
        return "failed"


def main() -> int:
    args = parse_args()

    if not 1 <= args.quality <= 95:
        print("[BŁĄD] --quality musi być w zakresie 1-95.")
        return 2

    project_dir = Path.cwd()
    input_dir = (project_dir / args.input).resolve()
    output_dir = (project_dir / args.output).resolve()

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"[BŁĄD] Folder wejściowy nie istnieje albo nie jest folderem: {input_dir}")
        return 2

    # Zabezpieczenie przed sytuacją, w której output znajduje się wewnątrz input
    # i skrypt zacząłby kopiować własny output.
    try:
        output_dir.relative_to(input_dir)
        print("[BŁĄD] Folder output nie może znajdować się wewnątrz folderu input.")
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

    print("\nGotowe.")
    print(f"Folder wejściowy:  {input_dir}")
    print(f"Folder wyjściowy: {output_dir}")
    print(f"Przekonwertowano HEIC/HEIF: {stats['converted']}")
    print(f"Skopiowano pozostałe pliki: {stats['copied']}")
    print(f"Pominięto istniejące pliki: {stats['skipped_exists']}")
    print(f"Błędy: {stats['failed']}")

    return 1 if stats["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
