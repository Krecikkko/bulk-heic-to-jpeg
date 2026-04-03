# bulk-heic-to-jpg

A simple Python script for batch converting `.HEIC` images to `.JPG` while preserving metadata when possible.

It scans the folder where the script is located, converts all `.heic` files to `.jpg`, copies all other files unchanged, and saves everything into an `output` folder.

## Features

- Batch converts `.HEIC` files to `.JPG`
- Preserves EXIF metadata when available
- Preserves ICC color profile when available
- Automatically fixes image orientation based on EXIF data
- Copies non-HEIC files without modifying them
- Avoids overwriting files by generating unique filenames
- Creates a log file with processing details

## How It Works

When you run the script:

1. It checks all files in the same directory as the script.
2. It creates an `output` folder if it does not already exist.
3. For each file:
   - If the file is a `.heic` image, it is converted to `.jpg`
   - If the file is not a `.heic` image, it is copied unchanged to the `output` folder
4. If a HEIC conversion fails, the original HEIC file is copied to the `output` folder instead
5. A log file is created with details about the process

## Requirements

- Python 3.9+
- `Pillow`
- `pillow-heif`

## Installation

Install the required packages:

```bash
pip install Pillow pillow-heif
```

## Usage
1. Place the script in a folder with your files
2. Put your `.HEIC` images and any other files into the same folder
3. Run the script:
```bash
python main.py
```
If your script file has a different name, replace `main.py` with the actual filename.

## Output
After running the script, you will get:
- An output/ folder containing:
    - converted .jpg files
    - copied non-HEIC files
    - original HEIC files only if conversion failed
- A log file such as log.txt or conversion.log depending on your script settings
## Example
### Input folder
```
project-folder/
├── main.py
├── photo1.HEIC
├── photo2.HEIC
├── notes.txt
└── image.png
```
### Output folder after running
```
project-folder/
├── main.py
├── log.txt
├── output/
│   ├── photo1.jpg
│   ├── photo2.jpg
│   ├── notes.txt
│   └── image.png
├── photo1.HEIC
├── photo2.HEIC
├── notes.txt
└── image.png
```
## Notes
- The original files are not modified
- The script works only on files in the script directory, not in subfolders
- JPEG quality is set in the script and can be adjusted
- If a filename already exists in the `output` folder, the script creates a unique name like `photo_1.jpg`