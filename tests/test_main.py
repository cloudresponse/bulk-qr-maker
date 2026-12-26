from pathlib import Path

import pytest
from PIL import Image

import main

FONT_PATH = Path(__file__).resolve().parent.parent / "fonts" / "arial.ttf"


def test_read_serials_preserves_leading_zeros_and_skips_blanks(tmp_path: Path) -> None:
    csv_file = tmp_path / "serials.csv"
    csv_file.write_text("Serial\n001234\n  \nabc123\n\n999999\n", encoding="utf-8-sig")

    serials, skipped = main.read_serials(csv_file)

    assert serials == ["001234", "abc123", "999999"]
    # csv.DictReader ignores completely empty lines; whitespace-only rows are counted
    assert skipped == 1


def test_read_serials_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        main.read_serials(tmp_path / "missing.csv")


def test_read_serials_missing_column_raises(tmp_path: Path) -> None:
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("ID,Name\n1,Widget\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Column 'Serial' not found"):
        main.read_serials(csv_file)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ABC123", "ABC123"),
        ("A/B\\C:D*E", "A_B_C_D_E"),
        ("..", "serial"),
        ("  item.1. ", "item.1"),
    ],
)
def test_sanitize_filename(raw: str, expected: str) -> None:
    assert main.sanitize_filename(raw) == expected


def test_generate_and_label_qr_image(tmp_path: Path) -> None:
    font = main.load_font(FONT_PATH, 150)
    qr = main.generate_qr("001234", box_size=10, border=4)
    labeled = main.add_text_to_image(qr, "001234", font, font_path=FONT_PATH, padding=20)

    assert labeled.width == qr.width
    assert labeled.height > qr.height

    output_path = tmp_path / "001234.png"
    main.save_image(labeled, output_path, invert=True)
    with Image.open(output_path) as saved:
        assert saved.format == "PNG"
        assert saved.size == labeled.size
        # Top-left corner of inverted quiet zone should be black (0, 0, 0)
        assert saved.getpixel((0, 0)) == (0, 0, 0)


def test_add_text_scales_long_serials_to_fit() -> None:
    font = main.load_font(FONT_PATH, 150)
    qr = main.generate_qr("VERY-LONG-SERIAL-NUMBER-1234567890", box_size=10, border=4)
    labeled = main.add_text_to_image(
        qr,
        "VERY-LONG-SERIAL-NUMBER-1234567890",
        font,
        font_path=FONT_PATH,
        padding=20,
    )

    assert labeled.width == qr.width
    assert labeled.height > qr.height


def test_main_end_to_end_handles_duplicates_and_flags(tmp_path: Path) -> None:
    csv_file = tmp_path / "input.csv"
    out_dir = tmp_path / "out"
    csv_file.write_text("Code\n00123\na/b\na_b\n\n", encoding="utf-8")

    exit_code = main.main(
        [
            "--input",
            str(csv_file),
            "--output-dir",
            str(out_dir),
            "--column",
            "Code",
            "--font",
            str(FONT_PATH),
            "--box-size",
            "10",
            "--no-invert",
            "--preserve-case",
        ]
    )

    assert exit_code == 0
    generated = sorted(p.name for p in out_dir.glob("*.png"))
    assert generated == ["00123.png", "a_b.png", "a_b_2.png"]

    with Image.open(out_dir / "00123.png") as img:
        # Non-inverted quiet zone corner should be white
        assert img.getpixel((0, 0)) == (255, 255, 255)


def test_main_returns_error_on_missing_input(tmp_path: Path) -> None:
    exit_code = main.main(
        [
            "--input",
            str(tmp_path / "does_not_exist.csv"),
            "--output-dir",
            str(tmp_path / "out"),
            "--font",
            str(FONT_PATH),
        ]
    )
    assert exit_code == 1
