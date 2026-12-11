#!/usr/bin/env python3
"""Find and extract figures from local PDF textbooks into Obsidian Vault assets.

Usage:
  extract_pdf_figure.py --pdf PATH --find QUERY [--max-results N]
  extract_pdf_figure.py --pdf PATH --page N --out-dir PATH --prefix SLUG
                        [--min-size 32] [--include-small]
                        [--render] [--dpi 200] [--crop x0,y0,x1,y1]
  extract_pdf_figure.py --self-test
"""

from __future__ import annotations

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from pypdf import PdfReader

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional fallback
    Image = None  # type: ignore[assignment]


def normalize_whitespace(text: str) -> str:
    """Collapse arbitrary whitespace runs into single spaces."""
    return re.sub(r"\s+", " ", text or "").strip()


def parse_crop_box(spec: str) -> tuple[float, float, float, float]:
    """Parse and validate normalized crop box 'x0,y0,x1,y1' in [0, 1]."""
    parts = [p.strip() for p in spec.split(",")]
    if len(parts) != 4:
        raise ValueError(
            f"Invalid --crop '{spec}': expected 4 comma-separated floats x0,y0,x1,y1."
        )
    try:
        x0, y0, x1, y1 = (float(p) for p in parts)
    except ValueError as exc:
        raise ValueError(f"Invalid --crop '{spec}': values must be numbers.") from exc

    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError(
            f"Invalid --crop '{spec}': require 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1."
        )
    return x0, y0, x1, y1


def build_obsidian_embed(file_path: Path, out_dir: Path) -> str:
    """Compute Obsidian ![[...]] embed string relative to the enclosing Vault root."""
    resolved_file = file_path.resolve()
    resolved_out = out_dir.resolve()

    vault_root: Path | None = None
    for candidate in [resolved_out, *resolved_out.parents]:
        if candidate.name.lower() == "vault" or (candidate / ".obsidian").is_dir():
            vault_root = candidate
            break
    if vault_root is None:
        vault_root = resolved_out.parent

    try:
        rel_posix = resolved_file.relative_to(vault_root).as_posix()
    except ValueError:
        rel_posix = resolved_file.name
    return f"![[{rel_posix}]]"


def match_query_in_text(raw_text: str, query: str) -> tuple[bool, str | None]:
    """Check whether query matches normalized page text and return a short snippet."""
    norm_text = normalize_whitespace(raw_text)
    norm_query = normalize_whitespace(query)
    if not norm_text or not norm_query:
        return False, None

    idx = norm_text.lower().find(norm_query.lower())
    match_len = len(norm_query)
    if idx == -1:
        try:
            m = re.search(norm_query, norm_text, re.IGNORECASE)
        except re.error:
            m = None
        if not m:
            return False, None
        idx = m.start()
        match_len = max(1, m.end() - m.start())

    start = max(0, idx - 80)
    end = min(len(norm_text), idx + match_len + 120)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(norm_text) else ""
    return True, f"{prefix}{norm_text[start:end]}{suffix}"


def find_query_pages(
    pdf_path: Path, query: str, max_results: int = 10
) -> dict:
    """Search every PDF page for a figure caption or keyword query."""
    reader = PdfReader(str(pdf_path))
    matches = []
    for page_num, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        found, snippet = match_query_in_text(text, query)
        if not found:
            continue
        try:
            img_count = len(page.images)
        except Exception:
            img_count = 0
        matches.append(
            {
                "page": page_num,
                "snippet": snippet,
                "embedded_image_count": img_count,
            }
        )
        if len(matches) >= max_results:
            break

    return {
        "pdf": str(pdf_path.resolve()),
        "query": query,
        "matches": matches,
    }


def _save_png_bytes(raw_bytes: bytes, dest_png: Path) -> tuple[int | None, int | None]:
    """Save image bytes as PNG (via Pillow if installed), returning (width, height)."""
    if Image is not None:
        with Image.open(BytesIO(raw_bytes)) as img:
            width, height = img.size
            if img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            img.save(dest_png, format="PNG")
            return width, height
    dest_png.write_bytes(raw_bytes)
    return None, None


def _extract_embedded_images(
    page,
    out_dir: Path,
    prefix: str,
    min_size: int,
    include_small: bool,
) -> list[dict]:
    """Extract embedded raster images from a pypdf page into out_dir."""
    usable: list[tuple[bytes, str, int | None, int | None]] = []
    for img_file in page.images:
        raw_bytes = img_file.data
        orig_ext = Path(getattr(img_file, "name", "image.png")).suffix.lower() or ".png"
        width: int | None = None
        height: int | None = None

        if Image is not None:
            try:
                with Image.open(BytesIO(raw_bytes)) as img:
                    width, height = img.size
            except Exception:
                continue
            if not include_small and (width < min_size or height < min_size):
                continue

        usable.append((raw_bytes, orig_ext, width, height))

    if not usable:
        return []

    saved_files = []
    multi = len(usable) > 1
    for idx, (raw_bytes, orig_ext, width, height) in enumerate(usable, 1):
        stem = f"{prefix}-{idx}" if multi else prefix
        if Image is not None:
            out_path = out_dir / f"{stem}.png"
            w, h = _save_png_bytes(raw_bytes, out_path)
        else:
            out_path = out_dir / f"{stem}{orig_ext}"
            out_path.write_bytes(raw_bytes)
            w, h = width, height

        saved_files.append(
            {
                "path": str(out_path.resolve()),
                "width": w,
                "height": h,
                "embed": build_obsidian_embed(out_path, out_dir),
            }
        )
    return saved_files


def _render_pdf_page(
    pdf_path: Path,
    page_num: int,
    out_dir: Path,
    prefix: str,
    dpi: int,
    crop_box: tuple[float, float, float, float] | None,
) -> list[dict]:
    """Render a PDF page to PNG via pdftoppm (with optional normalized crop)."""
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        raise RuntimeError(
            "pdftoppm is required to render vector PDF pages (--render/--crop or no embedded images). "
            "Install poppler (e.g., `brew install poppler`)."
        )
    if crop_box is not None and Image is None:
        raise RuntimeError("Pillow (PIL) is required when using --crop.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_prefix = Path(tmp) / "page"
        subprocess.run(
            [
                pdftoppm,
                "-png",
                "-r",
                str(dpi),
                "-f",
                str(page_num),
                "-l",
                str(page_num),
                "-singlefile",
                str(pdf_path),
                str(tmp_prefix),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        rendered_png = Path(f"{tmp_prefix}.png")
        if not rendered_png.is_file():
            raise RuntimeError(f"pdftoppm failed to render page {page_num}.")

        out_path = out_dir / f"{prefix}.png"
        width: int | None = None
        height: int | None = None

        if Image is not None:
            with Image.open(rendered_png) as img:
                if crop_box is not None:
                    w, h = img.size
                    x0, y0, x1, y1 = crop_box
                    box = (int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))
                    if box[2] <= box[0] or box[3] <= box[1]:
                        raise ValueError("Crop box produced an empty image region.")
                    img = img.crop(box)
                width, height = img.size
                img.save(out_path, format="PNG")
        else:
            shutil.copyfile(rendered_png, out_path)

    return [
        {
            "path": str(out_path.resolve()),
            "width": width,
            "height": height,
            "embed": build_obsidian_embed(out_path, out_dir),
        }
    ]


def extract_page_figures(
    pdf_path: Path,
    page_num: int,
    out_dir: Path,
    prefix: str,
    min_size: int = 32,
    include_small: bool = False,
    render: bool = False,
    dpi: int = 200,
    crop_spec: str | None = None,
) -> dict:
    """Extract embedded figures from a PDF page or render/crop vector figures."""
    reader = PdfReader(str(pdf_path))
    total_pages = len(reader.pages)
    if page_num < 1 or page_num > total_pages:
        raise ValueError(
            f"Page {page_num} out of range (PDF has {total_pages} page(s))."
        )

    crop_box = parse_crop_box(crop_spec) if crop_spec else None
    out_dir.mkdir(parents=True, exist_ok=True)

    if render or crop_box is not None:
        files = _render_pdf_page(pdf_path, page_num, out_dir, prefix, dpi, crop_box)
        mode = "rendered_crop" if crop_box is not None else "rendered_page"
    else:
        page = reader.pages[page_num - 1]
        files = _extract_embedded_images(page, out_dir, prefix, min_size, include_small)
        if files:
            mode = "embedded_images"
        else:
            files = _render_pdf_page(pdf_path, page_num, out_dir, prefix, dpi, None)
            mode = "rendered_fallback"

    return {
        "pdf": str(pdf_path.resolve()),
        "page": page_num,
        "mode": mode,
        "files": files,
    }


def self_test() -> int:
    """Run isolated unit and synthetic-PDF extraction checks."""
    # 1. Crop box validation
    assert parse_crop_box("0.1, 0.2, 0.9, 0.8") == (0.1, 0.2, 0.9, 0.8)
    for bad in ("0.1,0.2,0.9", "0.5,0.2,0.5,0.8", "-0.1,0.2,0.9,0.8", "0.1,0.2,1.2,0.8"):
        try:
            parse_crop_box(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected ValueError for bad crop '{bad}'")

    # 2. Whitespace-normalized caption matching
    found, snippet = match_query_in_text("As shown in Figure\n   6.7 below, the 2s orbital...", "Figure 6.7")
    assert found and snippet is not None and "Figure 6.7" in snippet
    not_found, _ = match_query_in_text("Unrelated chapter text", "Figure 6.7")
    assert not not_found

    # 3. Obsidian embed path generation + synthetic PDF raster extraction
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        vault_assets = tmp_path / "Course" / "Vault" / "assets"
        embed = build_obsidian_embed(vault_assets / "fig-1.png", vault_assets)
        assert embed == "![[assets/fig-1.png]]", f"Unexpected embed: {embed}"

        if Image is not None:
            pdf_path = tmp_path / "synthetic.pdf"
            img = Image.new("RGB", (160, 100), color=(40, 120, 200))
            img.save(pdf_path, format="PDF")

            res = extract_page_figures(
                pdf_path=pdf_path,
                page_num=1,
                out_dir=vault_assets,
                prefix="synthetic-fig",
            )
            assert res["page"] == 1
            assert res["mode"] == "embedded_images"
            assert len(res["files"]) == 1
            entry = res["files"][0]
            assert entry["embed"] == "![[assets/synthetic-fig.png]]"
            assert Path(entry["path"]).is_file()
            assert entry["width"] == 160 and entry["height"] == 100

    print("self-test OK")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search PDF pages for figure captions and extract figures to Vault/assets/."
    )
    parser.add_argument("--pdf", help="Path to local PDF textbook")
    parser.add_argument("--find", help="Search pages for a figure caption or keyword")
    parser.add_argument("--max-results", type=int, default=10, help="Max search results (default: 10)")
    parser.add_argument("--page", type=int, help="1-based PDF page number to extract from")
    parser.add_argument("--out-dir", help="Output directory (e.g., Vault/assets)")
    parser.add_argument("--prefix", help="Output filename prefix (e.g., cds-fig-6-7)")
    parser.add_argument(
        "--min-size",
        type=int,
        default=32,
        help="Skip embedded images smaller than this width/height in px (default: 32)",
    )
    parser.add_argument(
        "--include-small",
        action="store_true",
        help="Keep small embedded images below --min-size",
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help="Force full-page PNG rendering via pdftoppm (for vector figures)",
    )
    parser.add_argument("--dpi", type=int, default=200, help="DPI for --render/--crop (default: 200)")
    parser.add_argument(
        "--crop",
        help="Normalized crop box x0,y0,x1,y1 in [0,1] (implies --render)",
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        return self_test()

    if not args.pdf:
        print("Error: --pdf is required unless --self-test is specified.", file=sys.stderr)
        return 1
    pdf_path = Path(args.pdf).expanduser().resolve()
    if not pdf_path.is_file():
        print(f"Error: PDF file not found: {pdf_path}", file=sys.stderr)
        return 1

    try:
        if args.find:
            result = find_query_pages(pdf_path, args.find, max_results=args.max_results)
        elif args.page is not None:
            if not args.out_dir or not args.prefix:
                raise ValueError("--out-dir and --prefix are required with --page.")
            result = extract_page_figures(
                pdf_path=pdf_path,
                page_num=args.page,
                out_dir=Path(args.out_dir).expanduser(),
                prefix=args.prefix,
                min_size=args.min_size,
                include_small=args.include_small,
                render=args.render,
                dpi=args.dpi,
                crop_spec=args.crop,
            )
        else:
            raise ValueError("Specify either --find QUERY or --page N --out-dir DIR --prefix SLUG.")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
