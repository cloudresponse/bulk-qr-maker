# Bulk QR Maker

A Python application that generates labeled QR code PNG images from serial numbers stored in a CSV file. By default, QR codes include the uppercase serial number text centered below the code and are saved as inverted (white on black) PNG files.

## Features

- Reads serial numbers safely as strings (preserving leading zeros and skipping blank rows)
- Generates QR codes using only lightweight dependencies (`qrcode`, `Pillow`, `rich` — no `pandas`)
- Centers and auto-scales serial number text below the QR code so labels never overlap or clip
- Sanitizes filenames and suffixes duplicates to prevent silent overwrites
- Supports CLI flags for input/output paths, column name, font, size, border, error correction, case preservation, and standard black-on-white output
- Displays terminal progress with `rich`

## Requirements

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) (recommended) or `pip`

## Installation

### Using uv (Recommended)

```bash
git clone https://github.com/cloudresponse/bulk-qr-maker.git
cd bulk-qr-maker
uv sync
```

### Using pip

```bash
git clone https://github.com/cloudresponse/bulk-qr-maker.git
cd bulk-qr-maker
pip install .
```

## Usage

1. **Prepare your data**: Create a CSV file named `serials.csv` in the `data/` directory with a column named `Serial` containing your serial numbers.

   Example `data/serials.csv`:
   ```csv
   Serial
   ABC123
   001234
   GHI789
   ```

2. **Run the application**:

   ```bash
   uv run python main.py
   ```

   Or with custom options:

   ```bash
   uv run python main.py --input path/to/items.csv --output-dir out --column ID --no-invert
   ```

3. **Find your output**: Generated QR code PNGs are saved in `export/` (e.g. `ABC123.png`, `001234.png`).

### CLI Options

| Option | Default | Description |
| --- | --- | --- |
| `-i`, `--input` | `./data/serials.csv` | Input CSV file path |
| `-o`, `--output-dir` | `./export` | Output directory for PNG images |
| `-c`, `--column` | `Serial` | CSV column containing serial numbers |
| `--font` | `./fonts/arial.ttf` | Path to a TrueType font file |
| `--font-size` | `150` | Base font size in points (auto-scales down if too wide) |
| `--box-size` | `60` | Pixel size of each QR module |
| `--border` | `4` | Quiet-zone border width in QR modules |
| `--error-correction` | `M` | QR error correction level (`L`, `M`, `Q`, `H`) |
| `--no-invert` | `False` | Save standard black-on-white QR codes |
| `--preserve-case` | `False` | Keep original letter casing from the CSV |

## Development

Run linting and tests:

```bash
uv run ruff check .
uv run pytest
```

## Project Structure

```
bulk-qr-maker/
├── main.py              # Main CLI application script
├── tests/
│   └── test_main.py     # Unit tests
├── pyproject.toml       # Project configuration and dependencies
├── uv.lock              # Locked dependency versions
├── README.md            # This file
├── .gitignore           # Git ignore rules
├── data/                # Input CSV files (gitignored)
├── fonts/               # Font files
│   └── arial.ttf        # Default font for text rendering
└── export/              # Generated QR code images (gitignored)
```

## Dependencies

- **qrcode[pil]**: QR code generation
- **Pillow (PIL)**: Image processing and text rendering
- **rich**: Terminal output and progress bars

## Author

Grant Johnson <grant.johnson@cloudresponse.co.uk>