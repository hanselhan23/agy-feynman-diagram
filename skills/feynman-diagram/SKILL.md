---
name: feynman-diagram
description: >-
  Generate editable, publication-grade Feynman diagrams via TikZ-Feynman and LuaLaTeX
  (APS/PRD/JHEP monochrome style with automatic OS light/dark adaptation), outputting
  transparent vector .svg by default for chat (and optional .pdf/.png for manuscripts).
  Use whenever a user asks to draw a Feynman diagram or whenever an explanation, physics
  derivation, note, or manuscript needs a Feynman diagram instead of plain-text/ASCII art.
---

# Feynman Diagram Skill (`TikZ-Feynman` + `LuaLaTeX`)

Produce publication-standard, human-editable Feynman diagrams with exact slanted leg geometry, clean vertices, standard particle propagators (fermion, anti-fermion, Majorana + `×` mass insertion, photon/W/Z, gluon, scalar, ghost, double line), and automatic **OS light/dark** transparent-SVG rendering.

## Core Principles

1. **Never use ASCII/Unicode art for Feynman diagrams** unless the user explicitly demands plain text.
2. **Always use explicit coordinates** (`\vertex (v1) at (x,y);` or polar `(angle:r)`). Never rely on `spring layout` / `layered layout` auto-placement.
3. **One editable `.tex` source drives both themes**: start from [templates/standalone_wrapper.tex](./templates/standalone_wrapper.tex). Never hardcode `black` or `white` inside the diagram body — use semantic tokens (`feynfg`, `feynbg`, `feynblobfill`, `feynmuted`).
4. **Pure SVG in chat (`--chat`)**: compile directly to a single transparent-background `.svg` matching the OS light/dark theme (no `.pdf` or `.png` clutter).
5. **Silent drop-in chat output**: replace the would-be plain-text diagram in place with ONLY the embedded `.svg` image — zero extra boilerplate, no file-list dump, no compilation recap, no theme-toggle instructions unless explicitly requested.

## Step-by-Step Workflow

### Step 1: Plan the Physics & Geometry Carefully

Because pure-SVG chat mode skips PNG pixel inspection for maximum speed, double-check geometry before compiling:
- **Time axis**: Left-to-right (initial state left, final state right) unless requested otherwise.
- **Exact fermion-flow arrows**: particles along time; antiparticles against time (`anti fermion`); Majorana propagators with opposing arrows meeting at an explicit `masscross` (`×`) vertex.
- **Symmetric slanted legs**: clean angles (`±30°`, `±35°`, `±45°`, `±60°`), matching lengths (`1.5–1.8 cm`).
- **Minimum propagator lengths**: `photon`/`boson` `>= 1.6 cm`; `gluon` `>= 1.8 cm`; `fermion`/`scalar`/`ghost` `>= 1.4 cm`.
- **Label hygiene**: never place `edge label` and `momentum` on the same side; always place custom `\node[right=5pt of m]` annotations **after `\end{feynman}`** (inside `\begin{tikzpicture}`) so `tikz-feynman` does not override TikZ positioning keys.
- **Crossing lines**: mark the foreground crossing edge with `feyn overpass`.

See [references/conventions.md](./references/conventions.md) and [references/templates.md](./references/templates.md) for full line/node tables and verified templates.

### Step 2: Author an Editable `.tex` File

- Ad-hoc chat explanation: save to `<Artifact Directory Path>/feynman/<name>.tex` (or `<name>_snippet.tex` with `--emit-standalone`).
- Project paper/note: save to the project's figure directory (e.g. `figures/<name>.tex`).

### Step 3: Compile (`render_feynman.py`)

Run [scripts/render_feynman.py](./scripts/render_feynman.py) (auto-discovers `lualatex`, `dvisvgm`, and optional PNG tools across Windows/macOS/Linux even outside `PATH`):

- **Default in-chat mode (fast single-pass live light/dark adaptive transparent SVG)**:
  ```bash
  python "<skill_dir>/scripts/render_feynman.py" "<path/to/diagram.tex>" --chat --emit-standalone
  ```
  `--chat` implies `--theme adaptive --svg-only --bg transparent --canvas-width 380 --quiet`: runs single-pass `lualatex --output-format=dvi` + `dvisvgm`, centers the diagram inside a comfortable `380pt` transparent canvas (`--canvas-width` / `FEYNMAN_CHAT_WIDTH`), embeds CSS `@media (prefers-color-scheme: dark)` so the exact same `.svg` dynamically stays readable across daytime light mode and nighttime dark mode (and falls back to pure black in Inkscape/Illustrator), writes **only** `<name>.svg` (plus `.tex`), and prints 2 minimal lines.

- **Explicit manuscript / multi-format export mode** (only when the user asks for `.pdf`, `.png`, static light/dark themes, or solid dark cards):
  ```bash
  python "<skill_dir>/scripts/render_feynman.py" "<path/to/diagram.tex>" --theme both --dpi 300
  ```
  Flags: `--doctor`, `--svg-only`, `--theme adaptive|auto|paper|dark|both`, `--bg auto|solid|transparent`, `--canvas-width <pt>`, `--tex-bin <path>`, `--cjk`, `--quiet`.
  When PNG is generated (e.g. complex manuscript figures), inspect the `.png` via `read_file` before delivering.

### Step 4: Deliver (Token-Minimal by Default)

- **Default (in-chat diagram replacing ASCII art)**: embed ONLY the rendered `.svg` image in place (`![<concise physics caption>](file:///.../<name>.svg)`). Do **not** add extra paragraphs, compilation notes, file inventories, or Overleaf/theme tutorials.
- **Explicit export / source request**: provide clickable `file:///` links to the requested `.tex` / `.svg` / `.pdf` / `.png` files concisely.
