---
name: feynman-diagram
description: >-
  Generate editable, publication-grade Feynman diagrams via TikZ-Feynman and LuaLaTeX
  (APS/PRD/JHEP monochrome style with dark-mode adaptation), outputting .tex, .pdf, .svg,
  and 300 DPI .png with mandatory visual verification. Use whenever a user asks to draw a
  Feynman diagram or whenever an explanation, physics derivation, note, or manuscript needs
  a Feynman diagram instead of plain-text/ASCII art.
---

# Feynman Diagram Skill (`TikZ-Feynman` + `LuaLaTeX`)

Produce publication-standard, human-editable Feynman diagrams with exact slanted leg geometry, clean vertices, standard particle propagators (fermion, anti-fermion, Majorana + `×` mass insertion, photon/W/Z, gluon, scalar, ghost, double line), and dual **paper (monochrome light)** + **dark-mode** rendering.

## Core Principles

1. **Never use ASCII/Unicode art for Feynman diagrams** unless the user explicitly demands plain text.
2. **Always use explicit coordinates** (`\vertex (v1) at (x,y);` or polar `(angle:r)`). Never rely on `spring layout` / `layered layout` auto-placement, which produces asymmetric leg angles, kinked propagators, and overlapping labels.
3. **One editable `.tex` source drives both themes**: start from [templates/standalone_wrapper.tex](./templates/standalone_wrapper.tex). Never hardcode `black` or `white` inside the diagram body — use the semantic colors (`feynfg`, `feynbg`, `feynblobfill`, `feynmuted`) and built-in styles so `--theme paper`, `--theme dark`, and `--theme both` work identically from the same `.tex`.
4. **Always inspect the rendered `.png` via `read_file` before delivering**. Never hand back an unverified diagram.

## Step-by-Step Workflow

### Step 1: Plan the Physics & Geometry First

Before writing TeX, verify:
- **Time axis convention**: Left-to-right (default in PRD/JHEP/RMP; initial state on the left, final state on the right) unless the user requests bottom-to-top.
- **Exact fermion-flow arrows**:
  - Particles (`e^-`, `q`, `\nu`): arrow **along** time (left → right).
  - Antiparticles (`e^+`, `\bar{q}`, `\bar{\nu}`): arrow **against** time (right → left), using `anti fermion` from incoming to vertex, or `fermion` in the reverse direction.
  - Majorana fermions (e.g., $0\nu\beta\beta$ $\nu_M$): opposing arrows meeting at or diverging from a central `masscross` (`×`) vertex!
- **Symmetric slanted legs**: Use clean angles (`±30°`, `±35°`, `±45°`, `±60°`) and matching leg lengths (`1.5–1.8 cm`).
- **Minimum propagator lengths**:
  - `photon` / `boson` / `charged boson`: `>= 1.6 cm` (so sine waves show clean full periods).
  - `gluon`: `>= 1.8 cm` (so curly loops never crush into dark blobs).
  - `fermion` / `scalar` / `ghost`: `>= 1.4 cm`.

Consult [references/conventions.md](./references/conventions.md) for the exact line/node style table and [references/templates.md](./references/templates.md) for verified starting geometries.

### Step 2: Author a Self-Contained Editable `.tex` File

Choose the output directory:
- If working inside a user project/paper/note, write to a sensible figure folder (e.g. `figures/<name>.tex` or the user-specified path).
- If answering an ad-hoc chat physics question, write to `<Artifact Directory Path>/feynman/<name>.tex` (never clutter the workspace root with ad-hoc diagrams unless requested).

Build the `.tex` file using the preamble from [templates/standalone_wrapper.tex](./templates/standalone_wrapper.tex) (or write a pure `\begin{tikzpicture}...\end{tikzpicture}` snippet and pass `--emit-standalone` to `render_feynman.py`). Keep the `% === DIAGRAM BODY START ===` / `% === DIAGRAM BODY END ===` markers intact so the user can copy-paste or `\input` the diagram directly into a manuscript.

### Step 3: Compile & Export (`render_feynman.py`)

Run the bundled compiler script [scripts/render_feynman.py](./scripts/render_feynman.py) (resolve its path relative to this `SKILL.md` file; it automatically discovers `lualatex`, `pdftoppm`/`pdftocairo`/`gs`/`magick`/`PyMuPDF`, and `dvisvgm`/`pdf2svg` across Windows, macOS, and Linux even when TeX Live / MacTeX / MiKTeX / TinyTeX is not on `PATH`):

```bash
python "<skill_dir>/scripts/render_feynman.py" "<path/to/diagram.tex>" --theme both --dpi 300
```

Useful flags:
- `--doctor` → check auto-discovered `lualatex`, `tikz-feynman.sty`, `standalone.cls`, and PNG/SVG backends (prints OS-specific install hints if anything is missing).
- `--tex-bin <path>` (or env `FEYNMAN_TEX_BIN`) → override TeX binary location on custom setups.
- `--theme paper` → produces `<name>.pdf`, `<name>.svg`, `<name>.png` (publication black-on-white; transparent PDF/SVG for `\includegraphics`).
- `--theme dark` → produces `<name>_dark.pdf`, `<name>_dark.svg`, `<name>_dark.png` (monochrome `#E6EDF3` ink on `#0D1117` canvas).
- `--theme both` (recommended default) → produces both sets from the exact same `.tex`.
- `--bg transparent` → makes dark-mode PDF/SVG transparent (ideal for custom dark slides/Beamer/Keynote).
- `--emit-standalone` → wraps a raw `tikzpicture` snippet into a complete editable `.tex` file.
- `--cjk` → adds `ctex` when Chinese labels are explicitly needed in a diagram.

> **Sandbox note**: If TeX Live lives outside the sandboxed workspace and a sandboxed run fails with `texmf.cnf: Permission denied`, rerun the exact `render_feynman.py` command with `BypassSandbox: true`.

### Step 4: Mandatory Visual Self-Check

Open the rendered `.png` file(s) with `read_file` and verify every item:
1. **Slanted legs & alignment**: Symmetric angles, clean junctions, no unintended bends or kinked endpoints.
2. **Special line types**: Photon/W/Z waves have clean uniform cycles; gluon springs have crisp loops (no squashed coils); fermion/Majorana arrows point in the physically correct direction.
3. **Vertices & special nodes**: Dots (`[dot]`) are solid and centered; `masscross` (`×`) is crisp without overlapping labels; `blob` / `shaded blob` and `crossed dot` (`⊗`) look clean in both light and dark modes.
4. **Crossing lines**: Any non-planar intersection uses `feyn overpass` so the foreground line cleanly breaks the background line.
5. **Typography & margins**: No label collides with any line, arrow, vertex, or border; edge labels use `edge label` vs `edge label'` properly; momentum arrows (`momentum` / `momentum'`) never touch particle symbols.
6. **Dark mode fidelity**: Check `<name>_dark.png` too — verify text, hatching, arrows, and double-line gaps are all sharp and high-contrast.

If anything looks slightly cramped or misaligned, edit coordinates/anchors in the `.tex`, recompile, and re-inspect before delivering.

### Step 5: Deliver Cleanly

In your final response to the user:
- Link the editable `.tex` file and exported vector/raster files (`.pdf`, `.svg`, `.png`) using clickable `file:///` links.
- Briefly note how to edit/reuse it (flip `\feyndarktrue` / `\feyndarkfalse` for standalone theme switching, or paste the `tikzpicture` block into a manuscript).
