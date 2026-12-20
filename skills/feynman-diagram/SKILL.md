---
name: feynman-diagram
description: >-
  Generate editable, publication-grade Feynman diagrams via TikZ-Feynman and LuaLaTeX
  (APS/PRD/JHEP monochrome style with automatic OS light/dark adaptation), outputting
  .tex, .pdf, .svg, and 300 DPI .png with mandatory visual verification. Use whenever a
  user asks to draw a Feynman diagram or whenever an explanation, physics derivation, note,
  or manuscript needs a Feynman diagram instead of plain-text/ASCII art.
---

# Feynman Diagram Skill (`TikZ-Feynman` + `LuaLaTeX`)

Produce publication-standard, human-editable Feynman diagrams with exact slanted leg geometry, clean vertices, standard particle propagators (fermion, anti-fermion, Majorana + `×` mass insertion, photon/W/Z, gluon, scalar, ghost, double line), and automatic **OS light/dark** monochrome adaptation.

## Core Principles

1. **Never use ASCII/Unicode art for Feynman diagrams** unless the user explicitly demands plain text.
2. **Always use explicit coordinates** (`\vertex (v1) at (x,y);` or polar `(angle:r)`). Never rely on `spring layout` / `layered layout` auto-placement.
3. **One editable `.tex` source drives both themes**: start from [templates/standalone_wrapper.tex](./templates/standalone_wrapper.tex). Never hardcode `black` or `white` inside the diagram body — use semantic tokens (`feynfg`, `feynbg`, `feynblobfill`, `feynmuted`).
4. **Always inspect the rendered `.png` via `read_file` before delivering**.
5. **Minimal drop-in chat output**: when illustrating a normal conversation/derivation, replace the would-be plain-text diagram in place with ONLY the rendered diagram image — zero extra boilerplate, no file-list dump, no compilation recap, no theme-toggle instructions unless explicitly requested.

## Step-by-Step Workflow

### Step 1: Plan the Physics & Geometry

- **Time axis**: Left-to-right (initial state left, final state right) unless requested otherwise.
- **Exact fermion-flow arrows**: particles along time; antiparticles against time (`anti fermion`); Majorana propagators with opposing arrows meeting at an explicit `masscross` (`×`) vertex.
- **Symmetric slanted legs**: clean angles (`±30°`, `±35°`, `±45°`, `±60°`), matching lengths (`1.5–1.8 cm`).
- **Minimum propagator lengths**: `photon`/`boson` `>= 1.6 cm`; `gluon` `>= 1.8 cm`; `fermion`/`scalar`/`ghost` `>= 1.4 cm`.
- **Annotation placement gotcha**: place custom `\node[right=5pt of m]` annotations **after `\end{feynman}`** (inside `\begin{tikzpicture}`) so `tikz-feynman` does not override TikZ positioning keys.

See [references/conventions.md](./references/conventions.md) and [references/templates.md](./references/templates.md) for full line/node tables and verified templates.

### Step 2: Author an Editable `.tex` File

- Ad-hoc chat explanation: save to `<Artifact Directory Path>/feynman/<name>.tex` (or `<name>_snippet.tex` with `--emit-standalone`).
- Project paper/note: save to the project's figure directory (e.g. `figures/<name>.tex`).

### Step 3: Compile & Export (`render_feynman.py`)

Run [scripts/render_feynman.py](./scripts/render_feynman.py) (auto-discovers `lualatex`, PNG, and SVG tools across Windows/macOS/Linux even outside `PATH`):

- **Default in-chat drop-in mode (fast, OS theme auto-detected, minimal stdout)**:
  ```bash
  python "<skill_dir>/scripts/render_feynman.py" "<path/to/diagram.tex>" --chat --emit-standalone
  ```
  `--chat` automatically detects the current OS light/dark mode (`Windows AppsUseLightTheme`, `macOS AppleInterfaceStyle`, `Linux gsettings/KDE`, overridable via `FEYNMAN_THEME`), compiles only that single theme, skips SVG for speed, and prints only the PNG & TeX paths.

- **Explicit export mode** (only when the user asks for paper PDF/SVG, both themes, or transparent dark slides):
  ```bash
  python "<skill_dir>/scripts/render_feynman.py" "<path/to/diagram.tex>" --theme both --dpi 300
  ```
  Flags: `--doctor` (environment check), `--theme auto|paper|dark|both`, `--bg auto|transparent`, `--tex-bin <path>`, `--cjk`, `--quiet`.

### Step 4: Mandatory Visual Self-Check

Open the rendered `.png` with `read_file` and check:
1. Symmetric slanted legs and clean vertex junctions.
2. Uniform photon/W/Z waves, uncrushed gluon coils, physically correct fermion/Majorana arrows.
3. No label collisions with lines, arrows, `×`, or borders; non-planar crossings use `feyn overpass`.
4. High contrast in the active theme.

Fix coordinates in `.tex` and recompile if anything overlaps or looks cramped.

### Step 5: Deliver (Token-Minimal by Default)

- **Default (in-chat diagram replacing ASCII art)**: embed ONLY the rendered image in place (`![<concise physics caption>](file:///...)`). Do **not** add extra paragraphs, compilation notes, `.tex`/`.pdf`/`.svg` inventories, or Overleaf/theme tutorials.
- **Explicit export / source request**: provide clickable `file:///` links to the requested `.tex` / `.pdf` / `.svg` / `.png` files concisely.
