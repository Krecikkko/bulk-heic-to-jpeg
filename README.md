# bulk-heic-to-jpg

A Python script for batch converting `.HEIC` / `.HEIF` photos to `.JPG` while preserving the original folder structure and metadata when possible.

The script is designed for projects where photos and videos are stored in a root input folder with many nested subfolders.

By default, the script uses:

```text
input:  ./photos
output: ./photos-output
```

## Example Project Structure

```text
project/
├── convert_heic_tree.py
└── photos/
    ├── album-1/
    │   ├── photo1.HEIC
    │   ├── photo2.jpg
    │   └── video1.mov
    └── album-2/
        ├── image.png
        └── photo3.heic
```

After running the script, the result will be saved in:

```text
project/
└── photos-output/
```

The `photos-output` folder will contain the same folder structure as `photos`.

## Features

- Recursively scans the input folder and all of its subfolders
- Converts `.heic`, `.heif`, `.heics`, `.heifs`, and `.hif` files to `.jpg`
- Copies all non-HEIC files unchanged, including:
  - `.jpg`
  - `.jpeg`
  - `.png`
  - videos such as `.mov`, `.mp4`, `.avi`
  - any other files found in the input folder
- Preserves the original folder structure
- Creates the output folder automatically if it does not exist
- Preserves file metadata for copied files using `shutil.copy2`
- Tries to preserve EXIF metadata during HEIC/HEIF to JPG conversion
- Tries to preserve ICC color profile during conversion
- Preserves file modification metadata for converted files using `shutil.copystat`
- Skips existing files by default
- Can overwrite existing output files with the `--overwrite` option
- Supports custom input and output folder names

## How It Works

By default, the script expects this structure:

```text
project/
├── convert_heic_tree.py
└── photos/
```

When you run the script from the `project` folder:

1. It reads files from `./photos`.
2. It creates `./photos-output` if it does not exist.
3. It goes through all files inside `photos`, including subfolders.
4. For every HEIC/HEIF file:
   - the file is converted to `.jpg`
   - the output file is saved in the same relative folder inside `photos-output`
5. For every non-HEIC file:
   - the file is copied unchanged to the corresponding folder inside `photos-output`
6. Existing output files are skipped unless `--overwrite` is used.
7. A short summary is printed after the process finishes.

## Requirements

- Python 3.9+
- `Pillow`
- `pillow-heif`

## Installation

Install the required packages:

```bash
python -m pip install pillow pillow-heif
```

On some systems, especially when using multiple Python versions, use:

```bash
python3 -m pip install pillow pillow-heif
```

## Usage

Place the script in your project folder:

```text
project/
├── convert_heic_tree.py
└── photos/
```

Run:

```bash
python convert_heic_tree.py
```

Or, on some systems:

```bash
python3 convert_heic_tree.py
```

## Command Line Options

### Default Run

```bash
python convert_heic_tree.py
```

Uses:

```text
input:  ./photos
output: ./photos-output
```

### Custom Input and Output Folders

```bash
python convert_heic_tree.py --input photos --output photos-output
```

Example with different folder names:

```bash
python convert_heic_tree.py --input source-media --output converted-media
```

### Overwrite Existing Files

By default, if a file already exists in the output folder, it is skipped.

To overwrite existing files:

```bash
python convert_heic_tree.py --overwrite
```

### Change JPG Quality

Default JPG quality is `95`.

```bash
python convert_heic_tree.py --quality 90
```

Allowed range:

```text
1-95
```

## Full Example

### Input

```text
project/
├── convert_heic_tree.py
└── photos/
    ├── vacation/
    │   ├── IMG_0001.HEIC
    │   ├── IMG_0002.jpg
    │   └── IMG_0003.mov
    └── family/
        ├── IMG_0004.heic
        └── IMG_0005.png
```

### Output

```text
project/
├── convert_heic_tree.py
├── photos/
│   ├── vacation/
│   │   ├── IMG_0001.HEIC
│   │   ├── IMG_0002.jpg
│   │   └── IMG_0003.mov
│   └── family/
│       ├── IMG_0004.heic
│       └── IMG_0005.png
└── photos-output/
    ├── vacation/
    │   ├── IMG_0001.jpg
    │   ├── IMG_0002.jpg
    │   └── IMG_0003.mov
    └── family/
        ├── IMG_0004.jpg
        └── IMG_0005.png
```

## Notes

- Original files are never modified.
- HEIC/HEIF files are converted to JPG.
- Non-HEIC files are copied unchanged.
- Videos are copied unchanged.
- The output folder must not be located inside the input folder.
- The script saves only the first/main image from a HEIC/HEIF file.
- When converting from HEIC/HEIF to JPG, not every container-specific metadata field can always be preserved.
- The script preserves the most important image metadata when available:
  - EXIF
  - ICC color profile
  - file modification metadata
- If a converted file or copied file already exists in the output folder, it is skipped unless `--overwrite` is used.

## Troubleshooting

### `ModuleNotFoundError: No module named 'pillow_heif'`

Install dependencies:

```bash
python -m pip install pillow pillow-heif
```

### Input Folder Does Not Exist

Make sure your structure looks like this:

```text
project/
├── convert_heic_tree.py
└── photos/
```

Then run the script from inside `project`:

```bash
python convert_heic_tree.py
```

### Output Files Are Skipped

This means files with the same names already exist in `photos-output`.

Use:

```bash
python convert_heic_tree.py --overwrite
```

to regenerate them.
