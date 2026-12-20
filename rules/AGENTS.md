# Feynman Diagram Output Policy

Whenever a response, note, derivation, or document calls for a Feynman diagram (or comparing reaction channels/mechanisms with Feynman diagrams):

- **Do NOT draw ASCII art, Unicode arrows, or rough plain-text schematics** as a substitute for a Feynman diagram (unless the user explicitly asks for ASCII/plain text).
- **Activate and follow the `feynman-diagram` skill** to generate a self-contained, human-editable `tikz-feynman` (`.tex`) source file with explicit coordinates and publication-standard line/vertex conventions, compile it with `lualatex` via `render_feynman.py`, visually inspect the rendered PNG before delivering, and return both the rendered figure and the editable `.tex` link.
- Keep default aesthetics in **APS/PRD/JHEP monochrome publication style** (`paper`) with matching **dark-mode monochrome adaptation** (`dark`) when displaying in dark UI or when both themes are useful.
