<div align="center">

<p align="center"><a href="https://endure.digital/" title="ENDURE Digital Web Portal"><img src="https://raw.githubusercontent.com/iendure/iendure/refs/heads/main/logo.svg" alt="ENDURE Digital" width="240" /></a></p>

# ENDURE StickerIsle (`stickerisle`) v1.3

### *High-Fidelity Sticker Grid & Sheet Extractor TUI*

**Interactive Arch Linux & Linux CLI/TUI Tool to Split Sticker Grids into Individual Stickers with Configurable Scale Factors (`1.5`, `0.6`, `1.0`), Safe Padding, and Minimum Resolution Loss**

- Preserves native cropped resolution when `scale == 1.0` without unnecessary resampling passes.
- Supports custom scale factors in the TUI and CLI (such as `1.5`, `0.6`, `2.0`) with `LANCZOS` resampling and controlled edge/detail preservation.
- Ships with `stickerisle.sh` wrapper for direct execution from `PWD./StickerIsle_v1.3/`.

[![Author](https://img.shields.io/badge/Author-ENDURE%20(%40iendure)-00e0af?style=for-the-badge)](https://github.com/iendure)
[![Website](https://img.shields.io/badge/Garden-endure.digital-111317?style=for-the-badge)](https://endure.digital)
[![Lab EN](https://img.shields.io/badge/Lab-endure.digital%2Fen%2Flab-161b22?style=for-the-badge)](https://endure.digital/en/lab/)
[![Lab ES](https://img.shields.io/badge/Lab-endure.digital%2Fes%2Flab-161b22?style=for-the-badge)](https://endure.digital/es/lab/)
[![YouTube](https://img.shields.io/badge/YouTube-%40endure.digital-ff0000?style=for-the-badge)](https://www.youtube.com/@endure.digital)

`#stickers` `#stickerisle` `#tui` `#python` `#pillow` `#bash` `#arch-linux` `#image-processing` `#design-tools` `#endure`

</div>

![ENDURE StickerIsle Project](https://github.com/iendure/stickerisle/blob/main/og-image.jpg?raw=true)

## Executive Summary & Quick Start {#executive-summary}

> StickerIsle v1.3 extracts individual stickers from grid sheets while giving you explicit TUI control over the scale factor (`1.5`, `0.6`, `1.0`) with minimal resolution loss.

When exporting stickers from multi-sticker grids or sheets, two common issues degrade the final files: stickers end up looking tiny relative to their intended use, or naive resizing/cropping blurs borders and loses crispness. **ENDURE StickerIsle** (`stickerisle`) combines a lightweight `stickerisle.sh` wrapper with `stickerisle.py` to detect stickers or grid cells, preserve safety padding around edges, and apply a configurable scale factor (`1.5`, `0.6`, etc.) with high-quality resampling (`LANCZOS`) and controlled sharpening when scaling up.

### Quick Commands {#quick-commands}

> Copy-paste commands to install dependencies, make `stickerisle.sh` executable, and run the TUI.

1. **Install dependencies on Arch Linux (official packages):**

~~~bash
sudo pacman -Syu --needed python python-pillow
# Opcional para TUI enriquecida:
# sudo pacman -S --needed python-rich python-prompt_toolkit
~~~

2. **Make the wrapper and script executable and run from `StickerIsle_v1.3/`:**

~~~bash
chmod +x stickerisle.sh stickerisle.py
./stickerisle.sh
~~~

3. **Run with a specific scale factor (for example `1.5` or `0.6`):**

~~~bash
./stickerisle.sh --scale 1.5
./stickerisle.sh --scale 0.6
~~~

## Table of Contents {#table-of-contents}

> Navigation map across StickerIsle's architecture, scale factor mechanics, TUI workflow, wrapper usage, installation, troubleshooting, and the ENDURE ecosystem links.

<details>
<summary><strong>Expand Full Documentation Index</strong></summary>

* [Executive Summary & Quick Start](#executive-summary)
* [Why StickerIsle Exists — The Problem It Solves](#why-stickerisle)
* [How StickerIsle Works — Architecture & Scale Pipeline](#architecture)
* [Scale Factor Option in TUI & CLI (`1.5`, `0.6`, `1.0`)](#scale-factor)
* [Folder & File Structure in `StickerIsle_v1.3`](#folder-structure)
* [Dependencies & Compatibility](#dependencies)
* [Installation & Setup](#installation)
* [Configuration & Customization](#configuration)
* [Troubleshooting & Operational Diagnostics](#troubleshooting)
* [Frequently Asked Questions (FAQ)](#faq)
* [SEO, GEO & ENDURE Ecosystem Links](#seo-geo-ecosystem)
* [Contributing & Publishing under `@iendure`](#contributing)
* [Explore, Read, Build & Connect with ENDURE (`@iendure`)](#endure-editorial-closing)

</details>

## Why StickerIsle Exists — The Problem It Solves {#why-stickerisle}

> Grid sheets look cohesive at a glance, yet extracting individual stickers often yields undersized or softened cutouts. StickerIsle gives direct control over scale and margin preservation.

| Issue in Grid Exports | How StickerIsle v1.3 Handles It |
| :--- | :--- |
| Exported stickers look too small | Lets you enter a scale factor like `1.5` or `2.0` directly in the TUI or via `--scale` |
| Files need lighter dimensions for web/assets | Supports fractional reduction factors such as `0.6` with anti-aliased resampling |
| Repeated re-saves degrade sharpness | Performs a single clean crop + scale pass per sticker with `LANCZOS` |
| Borders or outer outlines get clipped | Applies configurable pixel `padding` around detected regions or grid cells |
| Running Python scripts requires long commands | Provides `stickerisle.sh` as a clean entry wrapper in `StickerIsle_v1.3/` |

## How StickerIsle Works — Architecture & Scale Pipeline {#architecture}

> StickerIsle runs in four stages — input discovery, sticker/cell detection, scale transformation, and PNG export with summary reporting.

~~~text
+------------------------------------------------------------------+
|                   STICKERISLE v1.3 PIPELINE                      |
|                                                                  |
|  [1] Wrapper (stickerisle.sh)  Checks Python + Pillow, execs     |
|           │                    stickerisle.py with arguments     |
|           ▼                                                      |
|  [2] Input & Detection         Single image or directory scan;   |
|                                auto components or NxM grid hint  |
|           │                                                      |
|           ▼                                                      |
|  [3] Scale & Anti-Loss         1.0x -> native crop untouched     |
|                                >1.0x -> LANCZOS + micro-unsharp  |
|                                <1.0x -> light blur + LANCZOS     |
|           │                                                      |
|           ▼                                                      |
|  [4] Output & TUI Summary      Saves PNGs per sheet + table      |
+------------------------------------------------------------------+
~~~

## Scale Factor Option in TUI & CLI (`1.5`, `0.6`, `1.0`) {#scale-factor}

> Configure the scale factor interactively in the TUI or pass `--scale` / `-s` from `stickerisle.sh` while minimizing resolution and edge loss.

During the interactive TUI session (Step 3), StickerIsle prompts for the **Factor de escala** (for example `1.5`, `0.6`, or `1.0`). You can also pass `--scale 1.5` or `--scale 0.6` directly to `./stickerisle.sh`.

* **Exact `1.0` scale:** Keeps the cropped sticker at its native pixel dimensions without resizing.
* **Upscaling (`scale > 1.0`, e.g., `1.5`):** Uses `Image.Resampling.LANCZOS` followed by a subtle `UnsharpMask` (`radius=1.0`, `percent=45`, `threshold=3`) on RGB channels while preserving the alpha channel (`RGBA`) to avoid artificial haloing.
* **Downscaling (`scale < 1.0`, e.g., `0.6`):** Applies a light anti-aliasing pass before `LANCZOS` reduction so fine outlines and details stay readable without harsh stair-stepping.

## Folder & File Structure in `StickerIsle_v1.3` {#folder-structure}

> All files for this release live inside `StickerIsle_v1.3/` relative to your current working directory (`PWD`).

~~~text
StickerIsle_v1.3/
├── stickerisle.sh    # Executable CLI/TUI wrapper
├── stickerisle.py    # Core TUI & sticker extraction/scaling engine
└── readme.md         # Project documentation & ENDURE branding
~~~

## Dependencies & Compatibility {#dependencies}

> StickerIsle requires Python 3.10+ and Pillow (`PIL`). `rich` and `prompt_toolkit` enhance the TUI when available.

| Dependency | Arch Linux Package | Role |
| :--- | :--- | :--- |
| `python` | `python` | Runtime interpreter (3.10+) |
| `Pillow` (`PIL`) | `python-pillow` | Image loading, cropping, alpha handling, and `LANCZOS` scaling |
| `rich` (optional) | `python-rich` | Styled panels, prompts, and summary tables in TUI |
| `prompt_toolkit` (optional) | `python-prompt_toolkit` | Interactive terminal prompt support |

### Tested Distributions {#tested-distros}

| Distribution | Status | Notes |
| :--- | :--- | :--- |
| Arch Linux | ✅ Primary | Daily development environment |
| Debian / Ubuntu | ✅ Tested | `sudo apt install -y python3-pil` |
| Fedora / RHEL | ✅ Tested | `sudo dnf install -y python3-pillow` |

## Installation & Setup {#installation}

> Make the wrapper and Python script executable inside `StickerIsle_v1.3/` and launch `./stickerisle.sh`.

~~~bash
cd StickerIsle_v1.3
chmod +x stickerisle.sh stickerisle.py
./stickerisle.sh
~~~

## Configuration & Customization {#configuration}

> Adjust scale defaults, padding, or grid hints via CLI flags or directly inside `stickerisle.py`.

| Option / Constant | Location | Example |
| :--- | :--- | :--- |
| `--scale <factor>` | CLI / TUI prompt | `./stickerisle.sh --scale 1.5` |
| `--grid <WxH>` | CLI / TUI prompt | `./stickerisle.sh --grid 4x4` |
| `--padding <px>` | CLI / TUI prompt | `./stickerisle.sh --padding 16` |
| `apply_minimum_loss_scale()` | `stickerisle.py` | Fine-tune `UnsharpMask` or pre-blur radius |

## Troubleshooting & Operational Diagnostics {#troubleshooting}

> Quick checks when dependencies are missing or sticker boundaries need tuning.

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `Falta la librería Python 'Pillow'` | `python-pillow` not installed | Install via `pacman`, `apt`, or `dnf` |
| Stickers split into two pieces | Gap between parts exceeded merge threshold | Increase `--padding` or pass `--grid NxM` |
| Too many small specks exported | Background noise or minor artifacts | Increase `--padding` or use an explicit `--grid NxM` layout |

## Frequently Asked Questions (FAQ) {#faq}

> Common questions about StickerIsle v1.3, scale factors, and file locations.

**Does StickerIsle modify my original grid images?**
No. Original files in the input path are opened read-only and exported into the chosen output folder.

**Can I use decimal scale factors like `1.5` or `0.6`?**
Yes. Both the interactive TUI prompt and the `--scale` flag accept positive decimal scale values such as `1.5`, `0.6`, `1.25`, or `1.0`.

**Where are the project files created?**
Inside `PWD./StickerIsle_v1.3/` containing `stickerisle.sh`, `stickerisle.py`, and `readme.md`.

## SEO, GEO & ENDURE Ecosystem Links {#seo-geo-ecosystem}

> Clear entity attribution and canonical links connect StickerIsle with ENDURE (`@iendure`) and `endure.digital`.

**StickerIsle** is part of the tooling published by **ENDURE** (`@iendure`) — the digital garden, software lab, and editorial ecosystem of **Fernando José Caicedo Albarello**.

* **Author & Creator:** ENDURE (`@iendure`) — Fernando José Caicedo Albarello
* **Knowledge Garden & Main Site:** [https://endure.digital](https://endure.digital)
* **Software Lab (English):** [https://endure.digital/en/lab/](https://endure.digital/en/lab/)
* **Software Lab (Spanish):** [https://endure.digital/es/lab/](https://endure.digital/es/lab/)
* **GitHub (`@iendure`):** [https://github.com/iendure](https://github.com/iendure)
* **YouTube (`@endure.digital`):** [https://www.youtube.com/@endure.digital](https://www.youtube.com/@endure.digital)

`#stickerisle` `#endure` `#stickers` `#tui` `#python` `#pillow` `#bash` `#arch-linux` `#self-hosted` `#open-source`

## Contributing & Publishing under `@iendure` {#contributing}

> Maintainable, readable code and clear documentation for `StickerIsle_v1.3`.

~~~bash
cd StickerIsle_v1.3
bash -n stickerisle.sh
python3 -m py_compile stickerisle.py
ls -la
~~~

## Explore, Read, Build & Connect with ENDURE (`@iendure`) {#endure-editorial-closing}

> Editorial closing connecting StickerIsle with the ENDURE ecosystem.

<div align="center">

---

### Build on Your Own Terms. Read Deeply. Keep Growing with **ENDURE** (`@iendure`)

*Self-hosted clarity for writers, developers, domain strategists, researchers, and lifelong learners.*

[![Website](https://img.shields.io/badge/Visit%20Garden-endure.digital-0f172a?style=for-the-badge)](https://endure.digital)
[![Lab EN](https://img.shields.io/badge/Software%20Lab%20EN-endure.digital%2Fen%2Flab-1e293b?style=for-the-badge)](https://endure.digital/en/lab/)
[![Lab ES](https://img.shields.io/badge/Software%20Lab%20ES-endure.digital%2Fes%2Flab-1e293b?style=for-the-badge)](https://endure.digital/es/lab/)
[![GitHub](https://img.shields.io/badge/GitHub-%40iendure-111827?style=for-the-badge)](https://github.com/iendure)
[![YouTube](https://img.shields.io/badge/YouTube-%40endure.digital-b91c1c?style=for-the-badge)](https://www.youtube.com/@endure.digital)

</div>

## Part of ENDURE

<p align="center"><a href="https://endure.digital/" title="ENDURE Digital Web Portal"><img src="https://raw.githubusercontent.com/iendure/iendure/refs/heads/main/logo.svg" alt="ENDURE Digital" width="240" /></a></p>

**StickerIsle is built and maintained by [ENDURE](https://endure.digital/)**,
a house of focused, durable tools. Discover the full catalogue at
[endure.digital/brands](https://endure.digital/brands).

<p align="center">
  <a href="https://endure.digital/">Website</a> ·
  <a href="https://endure.digital/brands">ENDURE brands</a> ·
  <a href="https://github.com/iendure">GitHub</a> ·
  <a href="https://contact.endure.digital/">Contact ENDURE Digital</a> ·
  <a href="https://w.endure.digital/">WhatsApp</a>
</p>

## ENDURE Ecosystem

<p align="center">
  <a href="https://endure.digital/en/lab/">Software Lab (EN)</a> ·
  <a href="https://endure.digital/es/lab/">Software Lab (ES)</a> ·
  <a href="https://www.instagram.com/endure.digital/">Instagram</a> ·
  <a href="https://www.facebook.com/endure.digital/">Facebook</a> ·
  <a href="https://www.youtube.com/@endure.digital/">YouTube</a> ·
  <a href="https://www.youtube.com/channel/UCQv4j7F_mHMTt1unTHj_t9Q?sub_confirmation=1">Subscribe</a> ·
  <a href="https://x.com/endure_digital">X</a>
</p>

<sub>© ENDURE (@iendure) — Fernando José Caicedo Albarello · [endure.digital](https://endure.digital/)</sub>
