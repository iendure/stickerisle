#!/usr/bin/env python3
# ==============================================================================
# Project:  StickerIsle (stickerisle.py)
# Version:  1.3
# Author:   ENDURE (@iendure) — Fernando José Caicedo Albarello
# Website:  https://endure.digital
# GitHub:   https://github.com/iendure
# YouTube:  https://www.youtube.com/@endure.digital
# ==============================================================================
"""
StickerIsle v1.3 — High-Fidelity Sticker Grid & Sheet Extractor TUI.

Addresses common sticker grid/sheet export issues where cutouts end up too
small or lose crispness due to unnecessary resizing, tight cropping, or poor
resampling filters:
  1. Preserves native cropped resolution when scale == 1.0 (no extra resize
     pass), avoiding destructive resampling.
  2. Lets users choose a positive decimal scale factor in the TUI (or via CLI
     `--scale`, such as `1.5`, `0.6`, `1.0`, `2.0`), applying:
       - `Image.Resampling.LANCZOS` when scaling up (`factor > 1.0`) with a
         subtle, controlled `UnsharpMask` on RGB channels while preserving the
         alpha channel (`RGBA`).
       - `Image.Resampling.LANCZOS` when scaling down (`factor < 1.0`) with a
         light anti-aliasing pre-blur (`GaussianBlur` radius 0.35) to reduce
         stair-stepping without muddying edges.
  3. Crops each sticker with safety `padding` and connected-component or explicit
     `NxM` grid detection so outer borders and contours are not clipped.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageChops, ImageFilter, ImageOps
except ImportError:
    print("Error: Pillow (PIL) is required. Install 'python-pillow' or 'pillow'.", file=sys.stderr)
    sys.exit(1)

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.prompt import Prompt
    from rich.table import Table
    from rich.text import Text
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

try:
    from prompt_toolkit import prompt as pt_prompt
    HAS_PT = True
except ImportError:
    HAS_PT = False


VERSION = "1.3"
PROJECT_NAME = "StickerIsle"
AUTHOR_BRAND = "ENDURE (@iendure) — Fernando José Caicedo Albarello"
WEBSITE_URL = "https://endure.digital"
GITHUB_URL = "https://github.com/iendure"
YOUTUBE_URL = "https://www.youtube.com/@endure.digital"

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
console = Console() if HAS_RICH else None


@dataclass
class StickerExportResult:
    source_file: Path
    sticker_index: int
    output_file: Path
    raw_size: Tuple[int, int]
    final_size: Tuple[int, int]
    scale_used: float
    status: str = "OK"
    note: str = ""


@dataclass
class BatchSummary:
    total_sheets: int = 0
    total_stickers: int = 0
    exported_count: int = 0
    skipped_count: int = 0
    error_count: int = 0
    results: List[StickerExportResult] = field(default_factory=list)


def hdr(message: str) -> None:
    if HAS_RICH and console:
        console.print(f"\n[bold #00e0af]▶ {message}[/bold #00e0af]")
    else:
        print(f"\n▶ {message}")


def ok(message: str) -> None:
    if HAS_RICH and console:
        console.print(f"[bold green]✔[/bold green] {message}")
    else:
        print(f"✔ {message}")


def info(message: str) -> None:
    if HAS_RICH and console:
        console.print(f"[cyan]ℹ[/cyan] {message}")
    else:
        print(f"ℹ {message}")


def warn(message: str) -> None:
    if HAS_RICH and console:
        console.print(f"[yellow]⚠[/yellow] {message}")
    else:
        print(f"⚠ {message}")


def err(message: str) -> None:
    if HAS_RICH and console:
        console.print(f"[bold red]✖[/bold red] {message}", file=sys.stderr)
    else:
        print(f"✖ {message}", file=sys.stderr)


def print_banner() -> None:
    if HAS_RICH and console:
        body = Text()
        body.append(f"{PROJECT_NAME} v{VERSION}", style="bold #00e0af")
        body.append("  —  High-Fidelity Sticker Grid & Sheet Extractor\n", style="bold white")
        body.append(f"Author: {AUTHOR_BRAND}\n", style="cyan")
        body.append(f"Web: {WEBSITE_URL}  |  GitHub: {GITHUB_URL}  |  YouTube: {YOUTUBE_URL}", style="dim white")
        console.print(
            Panel(
                body,
                border_style="#00e0af",
                title="[bold #00e0af]ENDURE TOOLING[/bold #00e0af]",
                subtitle="[dim]Minimal resolution loss · Configurable scale factor[/dim]",
            )
        )
    else:
        print("=" * 72)
        print(f"{PROJECT_NAME} v{VERSION} — {AUTHOR_BRAND}")
        print(f"Web: {WEBSITE_URL} | GitHub: {GITHUB_URL} | YouTube: {YOUTUBE_URL}")
        print("=" * 72)


def sanitize_stem(name: str) -> str:
    cleaned = re.sub(r"[^\w\-.]+", "_", name.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    return cleaned or "sticker_sheet"


def parse_scale_factor(raw_value: str) -> Optional[float]:
    normalized = raw_value.strip().replace(",", ".")
    try:
        val = float(normalized)
    except ValueError:
        return None
    if not math.isfinite(val) or val <= 0.0 or val > 16.0:
        return None
    return round(val, 6)


def parse_grid_hint(raw_grid: str) -> Optional[Tuple[int, int]]:
    text = raw_grid.strip().lower()
    if not text or text in {"auto", "a", "none", "0"}:
        return None
    match = re.match(r"^(\d{1,2})\s*[x×*:,]\s*(\d{1,2})$", text)
    if not match:
        return None
    cols = int(match.group(1))
    rows = int(match.group(2))
    if cols < 1 or rows < 1 or cols > 32 or rows > 32:
        return None
    return (cols, rows)


def ask_input_path(default_path: str) -> Path:
    hdr("1. Input Path (sticker sheet/grid file or folder with images)")
    info("Enter a single image file (PNG, JPG, WEBP, etc.) or a directory containing grid sheets.")
    while True:
        if HAS_RICH and console:
            raw = Prompt.ask("Input path", default=default_path).strip()
        elif HAS_PT:
            raw = pt_prompt("Input path: ", default=default_path).strip()
        else:
            raw = input(f"Input path [{default_path}]: ").strip() or default_path

        candidate = Path(raw).expanduser()
        if candidate.exists():
            return candidate.resolve()
        err(f"Path does not exist: {candidate}")


def ask_output_dir(default_dir: str) -> Path:
    hdr("2. Output Directory for Exported Stickers")
    while True:
        if HAS_RICH and console:
            raw = Prompt.ask("Output directory", default=default_dir).strip()
        elif HAS_PT:
            raw = pt_prompt("Output directory: ", default=default_dir).strip()
        else:
            raw = input(f"Output directory [{default_dir}]: ").strip() or default_dir

        target = Path(raw).expanduser()
        try:
            target.mkdir(parents=True, exist_ok=True)
            return target.resolve()
        except OSError as exc:
            err(f"Cannot create or access output directory: {exc}")


def ask_scale_factor(default_scale: float) -> float:
    hdr("3. Export Scale Factor (minimal resolution loss)")
    info("Examples: '1.0' (native cropped size, no resize), '1.5' (+50% size), '0.6' (60% size).")
    info("Upscaling (> 1.0) uses LANCZOS + controlled micro-sharpen; downscaling (< 1.0) uses anti-aliased filtering.")
    while True:
        default_str = f"{default_scale:g}"
        if HAS_RICH and console:
            raw = Prompt.ask("Scale factor (e.g., 1.5, 0.6, 1.0)", default=default_str).strip()
        elif HAS_PT:
            raw = pt_prompt(f"Scale factor [{default_str}]: ", default_str).strip()
        else:
            raw = input(f"Scale factor [{default_str}]: ").strip() or default_str

        parsed = parse_scale_factor(raw)
        if parsed is not None:
            ok(f"Selected scale factor: {parsed:g}x")
            return parsed
        err("Enter a valid positive decimal number up to 16 (for example: 1.5, 0.6, 1.0).")


def ask_grid_and_padding(default_grid: str, default_padding: int) -> Tuple[Optional[Tuple[int, int]], int]:
    hdr("4. Grid Layout & Crop Padding")
    info("Enter 'auto' for automatic sticker/cell detection or 'NxM' (e.g., 4x4, 3x4) to enforce a grid.")
    while True:
        if HAS_RICH and console:
            raw_g = Prompt.ask("Grid (auto or ColsxRows)", default=default_grid).strip()
        else:
            raw_g = input(f"Grid [{default_grid}]: ").strip() or default_grid
        grid = parse_grid_hint(raw_g)
        if raw_g.strip().lower() in {"", "auto", "a", "none"} or grid is not None:
            break
        err("Invalid grid format. Use 'auto' or a layout like '4x4'.")

    while True:
        if HAS_RICH and console:
            raw_p = Prompt.ask("Safety margin in pixels (padding)", default=str(default_padding)).strip()
        else:
            raw_p = input(f"Safety margin in pixels [{default_padding}]: ").strip() or str(default_padding)
        try:
            pad = int(raw_p)
            if 0 <= pad <= 200:
                return grid, pad
        except ValueError:
            pass
        err("Enter an integer between 0 and 200.")


def collect_source_images(input_path: Path) -> List[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() in SUPPORTED_EXTS:
            return [input_path]
        return []
    files: List[Path] = []
    for root, _, filenames in os.walk(input_path):
        for fname in sorted(filenames):
            p = Path(root) / fname
            if p.suffix.lower() in SUPPORTED_EXTS:
                files.append(p.resolve())
    return files


def estimate_background_color(rgba: Image.Image) -> Tuple[int, int, int]:
    """Estimate dominant background color by sampling outer sheet borders."""
    w, h = rgba.size
    px = rgba.load()
    samples: List[Tuple[int, int, int]] = []
    step_x = max(1, w // 32)
    step_y = max(1, h // 32)

    for x in range(0, w, step_x):
        for y in (0, min(h - 1, 2), max(0, h - 3), h - 1):
            r, g, b, a = px[x, y]
            if a > 200:
                samples.append((r, g, b))

    for y in range(0, h, step_y):
        for x in (0, min(w - 1, 2), max(0, w - 3), w - 1):
            r, g, b, a = px[x, y]
            if a > 200:
                samples.append((r, g, b))

    if not samples:
        return (255, 255, 255)

    buckets: Dict[Tuple[int, int, int], List[Tuple[int, int, int]]] = {}
    for r, g, b in samples:
        key = (r // 16, g // 16, b // 16)
        buckets.setdefault(key, []).append((r, g, b))

    best_group = max(buckets.values(), key=len)
    n = len(best_group)
    return (
        sum(c[0] for c in best_group) // n,
        sum(c[1] for c in best_group) // n,
        sum(c[2] for c in best_group) // n,
    )


def build_foreground_mask(rgba: Image.Image) -> Image.Image:
    """Build a binary (0/255) mask of sticker foreground pixels."""
    alpha = rgba.getchannel("A")
    alpha_extrema = alpha.getextrema()

    if alpha_extrema[0] < 245:
        mask = alpha.point(lambda p: 255 if p > 24 else 0, mode="L")
        return mask.filter(ImageFilter.MaxFilter(3))

    bg_r, bg_g, bg_b = estimate_background_color(rgba)
    rgb = rgba.convert("RGB")
    r_ch, g_ch, b_ch = rgb.split()

    dr = r_ch.point(lambda v: abs(v - bg_r))
    dg = g_ch.point(lambda v: abs(v - bg_g))
    db = b_ch.point(lambda v: abs(v - bg_b))

    diff_max = ImageChops.lighter(ImageChops.lighter(dr, dg), db)
    mask = diff_max.point(lambda d: 255 if d > 22 else 0, mode="L")
    return mask.filter(ImageFilter.MaxFilter(5))


def find_connected_boxes(mask: Image.Image, min_area: int) -> List[Tuple[int, int, int, int]]:
    """Find bounding boxes of connected foreground components in a binary mask."""
    w, h = mask.size
    px = mask.load()
    visited = bytearray(w * h)
    boxes: List[Tuple[int, int, int, int]] = []

    for y in range(h):
        row_offset = y * w
        for x in range(w):
            idx = row_offset + x
            if visited[idx] or px[x, y] == 0:
                continue

            queue = [(x, y)]
            visited[idx] = 1
            min_x = max_x = x
            min_y = max_y = y
            area = 0

            head = 0
            while head < len(queue):
                cx, cy = queue[head]
                head += 1
                area += 1

                if cx < min_x:
                    min_x = cx
                if cx > max_x:
                    max_x = cx
                if cy < min_y:
                    min_y = cy
                if cy > max_y:
                    max_y = cy

                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        n_idx = ny * w + nx
                        if not visited[n_idx] and px[nx, ny] != 0:
                            visited[n_idx] = 1
                            queue.append((nx, ny))

            if area >= min_area:
                boxes.append((min_x, min_y, max_x + 1, max_y + 1))

    if not boxes:
        return []
    avg_h = sum(b[3] - b[1] for b in boxes) / len(boxes)
    row_band = max(12.0, avg_h * 0.55)
    boxes.sort(key=lambda b: (int(((b[1] + b[3]) * 0.5) // row_band), b[0]))
    return boxes


def extract_sticker_boxes(
    rgba: Image.Image,
    grid_hint: Optional[Tuple[int, int]],
    padding: int,
) -> List[Tuple[int, int, int, int]]:
    w, h = rgba.size

    if grid_hint is not None:
        cols, rows = grid_hint
        cell_w = w / cols
        cell_h = h / rows
        mask = build_foreground_mask(rgba)
        m_px = mask.load()
        boxes: List[Tuple[int, int, int, int]] = []

        for r in range(rows):
            for c in range(cols):
                x0 = int(round(c * cell_w))
                y0 = int(round(r * cell_h))
                x1 = int(round((c + 1) * cell_w))
                y1 = int(round((r + 1) * cell_h))

                fg_x0, fg_y0, fg_x1, fg_y1 = x1, y1, x0, y0
                has_fg = False
                for yy in range(y0, min(h, y1)):
                    for xx in range(x0, min(w, x1)):
                        if m_px[xx, yy] != 0:
                            has_fg = True
                            if xx < fg_x0:
                                fg_x0 = xx
                            if yy < fg_y0:
                                fg_y0 = yy
                            if xx + 1 > fg_x1:
                                fg_x1 = xx + 1
                            if yy + 1 > fg_y1:
                                fg_y1 = yy + 1

                if has_fg and fg_x1 > fg_x0 and fg_y1 > fg_y0:
                    bx0 = max(x0, fg_x0 - padding)
                    by0 = max(y0, fg_y0 - padding)
                    bx1 = min(x1, fg_x1 + padding)
                    by1 = min(y1, fg_y1 + padding)
                    boxes.append((bx0, by0, bx1, by1))
                else:
                    boxes.append((x0, y0, x1, y1))
        return boxes

    mask = build_foreground_mask(rgba)
    min_area = max(64, int((w * h) * 0.0015))
    raw_boxes = find_connected_boxes(mask, min_area=min_area)

    merged: List[Tuple[int, int, int, int]] = []
    gap = max(4, padding)
    for box in raw_boxes:
        x0, y0, x1, y1 = box
        did_merge = False
        for i, (mx0, my0, mx1, my1) in enumerate(merged):
            horiz_overlap = not (x1 + gap < mx0 or x0 - gap > mx1)
            vert_overlap = not (y1 + gap < my0 or y0 - gap > my1)
            if horiz_overlap and vert_overlap:
                merged[i] = (
                    min(mx0, x0),
                    min(my0, y0),
                    max(mx1, x1),
                    max(my1, y1),
                )
                did_merge = True
                break
        if not did_merge:
            merged.append((x0, y0, x1, y1))

    final_boxes: List[Tuple[int, int, int, int]] = []
    for x0, y0, x1, y1 in merged:
        bx0 = max(0, x0 - padding)
        by0 = max(0, y0 - padding)
        bx1 = min(w, x1 + padding)
        by1 = min(h, y1 + padding)
        if (bx1 - bx0) >= 8 and (by1 - by0) >= 8:
            final_boxes.append((bx0, by0, bx1, by1))

    return final_boxes if final_boxes else [(0, 0, w, h)]


def apply_minimum_loss_scale(crop_rgba: Image.Image, scale: float) -> Image.Image:
    """
    Apply scale factor while minimizing resolution and sharpness loss:
      - If |scale - 1.0| < 1e-6: return native crop untouched (no resize).
      - Compute rounded target dimensions (>= 1 px).
      - If scale < 1.0: apply a light anti-aliasing pre-blur (radius 0.35)
        before LANCZOS downsampling to curb jagged edges without muddying.
      - If scale > 1.0: resize with LANCZOS and apply a subtle UnsharpMask
        (radius=1.0, percent=45, threshold=3) on RGB while keeping alpha intact.
    """
    if abs(scale - 1.0) < 1e-6:
        return crop_rgba

    orig_w, orig_h = crop_rgba.size
    target_w = max(1, int(round(orig_w * scale)))
    target_h = max(1, int(round(orig_h * scale)))

    if scale < 1.0:
        smoothed = crop_rgba.filter(ImageFilter.GaussianBlur(radius=0.35))
        return smoothed.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)

    resized = crop_rgba.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)
    r, g, b, a = resized.split()
    rgb_merged = Image.merge("RGB", (r, g, b))
    sharpened_rgb = rgb_merged.filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=3))
    sr, sg, sb = sharpened_rgb.split()
    return Image.merge("RGBA", (sr, sg, sb, a))


def process_sheet(
    image_path: Path,
    output_root: Path,
    scale: float,
    grid_hint: Optional[Tuple[int, int]],
    padding: int,
) -> List[StickerExportResult]:
    results: List[StickerExportResult] = []
    sheet_slug = sanitize_stem(image_path.stem)
    sheet_out_dir = output_root / sheet_slug
    sheet_out_dir.mkdir(parents=True, exist_ok=True)

    try:
        with Image.open(image_path) as im:
            im_transposed = ImageOps.exif_transpose(im)
            rgba = im_transposed.convert("RGBA")
    except Exception as exc:
        results.append(
            StickerExportResult(
                source_file=image_path,
                sticker_index=0,
                output_file=sheet_out_dir,
                raw_size=(0, 0),
                final_size=(0, 0),
                scale_used=scale,
                status="ERROR",
                note=f"Failed to open image: {exc}",
            )
        )
        return results

    boxes = extract_sticker_boxes(rgba, grid_hint=grid_hint, padding=padding)
    total_in_sheet = len(boxes)
    pad_width = max(3, len(str(total_in_sheet)))

    for idx, box in enumerate(boxes, start=1):
        try:
            cropped = rgba.crop(box)
            raw_size = cropped.size
            scaled = apply_minimum_loss_scale(cropped, scale=scale)
            final_size = scaled.size
            out_name = f"{sheet_slug}_sticker_{idx:0{pad_width}d}.png"
            out_file = sheet_out_dir / out_name
            scaled.save(out_file, format="PNG", optimize=True, compress_level=6)
            results.append(
                StickerExportResult(
                    source_file=image_path,
                    sticker_index=idx,
                    output_file=out_file,
                    raw_size=raw_size,
                    final_size=final_size,
                    scale_used=scale,
                    status="OK",
                )
            )
        except Exception as exc:
            results.append(
                StickerExportResult(
                    source_file=image_path,
                    sticker_index=idx,
                    output_file=sheet_out_dir / f"{sheet_slug}_sticker_{idx:0{pad_width}d}.png",
                    raw_size=(0, 0),
                    final_size=(0, 0),
                    scale_used=scale,
                    status="ERROR",
                    note=str(exc),
                )
            )

    return results


def render_summary(summary: BatchSummary, output_dir: Path, scale: float) -> None:
    hdr("Export Summary — StickerIsle v1.3")
    if HAS_RICH and console:
        stats_table = Table(title="Batch Metrics", show_header=True, header_style="bold #00e0af")
        stats_table.add_column("Metric", style="bold white")
        stats_table.add_column("Value", style="cyan")
        stats_table.add_row("Sheets / images processed", str(summary.total_sheets))
        stats_table.add_row("Stickers detected", str(summary.total_stickers))
        stats_table.add_row("Exported successfully", str(summary.exported_count))
        stats_table.add_row("Errors", str(summary.error_count))
        stats_table.add_row("Scale factor applied", f"{scale:g}x")
        stats_table.add_row("Output directory", str(output_dir))
        console.print(stats_table)

        sample_rows = summary.results[:15]
        if sample_rows:
            detail_table = Table(title="Sticker Details (first 15)", show_header=True, header_style="bold cyan")
            detail_table.add_column("File", style="white")
            detail_table.add_column("#", justify="right")
            detail_table.add_column("Native Crop", justify="right")
            detail_table.add_column("Final Size", justify="right")
            detail_table.add_column("Scale", justify="right")
            detail_table.add_column("Status")
            for item in sample_rows:
                detail_table.add_row(
                    item.output_file.name if item.status == "OK" else item.source_file.name,
                    str(item.sticker_index),
                    f"{item.raw_size[0]}x{item.raw_size[1]}",
                    f"{item.final_size[0]}x{item.final_size[1]}",
                    f"{item.scale_used:g}x",
                    item.status if item.status == "OK" else f"{item.status}: {item.note}",
                )
            console.print(detail_table)
    else:
        print(f"Sheets processed: {summary.total_sheets}")
        print(f"Stickers exported: {summary.exported_count}/{summary.total_stickers} (Errors: {summary.error_count})")
        print(f"Scale factor: {scale:g}x")
        print(f"Output: {output_dir}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stickerisle.py",
        description="StickerIsle v1.3 — Interactive TUI sticker grid & sheet extractor with configurable scale factor.",
    )
    parser.add_argument("-i", "--input", dest="input_path", help="Input image file or directory")
    parser.add_argument("-o", "--output", dest="output_dir", help="Output directory for exported stickers")
    parser.add_argument("-s", "--scale", dest="scale", help="Numeric scale factor (e.g., 1.0, 1.5, 0.6)")
    parser.add_argument("-g", "--grid", dest="grid", default="auto", help="Explicit ColsxRows grid (e.g., 4x4) or 'auto'")
    parser.add_argument("-p", "--padding", dest="padding", type=int, default=12, help="Safety margin in px")
    parser.add_argument("-y", "--yes", dest="auto_yes", action="store_true", help="Run without extra prompts")
    return parser


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    print_banner()

    cwd = Path.cwd()
    default_in = str(cwd)
    default_out = str(cwd / "stickerisle_export")

    input_path = Path(args.input_path).expanduser().resolve() if args.input_path else ask_input_path(default_in)
    if not input_path.exists():
        err(f"Input path does not exist: {input_path}")
        return 1

    output_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir else ask_output_dir(default_out)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        err(f"Could not create output directory: {exc}")
        return 1

    if args.scale is not None:
        parsed_scale = parse_scale_factor(args.scale)
        if parsed_scale is None:
            err(f"Invalid scale factor in --scale: '{args.scale}'. Use a number > 0 and <= 16 (e.g., 1.5, 0.6).")
            return 1
        scale = parsed_scale
        info(f"Scale factor passed via CLI: {scale:g}x")
    else:
        scale = ask_scale_factor(default_scale=1.0)

    grid_hint = parse_grid_hint(args.grid)
    padding = max(0, min(200, args.padding))

    if args.input_path is None and not args.auto_yes:
        default_grid_str = args.grid if args.grid else "auto"
        grid_hint, padding = ask_grid_and_padding(default_grid=default_grid_str, default_padding=padding)

    images = collect_source_images(input_path)
    if not images:
        warn(f"No supported images found in: {input_path}")
        return 0

    hdr("5. Extracting stickers and applying scale")
    summary = BatchSummary(total_sheets=len(images))

    for img_file in images:
        info(f"Processing: {img_file.name}")
        sheet_results = process_sheet(
            image_path=img_file,
            output_root=output_dir,
            scale=scale,
            grid_hint=grid_hint,
            padding=padding,
        )
        for res in sheet_results:
            summary.total_stickers += 1
            summary.results.append(res)
            if res.status == "OK":
                summary.exported_count += 1
            else:
                summary.error_count += 1

    render_summary(summary, output_dir=output_dir, scale=scale)

    if summary.error_count > 0:
        warn("Errors occurred on one or more items during export.")
        return 1

    ok("Export completed successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
