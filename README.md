# Universal Image to JPG Converter

A Windows desktop application for converting common image formats and camera RAW files into high-quality JPG images. Supports batch conversion, folder processing, ZIP archives, and drag-and-drop.

Images are processed locally on your computer. They are not uploaded to a server.

## Download

**[Download Universal Image to JPG Converter for Windows](https://github.com/Nikhilwarang05/universal-image-to-jpg-converter/releases/latest)**

The portable Windows application does not require Python or VS Code.

### Installation

1. Download `UniversalImageToJPG-Windows.zip` from the Releases page.
2. Extract the ZIP file.
3. Open the extracted `UniversalImageToJPG` folder.
4. Double-click `UniversalImageToJPG.exe`.

**Important:** Keep the `_internal` folder alongside the EXE. Do not move or delete it.

## Features

- **Multiple image formats:** Convert common image formats and supported camera RAW formats into JPG.
- **Batch conversion:** Convert multiple images in one run.
- **Folder processing:** Select folders and scan their contents recursively.
- **ZIP archive support:** Process images directly from ZIP archives.
- **Drag and drop:** Add images, folders, and ZIP files by dragging them into the application.
- **JPG quality:** Fixed at 100%.
- **White background:** Transparent areas are composited onto a white background.
- **Minimum dimensions:** Ensures both output dimensions are at least 500 pixels.
- **Aspect ratio preservation:** Images are proportionally resized without forced square dimensions or cropping.
- **Progress reporting:** Displays conversion progress and success or failure results.
- **Original file protection:** Original images and ZIP archives remain unchanged.
- **Unique filenames:** Existing JPG files are not overwritten.

## Output Specifications

| Setting | Value |
|---|---|
| Output format | JPG / JPEG |
| JPG quality | 100% |
| Background | White |
| Minimum width | 500 pixels |
| Minimum height | 500 pixels |
| Aspect ratio | Preserved |
| Processing | Local |

### Minimum Image Dimensions

Every converted image has a minimum width and height of 500 pixels.

Examples:

| Original dimensions | Output dimensions |
|---|---|
| 300 × 300 | 500 × 500 |
| 400 × 600 | 500 × 750 |
| 800 × 400 | 1000 × 500 |
| 1200 × 1600 | 1200 × 1600 |

Images already meeting the minimum dimensions are not resized.

**Note:** Upscaling increases pixel dimensions but cannot restore details missing from the original image.

## Supported Input Formats

Common image formats include:

- JPG / JPEG
- PNG
- WebP
- BMP
- GIF
- TIFF
- ICO
- HEIC / HEIF
- AVIF
- JPEG 2000
- PCX
- PPM / PGM / PBM
- TGA

Camera RAW formats supported through `rawpy` and LibRaw include:

- CR2 / CR3
- NEF / NRW
- ARW
- DNG
- RAF
- ORF
- RW2
- PEF
- SRW

Actual compatibility depends on the installed image libraries, camera model, and RAW decoder version.

## How to Use

1. Open the application.
2. Click **Add Images**, **Add Folder**, or **Add ZIP**.
3. Alternatively, drag and drop files, folders, or ZIP archives into the application.
4. Select the output folder.
5. Click **Convert to JPG**.
6. Wait for conversion to finish.
7. Open the output folder to access the converted images.

JPG quality and background settings are fixed. No manual configuration is required.

## ZIP Archive Processing

The application can process multiple ZIP archives.

For example, an input archive:

```text
Product_Images.zip
├── MPN001/
│   ├── front.png
│   └── back.webp
└── MPN002/
    └── detail/
        └── product.tiff
```

Produces:

```text
JPG_Converted/
├── MPN001/
│   ├── front.jpg
│   └── back.jpg
└── MPN002/
    └── detail/
        └── product.jpg
```

The original folder hierarchy is preserved during ZIP conversion. Non-image files are ignored.

The application also applies ZIP extraction safety checks to prevent path traversal and symbolic-link extraction.

## Important Conversion Behaviour

- Transparent images are converted using a white background because JPG does not support transparency.
- Animated GIF and WebP files use their first frame.
- Multi-page TIFF files use their first page.
- RAW images are decoded into rendered JPG images.
- The original image files and ZIP archives are never modified.
- Existing output files are not overwritten; unique filenames are generated.
- Unsupported, damaged, or unreadable files are reported as failures while processing continues.

## Run from Source

Developers who want to modify or run the Python source code can follow these instructions.

### Requirements

- Windows 11 64-bit (Windows 10 may also work).
- Python 3.11 or 3.12.
- Internet connection for initial dependency installation.

### Setup

1. Clone or download this repository.
2. Install Python 3.11 or 3.12.
3. Enable **Add Python to PATH** during installation.
4. Open the project folder.
5. Run `setup.bat`.
6. After setup, run `run.bat`.

Alternatively, install dependencies manually:

```bash
pip install -r requirements.txt
```

Then start the application:

```bash
python main.py
```

## Build the Windows Executable

To create your own portable Windows application:

1. Run `setup.bat`.
2. Run `build_exe.bat`.
3. The packaged application will be generated inside the `dist` folder.
4. Distribute the complete application folder, including `_internal`.

Test the packaged ZIP on a Windows computer without Python installed before distributing it.

**Note:** The executable is not code-signed. Windows SmartScreen or organizational security policies may display warnings.

## Project Structure

```text
universal-image-to-jpg-converter/
│
├── main.py
├── converter.py
├── requirements.txt
├── setup.bat
├── run.bat
├── build_exe.bat
├── README.md
├── LICENSE
└── .gitignore
```

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Releases

**[Download the latest version](https://github.com/Nikhilwarang05/universal-image-to-jpg-converter/releases/latest)**

**[View the source code](https://github.com/Nikhilwarang05/universal-image-to-jpg-converter)**

---

Developed by [Nikhilwarang05](https://github.com/Nikhilwarang05).
