import argparse
import csv
import re
import sys
from collections.abc import Iterable
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageOps
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)

DEFAULT_DATA_FILE = Path("./data/serials.csv")
DEFAULT_FONT_PATH = Path("./fonts/arial.ttf")
DEFAULT_OUTPUT_DIR = Path("./export")
DEFAULT_COLUMN = "Serial"
DEFAULT_BOX_SIZE = 60
DEFAULT_BORDER = 4
DEFAULT_FONT_SIZE = 150
DEFAULT_ERROR_CORRECTION = "M"

ERROR_CORRECTION_MAP = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}

UNSAFE_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')

console = Console()


def create_directory_structure(directories: Iterable[Path]) -> None:
    """Create the necessary directory structure if it doesn't exist."""
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


def read_serials(filepath: Path, column: str = DEFAULT_COLUMN) -> tuple[list[str], int]:
    """Read serial numbers from a CSV file as strings.

    Returns a tuple of (serials, skipped_blank_rows).
    """
    if not filepath.is_file():
        raise FileNotFoundError(f"File not found: {filepath}")

    serials: list[str] = []
    skipped_blank = 0

    with filepath.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or column not in reader.fieldnames:
            available = ", ".join(reader.fieldnames or []) or "(none)"
            raise ValueError(
                f"Column '{column}' not found in {filepath}. Available columns: {available}"
            )

        for row in reader:
            raw_value = row.get(column)
            value = "" if raw_value is None else str(raw_value).strip()
            if not value:
                skipped_blank += 1
                continue
            serials.append(value)

    return serials, skipped_blank


def sanitize_filename(value: str) -> str:
    """Convert a serial number into a safe single-segment filename stem."""
    cleaned = UNSAFE_FILENAME_RE.sub("_", value).strip(" .")
    return cleaned or "serial"


def load_font(font_path: Path, font_size: int) -> ImageFont.FreeTypeFont:
    """Load a TrueType font from disk."""
    if not font_path.is_file():
        raise FileNotFoundError(f"Font file not found: {font_path}")
    return ImageFont.truetype(str(font_path), font_size)


def generate_qr(
    data: str,
    box_size: int = DEFAULT_BOX_SIZE,
    border: int = DEFAULT_BORDER,
    error_correction: int = qrcode.constants.ERROR_CORRECT_M,
) -> Image.Image:
    """Generate a QR code image as RGB."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=error_correction,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    font_path: Path | None,
    max_width: int,
    min_size: int = 24,
) -> ImageFont.FreeTypeFont:
    """Scale down the font if the rendered text would exceed max_width."""
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    if text_width <= max_width or font_path is None:
        return font

    scale = max_width / text_width
    new_size = max(min_size, int(font.size * scale))
    return ImageFont.truetype(str(font_path), new_size)


def add_text_to_image(
    img: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont,
    font_path: Path | None = None,
    padding: int = 40,
) -> Image.Image:
    """Add a centered text label cleanly below the QR code image."""
    img_width, img_height = img.size
    measure_draw = ImageDraw.Draw(img)
    max_text_width = max(1, img_width - padding * 2)
    render_font = _fit_font(measure_draw, text, font, font_path, max_text_width)

    left, top, right, bottom = measure_draw.textbbox((0, 0), text, font=render_font)
    text_width = right - left
    text_height = bottom - top

    base_height = img_height + text_height + padding * 2
    base = Image.new("RGB", (img_width, base_height), "white")
    base.paste(img, (0, 0))

    draw = ImageDraw.Draw(base)
    text_x = (img_width - text_width) / 2 - left
    text_y = img_height + padding - top
    draw.text((text_x, text_y), text, fill=(0, 0, 0), font=render_font)

    return base


def save_image(img: Image.Image, output_path: Path, invert: bool = True) -> None:
    """Save a QR code image as PNG, optionally inverting colors."""
    rgb_image = img.convert("RGB")
    result = ImageOps.invert(rgb_image) if invert else rgb_image
    result.save(output_path)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate labeled QR code PNG images from a CSV file of serial numbers."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help=f"Input CSV file path (default: {DEFAULT_DATA_FILE})",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory for PNG images (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "-c",
        "--column",
        default=DEFAULT_COLUMN,
        help=f"CSV column containing serial numbers (default: {DEFAULT_COLUMN})",
    )
    parser.add_argument(
        "--font",
        type=Path,
        default=DEFAULT_FONT_PATH,
        help=f"Path to a TrueType font file (default: {DEFAULT_FONT_PATH})",
    )
    parser.add_argument(
        "--font-size",
        type=int,
        default=DEFAULT_FONT_SIZE,
        help=f"Base font size in points (default: {DEFAULT_FONT_SIZE})",
    )
    parser.add_argument(
        "--box-size",
        type=int,
        default=DEFAULT_BOX_SIZE,
        help=f"Pixel size of each QR module (default: {DEFAULT_BOX_SIZE})",
    )
    parser.add_argument(
        "--border",
        type=int,
        default=DEFAULT_BORDER,
        help=f"Quiet-zone border width in QR modules (default: {DEFAULT_BORDER})",
    )
    parser.add_argument(
        "--error-correction",
        choices=tuple(ERROR_CORRECTION_MAP),
        default=DEFAULT_ERROR_CORRECTION,
        help=f"QR error correction level (default: {DEFAULT_ERROR_CORRECTION})",
    )
    parser.add_argument(
        "--no-invert",
        action="store_true",
        help="Save standard black-on-white QR codes instead of inverted white-on-black",
    )
    parser.add_argument(
        "--preserve-case",
        action="store_true",
        help="Keep the original letter casing from the CSV instead of uppercasing",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    console.print(
        Panel.fit(
            "[bold]QR Code Generator[/]\nGenerates QR codes from serial numbers",
            border_style="blue",
        )
    )

    if args.input == DEFAULT_DATA_FILE:
        create_directory_structure([DEFAULT_DATA_FILE.parent, args.font.parent, args.output_dir])
    else:
        create_directory_structure([args.output_dir])

    console.print(f"\n[dim]Reading data from[/] [cyan]{args.input}[/]")
    try:
        serials, skipped_blank = read_serials(args.input, column=args.column)
        font = load_font(args.font, args.font_size)
    except (FileNotFoundError, ValueError, OSError) as exc:
        console.print(f"[red bold]Error:[/] {exc}")
        return 1

    if skipped_blank:
        console.print(f"[yellow]Warning:[/] Skipped {skipped_blank} blank row(s)")

    if not serials:
        console.print("[yellow]Warning:[/] No serial numbers found to process.")
        return 0

    total = len(serials)
    console.print(f"[dim]Found[/] [green]{total}[/] [dim]serial numbers to process[/]\n")

    error_correction = ERROR_CORRECTION_MAP[args.error_correction]
    invert = not args.no_invert
    used_names: dict[str, int] = {}
    duplicates = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Generating QR codes...", total=total)

        for raw_serial in serials:
            display_serial = raw_serial if args.preserve_case else raw_serial.upper()
            progress.update(task, description=f"[cyan]Processing [bold]{display_serial}[/bold]")

            stem = sanitize_filename(display_serial)
            if stem in used_names:
                duplicates += 1
                used_names[stem] += 1
                output_path = args.output_dir / f"{stem}_{used_names[stem]}.png"
            else:
                used_names[stem] = 1
                output_path = args.output_dir / f"{stem}.png"

            img = generate_qr(
                display_serial,
                box_size=args.box_size,
                border=args.border,
                error_correction=error_correction,
            )
            img_with_text = add_text_to_image(
                img,
                display_serial,
                font,
                font_path=args.font,
            )
            save_image(img_with_text, output_path, invert=invert)

            progress.advance(task)

    console.print(f"\n[green]✓[/] Successfully generated [bold]{total}[/] QR codes")
    if duplicates:
        console.print(
            f"[yellow]Note:[/] {duplicates} duplicate/colliding filename(s) "
            "were suffixed to avoid overwrites"
        )
    console.print(f"[dim]Output directory:[/] [cyan]{args.output_dir}[/]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
