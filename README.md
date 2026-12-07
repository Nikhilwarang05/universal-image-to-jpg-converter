# Universal Image to JPG Converter

A Windows desktop application that converts common image formats and many camera RAW formats to JPG. Conversion happens locally; images are not uploaded to a server.

## Features

- Add individual images, folders, or ZIP archives.
- Drag and drop supported images, folders, and ZIP files into the app.
- Recursively scans folders and ZIP archive contents for supported images.
- ZIP conversion preserves the archive's internal folder hierarchy and MPN folder names.
- ZIP conversion writes JPG files only; original source formats and non-image files are not copied to the output.
- Multiple ZIP files are supported. Each ZIP gets its own output subfolder when needed to avoid folder-name collisions.
- Batch conversion with progress and success/failure reporting.
- Optional recursive folder scanning and folder-structure preservation for ordinary folder inputs.
- JPG quality setting (1–100).
- Minimum output dimensions of 500 × 500 pixels: if either dimension is below 500 px, the image is upscaled proportionally so both dimensions are at least 500 px. Aspect ratio is preserved and images already meeting the minimum are not resized.
- White, black, or light-grey background for transparent images.
- Reads EXIF orientation and applies it before saving.
- Uses the first frame of animated GIF/WebP and the first page of multi-page files.
- Never overwrites an existing JPG; adds `_001`, `_002`, etc.
- Original files and ZIP archives are never modified.
- ZIP extraction rejects path-traversal entries and symbolic links.

## Supported formats

Common formats: JPG/JPEG, PNG, WebP, BMP, GIF, TIFF, ICO, HEIC/HEIF, AVIF, JPEG 2000, PCX, PPM/PGM/PBM and TGA, depending on installed Pillow plugins.

Camera RAW support through `rawpy`/LibRaw includes common formats such as CR2, CR3, NEF, NRW, ARW, DNG, RAF, ORF, RW2, PEF, SRW and others. RAW compatibility depends on the camera model and the bundled LibRaw version. Some proprietary or newer camera formats may not decode.

## Requirements for running from source

- Windows 11 64-bit (Windows 10 may also work, but is not the primary target).
- Python 3.11 or 3.12 (recommended).
- Internet access for the initial dependency installation only.

## Run from source

1. Install 64-bit Python 3.12 from https://www.python.org/downloads/.
2. During installation, enable **Add Python to PATH**.
3. Extract this project folder somewhere writable, for example `D:\UniversalImageToJPG`.
4. Double-click `setup.bat`. It creates `.venv` and installs the required libraries.
5. Double-click `run.bat` to open the application.

The setup script tries Python 3.12 first and Python 3.11 second.

## How to use

1. Click **Add Images**, **Add Folder**, or **Add ZIP**.
2. You can also drag and drop image files, folders, or ZIP files into the app.
3. Choose an output folder.
4. Set JPG quality. 95 is a good general-purpose setting.
5. Choose the background used where the source has transparency.
6. Click **Convert to JPG**.
7. Review the completion message and output folder.

### ZIP archive conversion

For a ZIP such as:

```text
Product_Images.zip
├── MPN001/
│   ├── front.png
│   └── back.webp
└── MPN002/
    └── detail/
        └── product.tiff
```

The output is:

```text
JPG_Converted/
├── MPN001/
│   ├── front.jpg
│   └── back.jpg
└── MPN002/
    └── detail/
        └── product.jpg
```

For a single ZIP archive, its internal folder structure is written directly under the selected output folder. If multiple ZIPs are processed together, or ZIPs are mixed with other input types, each archive is placed in a subfolder named after the ZIP file to prevent collisions.

Only supported images are extracted to a temporary working directory. Non-image files are ignored and temporary files are removed after conversion. The original ZIP remains unchanged.

### Ordinary folder conversion

When **Preserve folder structure** is enabled, images found in a selected folder retain their relative subfolder paths under the output folder. Individual files are placed directly in the output folder. Disable this option to place all outputs together. ZIP archive hierarchy is always preserved.

## Important conversion behaviour

- JPG cannot store transparency. Transparent pixels are composited onto the selected background.
- Animated images are converted using their first frame only. This tool does not create an animated JPG.
- Multi-page TIFFs are converted using their first page only.
- RAW files are demosaiced/developed to an 8-bit sRGB image using LibRaw through `rawpy`. This is a rendered JPG, not a raw-data-preserving conversion.
- The tool preserves the aspect ratio. If either source dimension is below 500 pixels, it upscales proportionally until both output dimensions are at least 500 pixels. Images already at least 500 × 500 pixels are not resized. Upscaling increases pixel dimensions but cannot restore detail absent from the source.
- Some unusual formats, encrypted files, corrupt files, or RAW files from unsupported camera models may fail. The app reports failures and continues with remaining files.

## Build the portable Windows application

This repository is designed to publish a portable Windows build so users do not need Python or VS Code.

On a Windows 11 64-bit development PC:

1. Run `setup.bat`.
2. Run `build_exe.bat`.
3. The build script creates `dist\UniversalImageToJPG` and packages it as `dist\UniversalImageToJPG_Windows_x64.zip`.
4. Test the ZIP on a clean Windows 11 computer that does not have Python installed.
5. Upload the portable ZIP to the GitHub repository's **Releases** section.

Users download and extract the portable ZIP, then run `UniversalImageToJPG.exe` from the extracted application folder. No Python installation is required for the packaged build.

The current build is an unsigned application. Windows SmartScreen or organizational security policies may show warnings or block it. Code signing can reduce publisher warnings but requires a signing certificate.

## Troubleshooting

### `rawpy` installation fails

Use 64-bit Python 3.11 or 3.12, delete the `.venv` folder, and run `setup.bat` again. RAW support depends on a compatible binary wheel.

### HEIC or AVIF files fail

Confirm the corresponding package installed successfully:
- `pillow-heif` for HEIC/HEIF
- `pillow-avif-plugin` for AVIF

### Drag and drop does not work

Use the **Add Images**, **Add Folder**, or **Add ZIP** buttons. Drag-and-drop is a convenience provided by `tkinterdnd2`; it is not required for conversion.

### A ZIP file is rejected

The app rejects malformed archives, path-traversal entries, symbolic links, archives with more than 100,000 entries, or archives that expand beyond the 20 GB safety limit.

### A file is reported as failed

The app continues processing other files. Check whether the file opens in another image viewer and whether its extension is supported. A file extension alone cannot guarantee that its internal encoding is readable.

## Project files

- `main.py` — desktop GUI, ZIP handling, and background conversion worker
- `converter.py` — format detection, RAW decoding, and JPG conversion
- `requirements.txt` — Python dependencies
- `setup.bat` — creates the virtual environment and installs dependencies
- `run.bat` — starts the application from source
- `build_exe.bat` — builds and packages the portable Windows application
