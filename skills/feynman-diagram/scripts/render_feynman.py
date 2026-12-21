#!/usr/bin/env python3
"""
Compile editable TikZ-Feynman diagrams into publication-grade SVG, PDF, and PNG
with automatic OS light/dark theme detection (Windows, macOS, Linux).

Usage examples:
  python render_feynman.py --doctor
  python render_feynman.py diagram.tex --chat
  python render_feynman.py diagram.tex --svg-only --bg transparent
  python render_feynman.py diagram.tex --theme both --out-dir ./figs
  python render_feynman.py snippet.tex --emit-standalone --chat
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import shutil
import string
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
TEMPLATE_PATH = SKILL_DIR / "templates" / "standalone_wrapper.tex"


def detect_system_theme() -> tuple[str, str]:
    """Detect current OS light/dark theme. Returns ('paper'|'dark', reason)."""
    env_override = os.environ.get("FEYNMAN_THEME", "").strip().lower()
    if env_override in ("paper", "light"):
        return "paper", f"env FEYNMAN_THEME={env_override}"
    if env_override == "dark":
        return "dark", "env FEYNMAN_THEME=dark"

    system = platform.system()

    if system == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            ) as key:
                val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                if int(val) == 0:
                    return "dark", "Windows AppsUseLightTheme=0"
                return "paper", f"Windows AppsUseLightTheme={val}"
        except Exception as exc:
            return "paper", f"Windows registry fallback ({exc})"

    if system == "Darwin":
        try:
            proc = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if proc.returncode == 0 and "dark" in (proc.stdout or "").lower():
                return "dark", "macOS AppleInterfaceStyle=Dark"
            return "paper", "macOS light appearance"
        except Exception as exc:
            return "paper", f"macOS fallback ({exc})"

    if shutil.which("gsettings"):
        try:
            proc = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if proc.returncode == 0 and "dark" in (proc.stdout or "").lower():
                return "dark", "GNOME color-scheme=prefer-dark"
            proc2 = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if proc2.returncode == 0 and "dark" in (proc2.stdout or "").lower():
                return "dark", f"GNOME gtk-theme={proc2.stdout.strip()}"
        except Exception:
            pass

    kdeglobals = Path.home() / ".config" / "kdeglobals"
    if kdeglobals.is_file():
        try:
            txt = kdeglobals.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^(ColorScheme|LookAndFeelPackage)=.*dark", txt, re.IGNORECASE | re.MULTILINE):
                return "dark", "KDE kdeglobals dark scheme"
        except Exception:
            pass

    return "paper", "default fallback"


def _year_sort_key(path_str: str) -> tuple[int, str]:
    years = re.findall(r"(20\d{2})", path_str)
    year = max((int(y) for y in years), default=0)
    return (-year, path_str)


def candidate_tool_dirs(extra_tex_bin: str | None = None) -> list[Path]:
    dirs: list[Path] = []
    seen: set[str] = set()

    def add_dir(p: str | Path | None) -> None:
        if not p:
            return
        try:
            path = Path(p).expanduser()
            if path.is_file():
                path = path.parent
            if path.is_dir():
                norm = str(path.resolve()).lower() if os.name == "nt" else str(path.resolve())
                if norm not in seen:
                    seen.add(norm)
                    dirs.append(path.resolve())
        except OSError:
            pass

    add_dir(extra_tex_bin)
    for env_key in ("FEYNMAN_TEX_BIN", "TEXLIVE_BIN", "TEXBIN", "LUALATEX"):
        add_dir(os.environ.get(env_key))

    system = platform.system()
    if system == "Windows":
        tl_matches: list[str] = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if not os.path.isdir(drive):
                continue
            for pattern in (
                f"{letter}:\\texlive\\*\\bin\\windows",
                f"{letter}:\\texlive\\*\\bin\\win32",
                f"{letter}:\\Program Files\\texlive\\*\\bin\\windows",
                f"{letter}:\\Program Files\\texlive\\*\\bin\\win32",
                f"{letter}:\\Program Files (x86)\\texlive\\*\\bin\\windows",
                f"{letter}:\\Program Files (x86)\\texlive\\*\\bin\\win32",
            ):
                tl_matches.extend(glob.glob(pattern))
        for m in sorted(tl_matches, key=_year_sort_key):
            add_dir(m)

        local_app = os.environ.get("LOCALAPPDATA", "")
        app_data = os.environ.get("APPDATA", "")
        for p in (
            Path(local_app) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64" if local_app else None,
            Path(r"C:\Program Files\MiKTeX\miktex\bin\x64"),
            Path(r"C:\Program Files (x86)\MiKTeX\miktex\bin\x64"),
            Path(app_data) / "TinyTeX" / "bin" / "windows" if app_data else None,
            Path(app_data) / "TinyTeX" / "bin" / "win32" if app_data else None,
        ):
            add_dir(p)

        for pattern in (
            r"C:\Program Files\gs\gs*\bin",
            r"C:\Program Files (x86)\gs\gs*\bin",
            r"C:\Program Files\ImageMagick*",
            r"C:\Program Files\poppler*\Library\bin",
            r"C:\poppler*\Library\bin",
        ):
            for m in sorted(glob.glob(pattern), reverse=True):
                add_dir(m)

    elif system == "Darwin":
        add_dir("/Library/TeX/texbin")
        tl_matches = glob.glob("/usr/local/texlive/*/bin/*")
        for m in sorted(tl_matches, key=_year_sort_key):
            add_dir(m)
        add_dir("~/Library/TinyTeX/bin/universal-darwin")
        add_dir("/opt/homebrew/bin")
        add_dir("/usr/local/bin")
        add_dir("/opt/local/bin")

    else:
        tl_matches = glob.glob("/usr/local/texlive/*/bin/*") + glob.glob("/opt/texlive/*/bin/*")
        for m in sorted(tl_matches, key=_year_sort_key):
            add_dir(m)
        for m in glob.glob(os.path.expanduser("~/.TinyTeX/bin/*")):
            add_dir(m)
        add_dir("/usr/local/bin")
        add_dir("/usr/bin")

    return dirs


def find_executable(name: str, extra_dirs: list[Path]) -> str | None:
    ext_candidates = [f"{name}.exe", f"{name}.bat", f"{name}.cmd", name] if os.name == "nt" else [name]
    found = shutil.which(name)
    if found:
        return found
    for d in extra_dirs:
        for exe in ext_candidates:
            candidate = d / exe
            if candidate.is_file():
                return str(candidate)
    return None


def resolve_toolchain(engine: str = "lualatex", extra_tex_bin: str | None = None) -> dict[str, str | None]:
    extra_dirs = candidate_tool_dirs(extra_tex_bin=extra_tex_bin)

    if extra_tex_bin or os.environ.get("FEYNMAN_TEX_BIN"):
        priority_dir = Path(extra_tex_bin or os.environ["FEYNMAN_TEX_BIN"]).expanduser()
        if priority_dir.is_file():
            priority_dir = priority_dir.parent
        search_path = str(priority_dir) + os.pathsep + os.environ.get("PATH", "")
    else:
        search_path = os.environ.get("PATH", "")

    def locate(tool: str) -> str | None:
        hit = shutil.which(tool, path=search_path)
        if hit:
            return hit
        return find_executable(tool, extra_dirs)

    engine_path = locate(engine)
    if engine_path:
        eng_dir = str(Path(engine_path).parent)
        if eng_dir not in search_path:
            search_path = eng_dir + os.pathsep + search_path

    def locate_after(tool: str) -> str | None:
        hit = shutil.which(tool, path=search_path)
        if hit:
            return hit
        return find_executable(tool, extra_dirs)

    return {
        "engine": engine_path,
        "lualatex": locate_after("lualatex"),
        "pdflatex": locate_after("pdflatex"),
        "kpsewhich": locate_after("kpsewhich"),
        "pdftoppm": locate_after("pdftoppm"),
        "pdftocairo": locate_after("pdftocairo"),
        "dvisvgm": locate_after("dvisvgm"),
        "pdf2svg": locate_after("pdf2svg"),
        "gs": locate_after("gswin64c") or locate_after("gswin32c") or locate_after("gs"),
        "magick": locate_after("magick"),
    }


def build_subprocess_env(tools: dict[str, str | None]) -> dict[str, str]:
    env = os.environ.copy()
    prepends: list[str] = []
    for k in ("engine", "lualatex", "pdflatex", "kpsewhich", "pdftoppm", "dvisvgm", "gs"):
        val = tools.get(k)
        if val:
            d = str(Path(val).parent)
            if d not in prepends:
                prepends.append(d)
    if prepends:
        env["PATH"] = os.pathsep.join(prepends) + os.pathsep + env.get("PATH", "")
    return env


def has_pymupdf() -> bool:
    try:
        import fitz  # noqa: F401
        return True
    except Exception:
        return False


def is_standalone_tex(content: str) -> bool:
    return "\\documentclass" in content


def wrap_snippet(snippet: str, cjk: bool = False) -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if cjk:
        template = template.replace(
            "\\usepackage{amsmath,amssymb}",
            "\\usepackage{amsmath,amssymb}\n\\usepackage[UTF8,fontset=fandol]{ctex}",
        )
    body = snippet.strip()
    if "\\begin{tikzpicture}" not in body:
        body = (
            "\\begin{tikzpicture}\n"
            "  \\begin{feynman}\n"
            + "\n".join("    " + line for line in body.splitlines())
            + "\n  \\end{feynman}\n"
            "\\end{tikzpicture}"
        )
    return template.replace("%%DIAGRAM_BODY%%", body)


def extract_latex_errors(log_path: Path, max_lines: int = 35) -> str:
    if not log_path.exists():
        return "(No .log file produced)"
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    collected: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("!") or "Emergency stop" in line or "Fatal error" in line:
            chunk = lines[i : min(len(lines), i + 6)]
            collected.extend(chunk)
            collected.append("---")
            i += 6
            continue
        i += 1
    if not collected:
        collected = lines[-max_lines:]
    return "\n".join(collected[:max_lines])


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def pad_svg_canvas(svg_path: Path, min_width_pt: float) -> None:
    """Horizontally center SVG content inside a transparent canvas of at least min_width_pt."""
    if min_width_pt <= 0 or not svg_path.exists():
        return
    txt = svg_path.read_text(encoding="utf-8")
    m = re.search(
        r"viewBox=(['\"])([-\d.eE]+)\s+([-\d.eE]+)\s+([-\d.eE]+)\s+([-\d.eE]+)\1",
        txt,
    )
    if not m:
        return
    q = m.group(1)
    vx, vy, vw, vh = map(float, m.groups()[1:])
    if vw >= min_width_pt:
        return
    pad_x = (min_width_pt - vw) / 2.0
    new_vx = vx - pad_x
    new_vw = min_width_pt
    txt = re.sub(r"width=(['\"])[^'\"]+\1", f"width={q}{new_vw:.3f}pt{q}", txt, count=1)
    txt = re.sub(r"height=(['\"])[^'\"]+\1", f"height={q}{vh:.3f}pt{q}", txt, count=1)
    txt = re.sub(
        r"viewBox=(['\"])[^'\"]+\1",
        f"viewBox={q}{new_vx:.4f} {vy:.4f} {new_vw:.4f} {vh:.4f}{q}",
        txt,
        count=1,
    )
    svg_path.write_text(txt, encoding="utf-8")


ADAPTIVE_SVG_STYLE = """<style>
  :root { color-scheme: light dark; }
  #page1 { fill: #000000; }
  @media (prefers-color-scheme: dark) {
    #page1 { fill: #e6edf3; }
    [stroke='#000'], [stroke='#000000'] { stroke: #e6edf3; }
    [fill='#000'], [fill='#000000'] { fill: #e6edf3; }
    [stroke='#333'], [stroke='#333333'] { stroke: #9ea7b3; }
    [fill='#333'], [fill='#333333'] { fill: #9ea7b3; }
    [fill='#ebebeb'] { fill: #21262d; }
    [stroke='#8c8c8c'] { stroke: #6e7681; }
    [fill='#8c8c8c'] { fill: #6e7681; }
    [stroke='#fff'], [stroke='#ffffff'] { stroke: #0d1117; }
    [fill='#fff'], [fill='#ffffff'] { fill: #0d1117; }
  }
</style>
"""


def inject_adaptive_svg_css(svg_path: Path) -> None:
    """Inject prefers-color-scheme CSS into a paper-mode SVG for live light/dark switching."""
    if not svg_path.exists():
        return
    txt = svg_path.read_text(encoding="utf-8")
    if "prefers-color-scheme: dark" in txt:
        return
    if "<defs>" in txt:
        txt = txt.replace("<defs>", ADAPTIVE_SVG_STYLE + "<defs>", 1)
    else:
        txt = re.sub(r"(<svg\b[^>]*>)", r"\1\n" + ADAPTIVE_SVG_STYLE, txt, count=1)
    svg_path.write_text(txt, encoding="utf-8")


def export_png(
    pdf_path: Path,
    png_out: Path,
    dpi: int,
    tools: dict[str, str | None],
    env: dict[str, str],
    cwd: Path,
) -> tuple[bool, str]:
    if tools.get("pdftoppm"):
        prefix = png_out.with_suffix("")
        proc = run_cmd(
            [tools["pdftoppm"], "-png", "-r", str(dpi), "-singlefile", str(pdf_path), str(prefix)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "pdftoppm"

    if tools.get("pdftocairo"):
        prefix = png_out.with_suffix("")
        proc = run_cmd(
            [tools["pdftocairo"], "-png", "-r", str(dpi), "-singlefile", str(pdf_path), str(prefix)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "pdftocairo"

    if tools.get("gs"):
        proc = run_cmd(
            [
                tools["gs"],
                "-dSAFER",
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=png16m",
                f"-r{dpi}",
                "-dTextAlphaBits=4",
                "-dGraphicsAlphaBits=4",
                f"-sOutputFile={png_out}",
                str(pdf_path),
            ],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "ghostscript"

    if tools.get("magick"):
        proc = run_cmd(
            [tools["magick"], "-density", str(dpi), str(pdf_path), "-quality", "100", str(png_out)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "magick"

    if has_pymupdf():
        try:
            import fitz

            doc = fitz.open(str(pdf_path))
            page = doc.load_page(0)
            zoom = dpi / 72.0
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(str(png_out))
            doc.close()
            if png_out.exists():
                return True, "pymupdf"
        except Exception as exc:
            return False, f"pymupdf failed: {exc}"

    return False, "No PNG backend found (install poppler/pdftoppm, ghostscript, imagemagick, or pymupdf)."


def compile_dvi_to_svg(
    driver_tex: Path,
    job: str,
    svg_out: Path,
    engine_bin: str,
    tools: dict[str, str | None],
    env: dict[str, str],
    cwd: Path,
    keep_aux: bool,
    out_dir: Path,
) -> tuple[bool, str, str]:
    """Single-pass fast SVG path: lualatex --output-format=dvi -> dvisvgm."""
    if not tools.get("dvisvgm"):
        return False, "", "dvisvgm not found"

    dvi_job = f"{job}_dvi"
    dvi_proc = run_cmd(
        [
            engine_bin,
            "--output-format=dvi",
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-jobname={dvi_job}",
            str(driver_tex.name),
        ],
        cwd,
        env,
    )
    dvi_path = cwd / f"{dvi_job}.dvi"
    log_path = cwd / f"{dvi_job}.log"
    if keep_aux and log_path.exists():
        shutil.copy2(log_path, out_dir / f"{job}.log")

    combined = (dvi_proc.stdout or "") + "\n" + (dvi_proc.stderr or "")
    if "Permission denied" in combined and "texmf.cnf" in combined:
        raise RuntimeError(
            "TeX Live configuration file is blocked by the sandbox (texmf.cnf: Permission denied). "
            "Rerun this command outside the sandbox."
        )

    if dvi_proc.returncode != 0 or not dvi_path.exists():
        return False, "", extract_latex_errors(log_path)

    svg_proc = run_cmd(
        [tools["dvisvgm"], "--no-fonts", "--exact-bbox", "-o", str(svg_out), str(dvi_path)],
        cwd,
        env,
    )
    if svg_proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
        return True, "dvisvgm (dvi)", ""

    return False, "", (svg_proc.stderr or svg_proc.stdout or "").strip()


def export_svg_from_pdf(
    pdf_path: Path,
    driver_tex: Path,
    job: str,
    svg_out: Path,
    engine_bin: str,
    tools: dict[str, str | None],
    env: dict[str, str],
    cwd: Path,
) -> tuple[bool, str]:
    if tools.get("dvisvgm"):
        proc = run_cmd(
            [tools["dvisvgm"], "--pdf", "--no-fonts", "--exact-bbox", "-o", str(svg_out), str(pdf_path)],
            cwd,
            env,
        )
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "dvisvgm --pdf"

        dvi_job = f"{job}_dvi"
        dvi_proc = run_cmd(
            [
                engine_bin,
                "--output-format=dvi",
                "-interaction=nonstopmode",
                "-halt-on-error",
                f"-jobname={dvi_job}",
                str(driver_tex.name),
            ],
            cwd,
            env,
        )
        dvi_path = cwd / f"{dvi_job}.dvi"
        if dvi_proc.returncode == 0 and dvi_path.exists():
            proc2 = run_cmd(
                [tools["dvisvgm"], "--no-fonts", "--exact-bbox", "-o", str(svg_out), str(dvi_path)],
                cwd,
                env,
            )
            if proc2.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
                return True, "dvisvgm (dvi)"

    if tools.get("pdf2svg"):
        proc = run_cmd([tools["pdf2svg"], str(pdf_path), str(svg_out)], cwd, env)
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "pdf2svg"

    if tools.get("pdftocairo"):
        proc = run_cmd([tools["pdftocairo"], "-svg", str(pdf_path), str(svg_out)], cwd, env)
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "pdftocairo"

    return False, "No working SVG backend found (install dvisvgm, pdf2svg, or poppler/pdftocairo)."


def run_doctor(engine: str, extra_tex_bin: str | None, as_json: bool) -> int:
    tools = resolve_toolchain(engine=engine, extra_tex_bin=extra_tex_bin)
    env = build_subprocess_env(tools)
    sys_theme, sys_theme_reason = detect_system_theme()

    packages: dict[str, str | None] = {}
    sandbox_blocked = False
    if tools.get("kpsewhich"):
        for pkg in ("tikz-feynman.sty", "standalone.cls", "tikz.sty"):
            proc = run_cmd([tools["kpsewhich"], pkg], Path.cwd(), env)
            combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
            if "Permission denied" in combined and "texmf.cnf" in combined:
                sandbox_blocked = True
                packages[pkg] = "SANDBOX_BLOCKED"
            elif proc.returncode == 0 and proc.stdout.strip():
                packages[pkg] = proc.stdout.strip().splitlines()[0]
            else:
                packages[pkg] = None

    png_backend = (
        "pdftoppm"
        if tools.get("pdftoppm")
        else "pdftocairo"
        if tools.get("pdftocairo")
        else "ghostscript"
        if tools.get("gs")
        else "magick"
        if tools.get("magick")
        else "pymupdf"
        if has_pymupdf()
        else None
    )
    svg_backend = (
        "dvisvgm"
        if tools.get("dvisvgm")
        else "pdf2svg"
        if tools.get("pdf2svg")
        else "pdftocairo"
        if tools.get("pdftocairo")
        else None
    )

    ready = bool(
        tools.get("engine")
        and svg_backend
        and not sandbox_blocked
        and all(v is not None and v != "SANDBOX_BLOCKED" for v in packages.values())
    )

    report = {
        "os": platform.system(),
        "system_theme": sys_theme,
        "system_theme_source": sys_theme_reason,
        "ready": ready,
        "sandbox_blocked": sandbox_blocked,
        "requested_engine": engine,
        "tools": tools,
        "pymupdf_available": has_pymupdf(),
        "selected_png_backend": png_backend,
        "selected_svg_backend": svg_backend,
        "latex_packages": packages,
    }

    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if ready else 1

    print(f"OS              : {report['os']}")
    print(f"System theme    : {sys_theme} ({sys_theme_reason})")
    print(f"Engine ({engine}) : {tools.get('engine') or 'NOT FOUND'}")
    print(f"kpsewhich       : {tools.get('kpsewhich') or 'NOT FOUND'}")
    print(f"SVG backend     : {svg_backend or 'NOT FOUND'} ({tools.get(svg_backend or '') or 'n/a'})")
    print(f"PNG backend     : {png_backend or 'NOT FOUND'} ({tools.get(png_backend or '') or ('pymupdf' if png_backend == 'pymupdf' else 'n/a')})")
    print("LaTeX packages  :")
    for pkg, val in packages.items():
        print(f"  {pkg:18s}: {val or 'NOT FOUND'}")

    if sandbox_blocked:
        print(
            "\nNOTE: TeX Live was discovered on disk, but the terminal sandbox blocked reading texmf.cnf.\n"
            "      Rerun outside the sandbox."
        )
        return 1

    if not tools.get("engine"):
        print(
            "\nMISSING TeX ENGINE: Could not find lualatex automatically.\n"
            "  - Windows: install TeX Live (https://tug.org/texlive/) or MiKTeX, or pass --tex-bin <path>\n"
            "  - macOS  : brew install --cask mactex-no-gui\n"
            "  - Linux  : sudo apt install texlive-luatex texlive-pictures texlive-latex-extra poppler-utils"
        )
        return 1

    missing_pkgs = [k for k, v in packages.items() if not v]
    if missing_pkgs:
        print(f"\nMISSING LaTeX PACKAGES: {', '.join(missing_pkgs)}")
        print("  Run: tlmgr install tikz-feynman standalone pgf xcolor")
        return 1

    print("\nSTATUS: READY")
    return 0


def build_variant(
    source_tex: Path,
    out_dir: Path,
    base_name: str,
    theme: str,
    use_theme_suffix: bool,
    engine_bin: str,
    tools: dict[str, str | None],
    env: dict[str, str],
    dpi: int,
    bg_mode: str,
    canvas_width_pt: float,
    adaptive_svg: bool,
    want_pdf: bool,
    want_svg: bool,
    want_png: bool,
    keep_aux: bool,
) -> dict:
    assert theme in ("paper", "dark")
    suffix = "_dark" if (use_theme_suffix and theme == "dark") else ""
    job = f"{base_name}{suffix}"
    result: dict = {
        "theme": "adaptive" if (adaptive_svg and theme == "paper") else theme,
        "job": job,
        "files": {},
        "backends": {},
        "warnings": [],
    }

    with tempfile.TemporaryDirectory(prefix=f"feyn_{job}_") as tmp_str:
        tmp_dir = Path(tmp_str)
        driver_tex = tmp_dir / "driver.tex"

        header_lines: list[str] = []
        if theme == "dark":
            header_lines.append("\\def\\FEYNDARK{1}")
            if bg_mode == "transparent":
                header_lines.append("\\def\\FEYNTRANSPARENT{1}")
        else:
            if bg_mode == "transparent":
                header_lines.append("\\def\\FEYNTRANSPARENT{1}")

        src_posix = source_tex.resolve().as_posix()
        header_lines.append(f'\\input{{"{src_posix}"}}')
        driver_tex.write_text("\n".join(header_lines) + "\n", encoding="utf-8")

        # Fast single-pass SVG-only path (no PDF or PNG written to disk)
        if want_svg and not want_pdf and not want_png:
            svg_tmp = tmp_dir / f"{job}.svg"
            ok, backend, err_msg = compile_dvi_to_svg(
                driver_tex=driver_tex,
                job=job,
                svg_out=svg_tmp,
                engine_bin=engine_bin,
                tools=tools,
                env=env,
                cwd=tmp_dir,
                keep_aux=keep_aux,
                out_dir=out_dir,
            )
            if ok:
                out_svg = out_dir / f"{job}.svg"
                shutil.copy2(svg_tmp, out_svg)
                pad_svg_canvas(out_svg, canvas_width_pt)
                if adaptive_svg and theme == "paper":
                    inject_adaptive_svg_css(out_svg)
                result["files"]["svg"] = str(out_svg)
                result["backends"]["svg"] = backend
                return result
            # Fallback to PDF -> SVG inside temp dir (still does NOT emit .pdf to out_dir)

        # Standard PDF compilation path
        tex_cmd = [
            engine_bin,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-jobname={job}",
            str(driver_tex.name),
        ]
        proc = run_cmd(tex_cmd, tmp_dir, env)
        pdf_tmp = tmp_dir / f"{job}.pdf"
        log_tmp = tmp_dir / f"{job}.log"

        if keep_aux and log_tmp.exists():
            shutil.copy2(log_tmp, out_dir / f"{job}.log")

        if proc.returncode != 0 or not pdf_tmp.exists():
            combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
            if "Permission denied" in combined and "texmf.cnf" in combined:
                raise RuntimeError(
                    "TeX Live configuration file is blocked by the sandbox (texmf.cnf: Permission denied). "
                    "Rerun this command outside the sandbox."
                )
            err_excerpt = extract_latex_errors(log_tmp)
            raise RuntimeError(
                f"{Path(engine_bin).name} compilation failed for {job} (exit {proc.returncode}).\n"
                f"LaTeX error excerpt:\n{err_excerpt}\n"
                f"stdout tail:\n{combined[-1200:]}"
            )

        if want_pdf:
            out_pdf = out_dir / f"{job}.pdf"
            shutil.copy2(pdf_tmp, out_pdf)
            result["files"]["pdf"] = str(out_pdf)

        if want_png:
            png_tmp = tmp_dir / f"{job}.png"
            ok, info = export_png(pdf_tmp, png_tmp, dpi, tools, env, tmp_dir)
            if ok:
                out_png = out_dir / f"{job}.png"
                shutil.copy2(png_tmp, out_png)
                result["files"]["png"] = str(out_png)
                result["backends"]["png"] = info
            else:
                result["warnings"].append(info)

        if want_svg:
            svg_tmp = tmp_dir / f"{job}.svg"
            ok, info = export_svg_from_pdf(pdf_tmp, driver_tex, job, svg_tmp, engine_bin, tools, env, tmp_dir)
            if ok:
                out_svg = out_dir / f"{job}.svg"
                shutil.copy2(svg_tmp, out_svg)
                pad_svg_canvas(out_svg, canvas_width_pt)
                if adaptive_svg and theme == "paper":
                    inject_adaptive_svg_css(out_svg)
                result["files"]["svg"] = str(out_svg)
                result["backends"]["svg"] = info
            else:
                if not want_pdf and not want_png:
                    raise RuntimeError(f"SVG export failed: {info}")
                result["warnings"].append(info)

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render editable TikZ-Feynman diagrams with automatic OS light/dark detection."
    )
    parser.add_argument("input_tex", nargs="?", help="Path to standalone .tex or tikzpicture snippet .tex")
    parser.add_argument("--doctor", action="store_true", help="Auto-discover TeX/SVG/PNG toolchain and OS theme")
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Fast adaptive pure-SVG drop-in mode for chat (implies --theme adaptive --svg-only --bg transparent --canvas-width 380 --quiet)",
    )
    parser.add_argument(
        "--svg-only",
        action="store_true",
        help="Emit ONLY .svg vector output (single-pass DVI->SVG, no .pdf or .png written to out-dir)",
    )
    parser.add_argument(
        "--canvas-width",
        type=float,
        default=None,
        help="Minimum centered SVG canvas width in pt (default: 380 in --chat mode, 0 tight-crop otherwise)",
    )
    parser.add_argument("--tex-bin", help="Explicit path to TeX binary directory (or lualatex executable)")
    parser.add_argument("--out-dir", help="Output directory (defaults to input file directory)")
    parser.add_argument("--name", help="Output base filename (defaults to input stem)")
    parser.add_argument(
        "--theme",
        choices=["adaptive", "auto", "paper", "dark", "both"],
        default=None,
        help="Color theme: adaptive (single SVG live light/dark CSS), auto (static OS match), paper, dark, or both",
    )
    parser.add_argument(
        "--bg",
        choices=["auto", "solid", "transparent"],
        default="auto",
        help="Background behavior: auto (paper=transparent, dark=solid #0D1117), or transparent",
    )
    parser.add_argument(
        "--engine",
        choices=["lualatex", "pdflatex"],
        default="lualatex",
        help="TeX engine (default: lualatex)",
    )
    parser.add_argument("--dpi", type=int, default=300, help="PNG resolution in DPI (default: 300)")
    parser.add_argument(
        "--emit-standalone",
        action="store_true",
        help="If input is a body snippet, also save the wrapped standalone .tex to out-dir",
    )
    parser.add_argument("--cjk", action="store_true", help="Include ctex package when wrapping a snippet")
    parser.add_argument("--no-pdf", action="store_true", help="Skip saving .pdf to out-dir")
    parser.add_argument("--no-svg", action="store_true", help="Skip SVG export")
    parser.add_argument("--no-png", action="store_true", help="Skip PNG export")
    parser.add_argument("--keep-aux", action="store_true", help="Keep LaTeX .log file in out-dir")
    parser.add_argument("--quiet", action="store_true", help="Print minimal output paths only (saves context tokens)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON summary")

    args = parser.parse_args()

    if args.doctor:
        return run_doctor(engine=args.engine, extra_tex_bin=args.tex_bin, as_json=args.json)

    if args.chat:
        args.svg_only = True
        if args.theme is None:
            args.theme = "adaptive"
        if args.bg == "auto":
            args.bg = "transparent"
        if args.canvas_width is None:
            env_w = os.environ.get("FEYNMAN_CHAT_WIDTH", "").strip()
            try:
                args.canvas_width = float(env_w) if env_w else 380.0
            except ValueError:
                args.canvas_width = 380.0
        args.quiet = True

    if args.theme is None:
        args.theme = "auto"

    canvas_width_pt = float(args.canvas_width) if args.canvas_width is not None else 0.0

    if args.svg_only:
        args.no_pdf = True
        args.no_png = True
        args.no_svg = False

    if not args.input_tex:
        parser.error("input_tex is required unless --doctor is specified.")

    input_path = Path(args.input_tex).resolve()
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        return 2

    tools = resolve_toolchain(engine=args.engine, extra_tex_bin=args.tex_bin)
    engine_bin = tools.get("engine")
    if not engine_bin:
        print(
            f"ERROR: Could not find '{args.engine}' on PATH or in standard TeX Live/MacTeX/MiKTeX/TinyTeX locations.\n"
            f"Run with --doctor for diagnostics, or pass --tex-bin <path> / set FEYNMAN_TEX_BIN.",
            file=sys.stderr,
        )
        return 2
    env = build_subprocess_env(tools)

    out_dir = Path(args.out_dir).resolve() if args.out_dir else input_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    base_name = args.name or input_path.stem

    raw_text = input_path.read_text(encoding="utf-8")
    temp_standalone: Path | None = None

    if is_standalone_tex(raw_text):
        compile_source = input_path
        saved_tex = input_path
    else:
        wrapped = wrap_snippet(raw_text, cjk=args.cjk)
        if args.emit_standalone:
            saved_tex = out_dir / f"{base_name}.tex"
            saved_tex.write_text(wrapped, encoding="utf-8")
            compile_source = saved_tex
        else:
            fd, tmp_name = tempfile.mkstemp(prefix="feyn_wrap_", suffix=".tex")
            os.close(fd)
            temp_standalone = Path(tmp_name)
            temp_standalone.write_text(wrapped, encoding="utf-8")
            compile_source = temp_standalone
            saved_tex = input_path

    theme_reason = ""
    adaptive_svg = False
    if args.theme == "adaptive":
        themes = ["paper"]
        adaptive_svg = True
        use_suffix = False
        theme_reason = "single-file CSS prefers-color-scheme light/dark SVG"
    elif args.theme == "auto":
        resolved_theme, theme_reason = detect_system_theme()
        themes = [resolved_theme]
        use_suffix = False
    elif args.theme == "both":
        themes = ["paper", "dark"]
        use_suffix = True
    elif args.theme == "dark":
        themes = ["dark"]
        use_suffix = True
    else:
        themes = ["paper"]
        use_suffix = False

    summary = {
        "source_tex": str(saved_tex),
        "engine": engine_bin,
        "requested_theme": args.theme,
        "resolved_themes": themes,
        "theme_source": theme_reason or f"explicit --theme {args.theme}",
        "bg": args.bg,
        "dpi": args.dpi,
        "variants": [],
    }

    try:
        for theme in themes:
            variant_res = build_variant(
                source_tex=compile_source,
                out_dir=out_dir,
                base_name=base_name,
                theme=theme,
                use_theme_suffix=use_suffix,
                engine_bin=engine_bin,
                tools=tools,
                env=env,
                dpi=args.dpi,
                bg_mode=args.bg,
                canvas_width_pt=canvas_width_pt,
                adaptive_svg=adaptive_svg,
                want_pdf=not args.no_pdf,
                want_svg=not args.no_svg,
                want_png=not args.no_png,
                keep_aux=args.keep_aux,
            )
            summary["variants"].append(variant_res)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if temp_standalone and temp_standalone.exists():
            temp_standalone.unlink(missing_ok=True)

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    elif args.quiet:
        for v in summary["variants"]:
            for fmt in ("svg", "png", "pdf"):
                if fmt in v["files"]:
                    print(f"{fmt.upper()} ({v['theme']}): {v['files'][fmt]}")
                    break
        print(f"TEX: {summary['source_tex']}")
    else:
        print(f"Engine     : {summary['engine']}")
        print(f"Theme      : {', '.join(themes)} ({summary['theme_source']})")
        print(f"Source TeX : {summary['source_tex']}")
        for v in summary["variants"]:
            print(f"\n[{v['theme']}]")
            for fmt, fpath in v["files"].items():
                backend = v["backends"].get(fmt)
                suffix = f"  ({backend})" if backend else ""
                print(f"  {fmt.upper():4s}: {fpath}{suffix}")
            for w in v["warnings"]:
                print(f"  WARN: {w}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
