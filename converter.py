from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps, ImageCms

# Register optional Pillow format plugins when installed.
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

try:
    import pillow_avif  # noqa: F401
except Exception:
    pass

try:
    import rawpy
except Exception:
    rawpy = None


RAW_EXTENSIONS = {
    ".3fr", ".ari", ".arw", ".bay", ".cap", ".cr2", ".cr3", ".crw",
    ".dcs", ".dcr", ".dng", ".drf", ".eip", ".erf", ".fff", ".gpr",
    ".iiq", ".k25", ".kdc", ".mdc", ".mef", ".mos", ".mrw", ".nef",
    ".nrw", ".obm", ".orf", ".pef", ".ptx", ".pxn", ".r3d", ".raf",
    ".raw", ".rw2", ".rwl", ".sr2", ".srf", ".srw", ".x3f",
}
SUPPORTED_PIL_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff",
    ".ico", ".heic", ".heif", ".avif", ".jp2", ".j2k", ".jpf", ".jpx",
    ".pcx", ".ppm", ".pgm", ".pbm", ".pnm", ".tga",
}
ALL_SUPPORTED_EXTENSIONS = SUPPORTED_PIL_EXTENSIONS | RAW_EXTENSIONS
MIN_IMAGE_DIMENSION = 500


def collect_images(folder: Path, recursive: bool = True, base_dir: Path | None = None):
    """Return (image_path, base_directory) pairs from a folder."""
    folder = Path(folder)
    base_dir = Path(base_dir or folder)
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    results = []
    for path in iterator:
        if path.is_file() and path.suffix.lower() in ALL_SUPPORTED_EXTENSIONS:
            results.append((path, base_dir))
    return results


def _unique_target(target: Path) -> Path:
    """Avoid overwriting any existing output."""
    if not target.exists():
        return target
    counter = 1
    while True:
        candidate = target.with_name(f"{target.stem}_{counter:03d}{target.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def _background_rgb(name: str):
    choices = {
        "white": (255, 255, 255),
        "black": (0, 0, 0),
        "lightgrey": (240, 240, 240),
    }
    return choices.get(str(name).lower(), (255, 255, 255))


def _raw_to_pil(path: Path) -> Image.Image:
    if rawpy is None:
        raise RuntimeError(
            "This appears to be a camera RAW file, but rawpy is not installed. "
            "Install dependencies with: pip install -r requirements.txt"
        )
    with rawpy.imread(str(path)) as raw:
        rgb = raw.postprocess(
            output_bps=8,
            output_color=rawpy.ColorSpace.sRGB,
            use_camera_wb=True,
            no_auto_bright=False,
            bright=1.0,
        )
    return Image.fromarray(rgb, mode="RGB")


def _open_image(path: Path) -> Image.Image:
    if path.suffix.lower() in RAW_EXTENSIONS:
        return _raw_to_pil(path)
    image = Image.open(path)
    # Animated GIF/WebP and multi-page TIFF: use the first frame/page.
    try:
        image.seek(0)
    except EOFError:
        pass
    return image


def _to_rgb(image: Image.Image, background: str) -> Image.Image:
    # Correct orientation from EXIF before converting.
    image = ImageOps.exif_transpose(image)

    # Palette images can carry transparency in image.info.
    has_alpha = (
        image.mode in ("RGBA", "LA")
        or (image.mode == "P" and "transparency" in image.info)
        or "transparency" in image.info
    )

    if has_alpha:
        rgba = image.convert("RGBA")
        canvas = Image.new("RGB", rgba.size, _background_rgb(background))
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        return canvas

    if image.mode == "CMYK":
        return image.convert("RGB")
    if image.mode in ("1", "L", "I", "F", "P"):
        return image.convert("RGB")
    return image.convert("RGB")


def _ensure_minimum_dimensions(image: Image.Image, minimum: int = MIN_IMAGE_DIMENSION) -> Image.Image:
    """Upscale proportionally when either dimension is below the minimum. Never downscale."""
    width, height = image.size
    if width >= minimum and height >= minimum:
        return image

    scale = max(minimum / width, minimum / height)
    new_size = (max(minimum, round(width * scale)), max(minimum, round(height * scale)))
    return image.resize(new_size, Image.Resampling.LANCZOS)


def convert_one(source: Path, target: Path, quality: int = 95, background: str = "white") -> Path:
    """Convert one supported image to JPG; ensure both dimensions are at least 500px without changing aspect ratio."""
    source = Path(source)
    target = Path(target)
    if not source.exists() or not source.is_file():
        raise FileNotFoundError(f"Input file not found: {source}")
    if source.suffix.lower() not in ALL_SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {source.suffix}")

    target.parent.mkdir(parents=True, exist_ok=True)
    target = _unique_target(target)

    if source.suffix.lower() in RAW_EXTENSIONS:
        image = _raw_to_pil(source)
    else:
        image = _open_image(source)

    try:
        rgb = _to_rgb(image, background)
        resized = _ensure_minimum_dimensions(rgb)
        if resized is not rgb:
            rgb.close()
            rgb = resized
        save_options = {
            "format": "JPEG",
            "quality": max(1, min(100, int(quality))),
            "optimize": True,
            "progressive": True,
        }
        # Preserve EXIF where Pillow exposes it. Orientation is already applied.
        exif = image.info.get("exif")
        if exif:
            save_options["exif"] = exif
        rgb.save(target, **save_options)
    finally:
        try:
            image.close()
        except Exception:
            pass

    return target
