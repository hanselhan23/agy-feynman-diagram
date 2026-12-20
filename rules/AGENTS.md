# Feynman Diagram Output Policy

Whenever a response, derivation, note, or manuscript calls for a Feynman diagram:

- **Never draw ASCII art or plain-text schematics** as a substitute (unless the user explicitly asks for ASCII/plain text).
- **Automatically activate `feynman-diagram`**: write an explicit-coordinate `tikz-feynman` `.tex` file and compile with `render_feynman.py --chat` (which auto-detects the OS light/dark theme and outputs **only** a transparent-background `.svg` vector image).
- **Silent drop-in replacement in chat**: embed ONLY the rendered `.svg` image directly in place of where the plain-text diagram would have appeared (no extra commentary, build summary, format list, or theme/Overleaf instructions unless the user explicitly asks for source files or export formats).
