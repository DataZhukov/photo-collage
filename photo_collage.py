#!/usr/bin/env python3
import argparse
import math
import os
from pathlib import Path
from typing import List

from PIL import Image, ImageOps


A4_MM = (210.0, 297.0)
DEFAULT_DPI = 300
DEFAULT_MARGIN_MM = 10.0
DEFAULT_SPACER_MM = 5.0


def mm_to_px(value_mm: float, dpi: int) -> int:
    return int(round(value_mm * dpi / 25.4))


def find_images(folder: Path) -> List[Path]:
    allowed = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}
    images = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in allowed]
    return sorted(images, key=lambda p: p.name.lower())


def build_pages(images: List[Path], w: int, h: int, spacer_mm: float, margin_mm: float, dpi: int) -> List[Image.Image]:
    if w <= 0 or h <= 0:
        raise ValueError("w and h must both be greater than 0")
    if not images:
        raise ValueError("No images found in the source folder")

    page_w_px = mm_to_px(A4_MM[0], dpi)
    page_h_px = mm_to_px(A4_MM[1], dpi)
    spacer_px = mm_to_px(spacer_mm, dpi)
    margin_px = mm_to_px(margin_mm, dpi)

    cell_w = (page_w_px - 2 * margin_px - (w - 1) * spacer_px) / w
    cell_h = (page_h_px - 2 * margin_px - (h - 1) * spacer_px) / h

    if cell_w <= 0 or cell_h <= 0:
        raise ValueError("The chosen grid is too dense for A4 paper")

    pages: List[Image.Image] = []
    page_index = 0
    while page_index < len(images):
        page = Image.new("RGB", (page_w_px, page_h_px), "white")
        for slot in range(w * h):
            if page_index >= len(images):
                break

            image_path = images[page_index]
            image = Image.open(image_path)
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")
            page_index += 1

            row = slot // w
            col = slot % w
            cell_w_px = int(round(cell_w))
            cell_h_px = int(round(cell_h))
            x0 = int(round(margin_px + col * (cell_w_px + spacer_px)))
            y0 = int(round(margin_px + row * (cell_h_px + spacer_px)))

            resized = ImageOps.contain(image, (cell_w_px, cell_h_px))
            offset_x = x0 + (cell_w_px - resized.width) // 2
            offset_y = y0 + (cell_h_px - resized.height) // 2
            page.paste(resized, (offset_x, offset_y))
            image.close()

        pages.append(page)

    return pages


def save_pdf(pages: List[Image.Image], pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if len(pages) == 1:
        pages[0].save(pdf_path, resolution=DEFAULT_DPI)
    else:
        pages[0].save(
            pdf_path,
            save_all=True,
            append_images=pages[1:],
            resolution=DEFAULT_DPI,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an A4 multi-page photo collage PDF from a folder of photos")
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "Photos", help="Folder containing the source images")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output" / "photo_collage_a4.pdf", help="Output PDF file")
    parser.add_argument("--w", type=int, default=2, help="Number of photos across the page")
    parser.add_argument("--h", type=int, default=2, help="Number of photos down the page")
    parser.add_argument("--spacer", type=float, default=DEFAULT_SPACER_MM, help="Spacer between photos in millimeters")
    parser.add_argument("--margin", type=float, default=DEFAULT_MARGIN_MM, help="Outer margin in millimeters")
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI, help="Output DPI for the PDF")
    args = parser.parse_args()

    input_folder = args.input.resolve()
    output_path = args.output.resolve()

    if not input_folder.exists():
        raise FileNotFoundError(f"Input folder does not exist: {input_folder}")
    if not input_folder.is_dir():
        raise NotADirectoryError(f"Input path is not a directory: {input_folder}")

    images = find_images(input_folder)
    if not images:
        raise FileNotFoundError(f"No image files were found in {input_folder}")

    pages = build_pages(images, args.w, args.h, args.spacer, args.margin, args.dpi)
    save_pdf(pages, output_path)

    print(f"Found {len(images)} images")
    print(f"Total pages needed: {len(pages)}")
    print(f"Saved PDF to: {output_path}")


if __name__ == "__main__":
    main()
