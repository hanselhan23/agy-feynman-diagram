# Publication Feynman Diagram Conventions (APS / PRD / JHEP / RMP)

This reference defines the strict visual, geometric, and physics rules enforced by the `feynman-diagram` skill.

---

## 1. Complete Particle Line-Type Table

Use exact `tikz-feynman` edge styles (all styled to `0.8pt` monochrome `feynfg` in `standalone_wrapper.tex`):

| Particle / Propagator | TikZ-Feynman Style | Notes & Best Practice |
|---|---|---|
| Charged fermion / quark ($e^-, \mu^-, q, \nu$) | `fermion` | Arrow points from start → end (along fermion flow). |
| Anti-fermion ($e^+, \bar{q}, \bar{\nu}$) | `anti fermion` | Arrow points from end → start (against time for left→right legs). |
| Majorana fermion (symmetric double arrow) | `majorana` / `anti majorana` | Or split at explicit `masscross` midpoint vertex `(m)` for $0\nu\beta\beta$ (preferred: cleaner `×` placement). |
| Photon ($\gamma$), $Z^0$, neutral gauge boson | `photon` or `boson` | Min length `>= 1.6 cm`; tune `amplitude=2.4pt, segment length=6pt` on shorter internal legs. |
| Charged vector boson ($W^\pm$) | `boson` (or `charged boson`) | Standard PRD/RMP convention uses plain wavy `boson` labeled `$W^-$` or `$W^+$`; use `charged boson` when explicit charge flow arrow is needed. |
| Gluon ($g$) | `gluon` | Min length `>= 1.8 cm`! On curved loops (`half left`), verify coil orientation visually; swap endpoint order + `half right` if coils invert inward awkwardly. |
| Neutral scalar / Higgs ($H, \phi, \pi^0$) | `scalar` | Clean dashed line. |
| Charged scalar ($H^\pm, \pi^\pm, \tilde{\ell}$) | `charged scalar` | Dashed line with centered arrow. |
| Faddeev-Popov ghost ($c, \bar{c}$) | `ghost` / `anti ghost` | Dotted line with arrow. |
| Plain line (unoriented fermion / spectator) | `plain` | Use for spectator quarks or Majorana lines without helicity arrows. |
| Hadron / nucleon / nucleus ($n, p, {}^{100}\text{Mo}$) | `feyn double` (custom) | Double line whose interior gap uses `feynbg` (auto-adapts in dark mode!). Add `postaction={decorate, ...}` or adjacent arrow if direction needed. |
| Non-planar crossing (foreground line) | `feyn overpass, <line style>` | Draws a `3.4pt` halo in `feynbg` underneath so the crossing is unambiguous in both light and dark modes. |

---

## 2. Standard Vertex & Insertion Node Table

Always append `{}` after styled vertices (e.g., `\vertex[dot] (v1) at (0,0) {};`) so TikZ-Feynman renders the symbol cleanly without swallowing labels.

| Physics Meaning | Vertex Syntax | Visual Appearance |
|---|---|---|
| Bare standard-model vertex (no dot) | `\vertex (v1) at (0,0);` | Clean line intersection (common in JHEP/PRD tree diagrams). |
| Highlighted / interaction vertex | `\vertex[dot] (v1) at (0,0) {};` | Crisp filled circle (`3.6pt`, `feynfg`). |
| Effective / BSM / nuclear matrix element (hatched) | `\vertex[blob] (v1) at (0,0) {};` | Circle filled with `feynblobfill` + `45°` hatching in `feynfg!45`. |
| Effective vertex (modern flat shaded) | `\vertex[shaded blob] (v1) at (0,0) {$\mathcal{O}_9$};` | Clean shaded circle that can cleanly hold a short operator symbol. |
| Majorana mass insertion / chirality flip ($m_{\beta\beta}, m_f$) | `\vertex[masscross] (m) at (0,0) {};` | Sharp bare `×` (`45°` crossed strokes, no enclosing circle). |
| Counterterm / UV renormalization / EFT insertion | `\vertex[crossed dot] (ct) at (0,0) {};` | Circle with `×` inside (`⊗`), filled with `feynbg`. |
| Tree / dressed open vertex | `\vertex[empty dot] (v1) at (0,0) {};` | Open circle filled with `feynbg` so lines do not bleed through. |
| Square vertex (e.g., distinct coupling $\lambda'$) | `\vertex[square dot] (v1) at (0,0) {};` | Filled square (`4.2pt`, `feynfg`). |

---

## 3. Geometry, Angles, and Label Discipline

1. **Standard coordinate grid**:
   - Place the primary interaction center at `(0,0)` or symmetric `(±L, 0)` (e.g., `(-1.0, 0)` and `(1.0, 0)` for an $s$-channel propagator of length `2.0 cm`).
   - External slanted legs: prefer **exact geometric angles** (`±35°`, `±45°`, `±60°`) via polar offsets `($(v1)+(140:1.6)$)` or clean Cartesian pairs (`(-2.3, 1.1)` / `(-2.3, -1.1)`).
   - Keep external endpoint labels at `inner sep=3pt` or slightly offset with explicit `\node[left=2pt of i1]` placed **after `\end{feynman}`** (inside `\begin{tikzpicture}`) if a label is wide (e.g., `${}^{100}\text{Mo}$` or `$\bar{\nu}_e$`). **Gotcha**: `tikz-feynman` overrides TikZ's `right=` / `below=` keys *inside* `\begin{feynman}`, so always place custom `\node[right=5pt of m]` annotations **after `\end{feynman}`** (all vertex names remain in scope inside `tikzpicture`).
2. **Label side rule (`edge label` vs `edge label'`)**:
   - `edge label={...}` places text to the **left** of the directed edge vector `a -> b`.
   - `edge label'={...}` places text to the **right** of the directed edge vector `a -> b`.
   - Always place labels on the **outside** of loops and acute angles, never wedged inside a tight vertex corner!
3. **Momentum arrows (`momentum` / `momentum'`)**:
   - Use `momentum=[arrow shorten=0.25]{$p_1$}` or `momentum'=[arrow shorten=0.25]{$p_2$}` so momentum arrows sit cleanly parallel to the propagator without touching vertices.
   - Never put both `edge label` and `momentum` on the same side of an edge! Put `edge label` on one side and `momentum'` on the opposite side (or put particle labels at external endpoints and momentum arrows along the legs).
4. **Loop curves**:
   - Use `half left` / `half right` for semicircular loops (1-loop self-energy / vacuum polarization), and `quarter left` / `quarter right` or `bend left=35` for gentle arcs (e.g. penguin / box / vertex corrections).
   - Add `looseness=1.15` when a `gluon` or `photon` arc needs extra breathing room for clean curls/waves.

---

## 4. Dark Mode Monochrome Rules

The template uses semantic color tokens switched by `\iffeyndark`:

| Token | Paper (`paper`) | Dark (`dark`) | Purpose |
|---|---|---|---|
| `feynfg` | `#000000` | `#E6EDF3` | Lines, arrows, dots, text, math |
| `feynbg` | `#FFFFFF` | `#0D1117` | Page fill (dark), overpass halo, empty-dot & double-line interior |
| `feynblobfill` | `#EBEBEB` | `#21262D` | Soft background inside effective blobs |
| `feynmuted` | `#333333` | `#9EA7B3` | Momentum arrows and secondary annotations |

**Strict rule**: Never write `[black]` or `[white]` inside a diagram body. Always use `feynfg` / `feynbg` / `feynmuted` if a custom `\draw` or `\node` needs an explicit color.
