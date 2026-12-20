#!/usr/bin/env python3
"""
Compile editable TikZ-Feynman diagrams into publication-grade PDF, SVG, and PNG
with APS/PRD/JHEP monochrome ('paper') and Dark Mode ('dark') themes.

Cross-platform auto-discovery for TeX Live, MacTeX, MiKTeX, TinyTeX, Poppler,
Ghostscript, ImageMagick, and PyMuPDF on Windows, macOS, and Linux.

Usage examples:
  python render_feynman.py --doctor
  python render_feynman.py diagram.tex --theme both
  python render_feynman.py diagram.tex --theme paper --out-dir ./figs
  python render_feynman.py snippet.tex --emit-standalone --theme both --dpi 300
  python render_feynman.py diagram.tex --theme dark --bg transparent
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


def _year_sort_key(path_str: str) -> tuple[int, str]:
    """Sort TeX distribution paths with newest year first."""
    years = re.findall(r"(20\d{2})", path_str)
    year = max((int(y) for y in years), default=0)
    return (-year, path_str)


def candidate_tool_dirs(extra_tex_bin: str | None = None) -> list[Path]:
    """Return ordered list of directories likely containing TeX / PDF / SVG binaries."""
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

    # 1. Explicit overrides (CLI flag & environment variables)
    add_dir(extra_tex_bin)
    for env_key in ("FEYNMAN_TEX_BIN", "TEXLIVE_BIN", "TEXBIN", "LUALATEX"):
        add_dir(os.environ.get(env_key))

    # 2. OS-specific standard installation roots
    system = platform.system()
    if system == "Windows":
        # Scan existing drive letters for TeX Live (newest year first)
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

        # MiKTeX & TinyTeX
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

        # Poppler / Ghostscript / ImageMagick common Windows installs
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

    else:  # Linux / BSD
        tl_matches = glob.glob("/usr/local/texlive/*/bin/*") + glob.glob("/opt/texlive/*/bin/*")
        for m in sorted(tl_matches, key=_year_sort_key):
            add_dir(m)
        for m in glob.glob(os.path.expanduser("~/.TinyTeX/bin/*")):
            add_dir(m)
        add_dir("/usr/local/bin")
        add_dir("/usr/bin")

    return dirs


def find_executable(name: str, extra_dirs: list[Path]) -> str | None:
    """Locate an executable via PATH first, then OS-specific discovery directories."""
    # Check explicit extra_dirs first if caller passed --tex-bin / env override
    ext_candidates = [f"{name}.exe", f"{name}.bat", f"{name}.cmd", name] if os.name == "nt" else [name]

    # Prefer PATH first unless user explicitly set FEYNMAN_TEX_BIN / --tex-bin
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

    # If --tex-bin or FEYNMAN_TEX_BIN is explicitly provided, search it BEFORE PATH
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
    # If engine was discovered outside PATH, prepend its bin dir so sibling TeX tools are found too
    if engine_path:
        eng_dir = str(Path(engine_path).parent)
        if eng_dir not in search_path:
            search_path = eng_dir + os.pathsep + search_path

    def locate_after(tool: str) -> str | None:
        hit = shutil.which(tool, path=search_path)
        if hit:
            return hit
        return find_executable(tool, extra_dirs)

    tools: dict[str, str | None] = {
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
    return tools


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


def export_png(
    pdf_path: Path,
    png_out: Path,
    dpi: int,
    tools: dict[str, str | None],
    env: dict[str, str],
    cwd: Path,
) -> tuple[bool, str]:
    """Export PDF -> PNG using best available backend."""
    # 1. pdftoppm (Poppler / TeX Live Windows)
    if tools.get("pdftoppm"):
        prefix = png_out.with_suffix("")
        proc = run_cmd(
            [tools["pdftoppm"], "-png", "-r", str(dpi), "-singlefile", str(pdf_path), str(prefix)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "pdftoppm"

    # 2. pdftocairo
    if tools.get("pdftocairo"):
        prefix = png_out.with_suffix("")
        proc = run_cmd(
            [tools["pdftocairo"], "-png", "-r", str(dpi), "-singlefile", str(pdf_path), str(prefix)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "pdftocairo"

    # 3. Ghostscript (bundled with MacTeX & many Linux installs)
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

    # 4. ImageMagick
    if tools.get("magick"):
        proc = run_cmd(
            [tools["magick"], "-density", str(dpi), str(pdf_path), "-quality", "100", str(png_out)],
            cwd,
            env,
        )
        if proc.returncode == 0 and png_out.exists():
            return True, "magick"

    # 5. PyMuPDF (fitz)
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


def export_svg(
    pdf_path: Path,
    driver_tex: Path,
    job: str,
    svg_out: Path,
    engine_bin: str,
    tools: dict[str, str | None],
    env: dict[str, str],
    cwd: Path,
) -> tuple[bool, str]:
    """Export vector SVG using best available backend."""
    # 1. dvisvgm --pdf (fast, exact LuaLaTeX PDF rendering)
    if tools.get("dvisvgm"):
        proc = run_cmd(
            [tools["dvisvgm"], "--pdf", "--no-fonts", "--exact-bbox", "-o", str(svg_out), str(pdf_path)],
            cwd,
            env,
        )
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "dvisvgm --pdf"

        # 2. Fallback: compile to DVI via LuaLaTeX --output-format=dvi then dvisvgm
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

    # 3. pdf2svg
    if tools.get("pdf2svg"):
        proc = run_cmd([tools["pdf2svg"], str(pdf_path), str(svg_out)], cwd, env)
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "pdf2svg"

    # 4. pdftocairo -svg
    if tools.get("pdftocairo"):
        proc = run_cmd([tools["pdftocairo"], "-svg", str(pdf_path), str(svg_out)], cwd, env)
        if proc.returncode == 0 and svg_out.exists() and svg_out.stat().st_size > 100:
            return True, "pdftocairo"

    return False, "No working SVG backend found (install dvisvgm, pdf2svg, or poppler/pdftocairo)."


def run_doctor(engine: str, extra_tex_bin: str | None, as_json: bool) -> int:
    tools = resolve_toolchain(engine=engine, extra_tex_bin=extra_tex_bin)
    env = build_subprocess_env(tools)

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
        and not sandbox_blocked
        and all(v is not None and v != "SANDBOX_BLOCKED" for v in packages.values())
    )

    report = {
        "os": platform.system(),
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
    print(f"Engine ({engine}) : {tools.get('engine') or 'NOT FOUND'}")
    print(f"kpsewhich       : {tools.get('kpsewhich') or 'NOT FOUND'}")
    print(f"PNG backend     : {png_backend or 'NOT FOUND'} ({tools.get(png_backend or '') or ('pymupdf' if png_backend == 'pymupdf' else 'n/a')})")
    print(f"SVG backend     : {svg_backend or 'NOT FOUND'} ({tools.get(svg_backend or '') or 'n/a'})")
    print("LaTeX packages  :")
    for pkg, val in packages.items():
        print(f"  {pkg:18s}: {val or 'NOT FOUND'}")

    if sandbox_blocked:
        print(
            "\nNOTE: TeX Live was discovered on disk, but the terminal sandbox blocked reading texmf.cnf.\n"
            "      Rerun outside the sandbox (BypassSandbox: true)."
        )
        return 1

    if not tools.get("engine"):
        print(
            "\nMISSING TeX ENGINE: Could not find lualatex automatically.\n"
            "  - Windows: install TeX Live (https://tug.org/texlive/) or MiKTeX, or pass --tex-bin <path>\n"
            "  - macOS  : brew install --cask mactex-no-gui (or BasicTeX + tlmgr install tikz-feynman standalone)\n"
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
    engine_bin: str,
    tools: dict[str, str | None],
    env: dict[str, str],
    dpi: int,
    bg_mode: str,
    want_svg: bool,
    want_png: bool,
    keep_aux: bool,
) -> dict:
    assert theme in ("paper", "dark")
    suffix = "" if theme == "paper" else "_dark"
    job = f"{base_name}{suffix}"
    result: dict = {"theme": theme, "job": job, "files": {}, "backends": {}, "warnings": []}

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

        # 1. Compile PDF via LuaLaTeX / pdfLaTeX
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
                    "Rerun this command outside the sandbox (BypassSandbox: true)."
                )
            err_excerpt = extract_latex_errors(log_tmp)
            raise RuntimeError(
                f"{Path(engine_bin).name} compilation failed for {job} (exit {proc.returncode}).\n"
                f"LaTeX error excerpt:\n{err_excerpt}\n"
                f"stdout tail:\n{combined[-1200:]}"
            )

        out_pdf = out_dir / f"{job}.pdf"
        shutil.copy2(pdf_tmp, out_pdf)
        result["files"]["pdf"] = str(out_pdf)

        # 2. Export PNG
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

        # 3. Export SVG
        if want_svg:
            svg_tmp = tmp_dir / f"{job}.svg"
            ok, info = export_svg(pdf_tmp, driver_tex, job, svg_tmp, engine_bin, tools, env, tmp_dir)
            if ok:
                out_svg = out_dir / f"{job}.svg"
                shutil.copy2(svg_tmp, out_svg)
                result["files"]["svg"] = str(out_svg)
                result["backends"]["svg"] = info
            else:
                result["warnings"].append(info)

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render editable TikZ-Feynman diagrams to PDF, SVG, and PNG (paper + dark themes)."
    )
    parser.add_argument("input_tex", nargs="?", help="Path to standalone .tex or tikzpicture snippet .tex")
    parser.add_argument("--doctor", action="store_true", help="Auto-discover TeX/PNG/SVG toolchain and exit")
    parser.add_argument("--tex-bin", help="Explicit path to TeX binary directory (or lualatex executable)")
    parser.add_argument("--out-dir", help="Output directory (defaults to input file directory)")
    parser.add_argument("--name", help="Output base filename (defaults to input stem)")
    parser.add_argument(
        "--theme",
        choices=["paper", "dark", "both"],
        default="both",
        help="Color theme to render (default: both)",
    )
    parser.add_argument(
        "--bg",
        choices=["auto", "solid", "transparent"],
        default="auto",
        help="Background behavior: auto (paper=transparent PDF/white PNG, dark=solid #0D1117), or transparent",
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
    parser.add_argument("--no-svg", action="store_true", help="Skip SVG export")
    parser.add_argument("--no-png", action="store_true", help="Skip PNG export")
    parser.add_argument("--keep-aux", action="store_true", help="Keep LaTeX .log file in out-dir")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON summary")

    args = parser.parse_args()

    if args.doctor:
        return run_doctor(engine=args.engine, extra_tex_bin=args.tex_bin, as_json=args.json)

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

    themes = ["paper", "dark"] if args.theme == "both" else [args.theme]
    summary = {
        "source_tex": str(saved_tex),
        "engine": engine_bin,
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
                engine_bin=engine_bin,
                tools=tools,
                env=env,
                dpi=args.dpi,
                bg_mode=args.bg,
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
    else:
        print(f"Engine     : {summary['engine']}")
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
