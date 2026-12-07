# Universal Image to JPG Converter

A Windows desktop application that converts multiple image formats, including RAW images, into high-quality JPG files. Supports batch conversion, folder processing, ZIP archives, and drag-and-drop.

## Download

**[Download the latest Windows version](https://github.com/Nikhilwarang05/universal-image-to-jpg-converter/releases/latest)**

No Python installation required.

### Installation
1. Download `UniversalImageToJPG-Windows.zip` from Releases.
2. Extract the ZIP file.
3. Open the extracted `UniversalImageToJPG` folder.
4. Run `UniversalImageToJPG.exe`.

Keep the `_internal` folder alongside the EXE. Do not move or delete it.

## Features

- **Multiple image formats:** Convert supported standard image formats and RAW files to JPG.
- **Batch conversion:** Process multiple images in one run.
- **Folder processing:** Select folders and scan their contents recursively.
- **ZIP archive support:** Extract and process images directly from ZIP files.
- **Drag and drop:** Add files, folders, and ZIP archives by dragging them into the application.
- **High-quality output:** JPG quality fixed at 100%.
- **Minimum dimensions:** Ensures both output dimensions are at least 500 pixels, proportionally upscaling smaller images.
- **Aspect ratio preservation:** No forced square resizing or cropping.
- **White background:** Transparent areas are converted to white.
- **Progress reporting:** View conversion progress and success or failure results.

## Output Specifications

| Setting | Value |
|---|---|
| Output format | JPG / JPEG |
| JPG quality | 100% |
| Background | White |
| Minimum width | 500 pixels |
| Minimum height | 500 pixels |
| Aspect ratio | Preserved |

**Note:** Upscaling increases image dimensions but cannot restore image detail that was not present in the original.

## Supported Input Formats

The application supports common image formats and RAW formats through its installed image-processing libraries. Actual RAW compatibility depends on the source format and available decoder support.

## Run from Source

If you want to run or modify the Python source code:

### Requirements
- Windows
- Python
- Required dependencies listed in `requirements.txt`

### Setup
1. Clone or download this repository.
2. Open the project folder.
3. Run `setup.bat`.
4. Run `run.bat`.

Alternatively, install dependencies manually:

```bash
pip install -r requirements.txt
```

Then run:

```bash
python main.py
```

## Build the Windows Executable

To build your own standalone Windows version:

1. Complete the setup.
2. Run `build_exe.bat`.
3. The packaged application will be generated in the `dist` folder.

The complete generated application folder must be distributed, including the `_internal` directory.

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

## Download Latest Version

[View all releases](https://github.com/Nikhilwarang05/universal-image-to-jpg-converter/releases)

---

Developed by [Nikhilwarang05](https://github.com/Nikhilwarang05).
