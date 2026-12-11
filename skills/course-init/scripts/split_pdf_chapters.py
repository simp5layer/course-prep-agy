#!/usr/bin/env python3
"""Split a PDF textbook into per-chapter Markdown files using its PDF outline."""
import argparse
import os
import re
import shutil
import subprocess
import sys

from pypdf import PdfReader


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70]


def extract_pages_text(pdf_path: str, start: int, end: int, reader: PdfReader) -> str:
    if shutil.which("pdftotext"):
        raw = subprocess.check_output(
            ["pdftotext", "-f", str(start), "-l", str(end), pdf_path, "-"]
        ).decode("utf-8", errors="ignore")
        return raw.replace("\f", "\n\n---\n\n")
    chunks = []
    for p in range(start - 1, end):
        chunks.append(reader.pages[p].extract_text() or "")
    return "\n\n---\n\n".join(chunks)


def top_level_outline(reader: PdfReader) -> list[tuple[str, int]]:
    entries = []
    for item in reader.outline or []:
        if isinstance(item, list):
            continue
        try:
            page = reader.get_destination_page_number(item) + 1
            title = (item.title or "").strip()
            if title:
                entries.append((title, page))
        except Exception:
            continue
    return entries


def main() -> int:
    ap = argparse.ArgumentParser(description="Split a PDF textbook by top-level outline.")
    ap.add_argument("--pdf", required=True, help="Path to source PDF")
    ap.add_argument("--out-dir", required=True, help="Output directory for chapter .md files")
    ap.add_argument("--prefix", default="ch", help="Filename prefix (e.g., ch or cds)")
    ap.add_argument("--dry-run", action="store_true", help="Print outline without writing files")
    args = ap.parse_args()

    reader = PdfReader(args.pdf)
    total_pages = len(reader.pages)
    chapters = top_level_outline(reader)

    if not chapters:
        print("No top-level PDF bookmarks/outline found.", file=sys.stderr)
        return 1

    os.makedirs(args.out_dir, exist_ok=True)
    rel_pdf = os.path.relpath(args.pdf, args.out_dir)

    for idx, (title, start) in enumerate(chapters, 1):
        end = chapters[idx][1] - 1 if idx < len(chapters) else total_pages
        if end < start:
            end = start
        fname = f"{args.prefix}-{idx:02d}-{slugify(title)}.md"
        if args.dry_run:
            print(f"{fname} (pp.{start}-{end}): {title}")
            continue

        text = extract_pages_text(args.pdf, start, end, reader)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        header = (
            "---\n"
            f'title: "{title.replace(chr(34), chr(39))}"\n'
            f"chapter_index: {idx}\n"
            f'source_pdf: "{rel_pdf}"\n'
            f'pages: "{start}-{end}"\n'
            "---\n\n"
            f"# {title}\n\n"
        )
        out_path = os.path.join(args.out_dir, fname)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(header + text + "\n")
        print(f"Wrote {fname} (pp.{start}-{end}, {len(text)} chars)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
