<p align="center">
  <img src="assets/logo.svg" alt="agy-feynman-diagram logo" width="96" height="96" />
</p>

<h1 align="center">agy-feynman-diagram</h1>

<p align="center">
  <strong>Publication-grade, editable Feynman diagrams for Antigravity — powered by TikZ-Feynman &amp; LuaLaTeX</strong><br/>
  面向 Antigravity 的论文级可编辑费曼图插件：严格斜线、标准节点、光子/胶子/马约拉纳线型与浅/深色双主题适配
</p>

---

## Showcase / 效果预览

One single human-editable `.tex` source automatically compiles to **APS / PRD / JHEP monochrome (`paper`)** and **Dark Mode monochrome (`dark`)** in `.pdf`, `.svg`, and 300 DPI `.png`:

### $0\nu\beta\beta$ Light Majorana Neutrino Exchange ([`examples/0nubb_majorana.tex`](examples/0nubb_majorana.tex))

| Paper Monochrome (`paper`) | Dark Mode (`dark`) |
| :---: | :---: |
| <img src="examples/0nubb_majorana.png" alt="0nubb Majorana paper theme" width="380" /> | <img src="examples/0nubb_majorana_dark.png" alt="0nubb Majorana dark theme" width="380" /> |

### QCD 1-Loop Quark–Gluon Vertex Correction ([`examples/qcd_vertex.tex`](examples/qcd_vertex.tex))

| Paper Monochrome (`paper`) | Dark Mode (`dark`) |
| :---: | :---: |
| <img src="examples/qcd_vertex.png" alt="QCD vertex paper theme" width="380" /> | <img src="examples/qcd_vertex_dark.png" alt="QCD vertex dark theme" width="380" /> |

---

## Features / 核心特性

- **Zero ASCII / Plain-Text Substitutes & Silent Pure-SVG Drop-In Mode (`--chat`)**: Ships a lightweight global rule (`rules/AGENTS.md`) so whenever an explanation, physics derivation, note, or manuscript needs a Feynman diagram, the agent runs single-pass `lualatex --output-format=dvi` + `dvisvgm` to emit **only** a transparent-background vector `.svg` (no `.pdf`/`.png` clutter) and embeds it directly in place without extra boilerplate or wasted tokens.
- **Strict Explicit-Coordinate Geometry**: Enforces explicit coordinates & symmetric angles (`30°/45°/60°`) rather than unpredictable spring auto-layouts, guaranteeing crisp slanted legs, uniform photon/W/Z sine waves, and uncrushed gluon coils.
- **Complete Physics Vocabulary**: Built-in support for `fermion`, `anti fermion`, `majorana`, `photon` / `boson` / `charged boson`, `gluon`, `scalar` / `charged scalar`, `ghost`, double hadron/nucleon lines (`feyn double`), solid/open/square vertices, sharp Majorana mass-insertion crosses (`masscross` `×`), counterterms (`crossed dot` `⊗`), effective-operator blobs (`blob` / `shaded blob`), non-planar line bridges (`feyn overpass`), and subtle momentum arrows.
- **Live Light/Dark Adaptive Single-File SVG (`--theme adaptive` / `--chat`)**: Embeds CSS `@media (prefers-color-scheme: dark)` directly inside the transparent vector `.svg` (horizontally centered inside a `380pt` canvas so it never stretches to full chat width). Even on devices that auto-switch between daytime light mode and nighttime dark mode, previously rendered diagrams switch cleanly in real time — and fall back to pure APS/PRD black in Inkscape/Illustrator/LaTeX. Static `--theme auto|paper|dark|both` exports remain available for `.pdf` / `.png` manuscripts.
- **Cross-Platform Auto-Discovery (`Windows` / `macOS` / `Linux`)**: Automatically locates `lualatex`, `kpsewhich`, PNG exporters (`pdftoppm` → `pdftocairo` → `gs` → `magick` → `PyMuPDF`), and SVG exporters (`dvisvgm --pdf` → `lualatex --output-format=dvi` + `dvisvgm` → `pdf2svg` → `pdftocairo`) even when TeX Live / MacTeX / MiKTeX / TinyTeX is **not** on `PATH`.
- **Mandatory Visual Self-Check**: The skill instructs the agent to inspect rendered 300 DPI PNGs for label collisions, arrow directions, wave/coil quality, and dark-mode contrast before delivering.

---

## Installation / 安装方式

### 1. Prerequisites (TeX Toolchain)

You need Python 3.10+ and a LaTeX distribution with `lualatex`, `tikz-feynman`, and `standalone`:

- **Windows**: [TeX Live](https://tug.org/texlive/) (recommended, bundles `lualatex`, `pdftoppm`, and `dvisvgm`) or MiKTeX
- **macOS**:
  ```bash
  brew install --cask mactex-no-gui
  # Optional for fastest PNG export (Ghostscript bundled with MacTeX also works out of the box):
  brew install poppler
  ```
- **Linux (Debian/Ubuntu)**:
  ```bash
  sudo apt install texlive-luatex texlive-pictures texlive-latex-extra poppler-utils
  ```

### 2. Install as an Antigravity Global Plugin

Clone directly into your Antigravity plugins directory (`~/.gemini/config/plugins/`):

**macOS / Linux:**
```bash
git clone https://github.com/hanselhan23/agy-feynman-diagram.git ~/.gemini/config/plugins/feynman-diagram
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/hanselhan23/agy-feynman-diagram.git "$env:USERPROFILE\.gemini\config\plugins\feynman-diagram"
```

Verify your environment with the built-in `--doctor` check:

```bash
python ~/.gemini/config/plugins/feynman-diagram/skills/feynman-diagram/scripts/render_feynman.py --doctor
```

> If your TeX installation lives in a non-standard directory, set `FEYNMAN_TEX_BIN=/path/to/tex/bin` or pass `--tex-bin /path/to/tex/bin`.

---

## CLI Usage / 命令行直接调用

You can also run the bundled compiler script standalone outside Antigravity:

```bash
# Check auto-discovered TeX, SVG, PNG backends and OS light/dark theme
python skills/feynman-diagram/scripts/render_feynman.py --doctor

# Fast live light/dark adaptive pure-SVG drop-in mode for chat (transparent, centered 380pt canvas; no PDF/PNG written)
python skills/feynman-diagram/scripts/render_feynman.py examples/0nubb_majorana.tex --chat

# Explicit tightly-cropped pure-SVG export for a chosen theme (adaptive / paper / dark)
python skills/feynman-diagram/scripts/render_feynman.py examples/qcd_vertex.tex --svg-only --theme paper

# Compile editable .tex to both paper & dark themes (.pdf, .svg, 300 DPI .png)
python skills/feynman-diagram/scripts/render_feynman.py examples/0nubb_majorana.tex --theme both

# Compile paper-only PDF/SVG/PNG for LaTeX manuscript \includegraphics
python skills/feynman-diagram/scripts/render_feynman.py examples/qcd_vertex.tex --theme paper --out-dir ./figs

# Export transparent dark-mode vector PDF/SVG for dark slides (Beamer / Keynote / Reveal.js)
python skills/feynman-diagram/scripts/render_feynman.py examples/0nubb_majorana.tex --theme dark --bg transparent

# Wrap a raw \begin{tikzpicture}...\end{tikzpicture} snippet into a standalone editable .tex
python skills/feynman-diagram/scripts/render_feynman.py my_snippet.tex --emit-standalone --theme both
```

---

## Repository Layout / 目录结构

```text
agy-feynman-diagram/
├── plugin.json                                     # Antigravity plugin manifest
├── LICENSE                                         # MIT License (with Anthropic Exclusion)
├── README.md
├── assets/
│   └── logo.svg                                    # Dual-theme plugin icon
├── rules/
│   └── AGENTS.md                                   # Always-on routing policy (no ASCII Feynman diagrams)
├── examples/
│   ├── 0nubb_majorana.tex                          # Editable 0νββ Majorana exchange source
│   ├── 0nubb_majorana.png / _dark.png              # Rendered light & dark previews
│   ├── qcd_vertex.tex                              # Editable QCD 1-loop quark-gluon vertex source
│   └── qcd_vertex.png / _dark.png                  # Rendered light & dark previews
└── skills/
    └── feynman-diagram/
        ├── SKILL.md                                # Agent workflow & visual QA protocol
        ├── scripts/render_feynman.py               # Cross-platform compiler & --doctor CLI
        ├── templates/standalone_wrapper.tex        # Dual-theme publication preamble
        └── references/
            ├── conventions.md                      # Line-type, node, angle, overpass & theme specs
            └── templates.md                        # 6 verified explicit-coordinate physics templates
```

---

## License

Released under the [MIT License (with Anthropic Exclusion)](LICENSE).
