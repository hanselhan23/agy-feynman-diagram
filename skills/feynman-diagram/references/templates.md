# Verified Explicit-Coordinate TikZ-Feynman Templates

Copy any `\begin{tikzpicture}...\end{tikzpicture}` block below into `standalone_wrapper.tex` (between `% === DIAGRAM BODY START ===` and `% === DIAGRAM BODY END ===`) and adjust particle labels, angles, or coordinates.

---

## 1. QED $s$-Channel ($e^- e^+ \to \gamma^* \to \mu^- \mu^+$) with Momentum Arrows

```tex
\begin{tikzpicture}
  \begin{feynman}
    % Primary vertices (2.2 cm horizontal propagator)
    \vertex[dot] (v1) at (-1.1, 0) {};
    \vertex[dot] (v2) at ( 1.1, 0) {};

    % Symmetric 45-degree external legs (length 1.7 cm)
    \vertex (i1) at ($(v1) + ( 140:1.7)$) {$e^-$};
    \vertex (i2) at ($(v1) + (-140:1.7)$) {$e^+$};
    \vertex (f1) at ($(v2) + (  40:1.7)$) {$\mu^-$};
    \vertex (f2) at ($(v2) + ( -40:1.7)$) {$\mu^+$};

    \diagram* {
      (i1) -- [fermion, momentum={[arrow shorten=0.25]{$p_1$}}] (v1)
           -- [fermion, rmomentum={[arrow shorten=0.25]{$p_2$}}] (i2),
      (v1) -- [photon, edge label={$\gamma^*$}, momentum'={[arrow shorten=0.25]{$q$}}] (v2),
      (f2) -- [fermion, rmomentum'={[arrow shorten=0.25]{$k_2$}}] (v2)
           -- [fermion, momentum={[arrow shorten=0.25]{$k_1$}}] (f1),
    };
  \end{feynman}
\end{tikzpicture}
```

---

## 2. QED $u$-Channel Crossed Exchange (Demonstrating `feyn overpass`)

```tex
\begin{tikzpicture}
  \begin{feynman}
    \vertex[dot] (v1) at (0,  1.0) {};
    \vertex[dot] (v2) at (0, -1.0) {};

    \vertex (i1) at (-2.0,  1.3) {$e^-$};
    \vertex (i2) at (-2.0, -1.3) {$\gamma$};
    \vertex (f1) at ( 2.0,  1.3) {$\gamma$};
    \vertex (f2) at ( 2.0, -1.3) {$e^-$};

    \diagram* {
      (i1) -- [fermion] (v1) -- [fermion, edge label'={$e^-$}] (v2) -- [fermion] (f2),
      % Background crossing line first
      (i2) -- [photon] (v1),
      % Foreground crossing line with auto light/dark overpass break
      (v2) -- [feyn overpass, photon] (f1),
    };
  \end{feynman}
\end{tikzpicture}
```

---

## 3. QCD 1-Loop Quark–Gluon Vertex Correction (Clean Gluon Springs)

```tex
\begin{tikzpicture}
  \begin{feynman}
    \vertex[dot] (g0) at (-1.5,  0.0) {};
    \vertex[dot] (v1) at ( 0.3,  1.0) {};
    \vertex[dot] (v2) at ( 0.3, -1.0) {};

    \vertex (gin) at (-3.5,  0.0) {$g$};
    \vertex (qout) at ( 2.1,  1.5) {$q$};
    \vertex (qbar) at ( 2.1, -1.5) {$\bar{q}$};

    \diagram* {
      (gin) -- [gluon, momentum'={[arrow shorten=0.25]{$q$}}] (g0),
      (g0)  -- [fermion, edge label={$q$}] (v1) -- [fermion] (qout),
      (qbar) -- [fermion] (v2) -- [fermion, edge label={$\bar{q}$}] (g0),
      % Length = 2.0 cm >= 1.8 cm so gluon curls remain crisp
      (v1) -- [gluon, edge label={$g$}] (v2),
    };
  \end{feynman}
\end{tikzpicture}
```

---

## 4. 1-Loop Self-Energy / Vacuum Polarization (with Counterterm)

```tex
\begin{tikzpicture}
  \begin{feynman}
    \vertex (in)  at (-2.8, 0) {$\gamma$};
    \vertex[dot] (v1) at (-1.0, 0) {};
    \vertex[dot] (v2) at ( 1.0, 0) {};
    \vertex (out) at ( 2.8, 0) {$\gamma$};

    \diagram* {
      (in) -- [photon, momentum={[arrow shorten=0.25]{$q$}}] (v1),
      (v1) -- [fermion, half left, looseness=1.1, edge label={$f(k)$}] (v2),
      (v2) -- [fermion, half left, looseness=1.1, edge label={$f(k-q)$}] (v1),
      (v2) -- [photon] (out),
    };
  \end{feynman}
\end{tikzpicture}
```

---

## 5. $0\nu\beta\beta$ Light Majorana Neutrino Exchange (Standard Mass Mechanism)

Features clean quark/nucleon lines, symmetric $W^-$ wavy propagators, opposing Majorana arrows meeting at an explicit `masscross` (`×`) labeled $m_{\beta\beta}$, and outgoing $e^-$ legs:

```tex
\begin{tikzpicture}
  \begin{feynman}
    % Upper quark line (d -> u)
    \vertex (d1) at (-2.8,  2.1) {$d\,(n)$};
    \vertex[dot] (q1) at (-0.6,  2.1) {};
    \vertex (u1) at ( 2.6,  2.1) {$u\,(p)$};

    % Lower quark line (d -> u)
    \vertex (d2) at (-2.8, -2.1) {$d\,(n)$};
    \vertex[dot] (q2) at (-0.6, -2.1) {};
    \vertex (u2) at ( 2.6, -2.1) {$u\,(p)$};

    % Weak lepton vertices & Majorana mass insertion midpoint
    \vertex[dot]       (w1) at ( 0.4,  0.95) {};
    \vertex[masscross] (m)  at ( 0.4,  0.00) {};
    \vertex[dot]       (w2) at ( 0.4, -0.95) {};

    % Outgoing electrons (symmetric 25-degree angles)
    \vertex (e1) at ( 2.6,  1.25) {$e^-$};
    \vertex (e2) at ( 2.6, -1.25) {$e^-$};

    \diagram* {
      (d1) -- [fermion] (q1) -- [fermion] (u1),
      (d2) -- [fermion] (q2) -- [fermion] (u2),
      (q1) -- [boson, edge label'={$W^-$}] (w1),
      (q2) -- [boson, edge label={$W^-$}] (w2),
      % Opposing Majorana arrows meeting at the mass insertion cross (x)
      (m) -- [fermion, edge label={$\nu_M$}] (w1),
      (m) -- [fermion] (w2),
      (w1) -- [fermion] (e1),
      (w2) -- [fermion] (e2),
    };
  \end{feynman}
  % Place custom annotations AFTER \end{feynman} so TikZ positioning works cleanly
  \node[right=5pt of m] {$m_{\beta\beta}$};
\end{tikzpicture}
```

---

## 6. $0\nu\beta\beta$ Short-Range Dimension-9 EFT Effective Vertex (`blob`)

```tex
\begin{tikzpicture}
  \begin{feynman}
    \vertex[blob] (eff) at (0, 0) {};

    % Symmetric 6-fermion effective operator layout
    \vertex (d1) at (-2.3,  1.5) {$d$};
    \vertex (d2) at (-2.3, -1.5) {$d$};
    \vertex (u1) at ( 2.3,  1.8) {$u$};
    \vertex (e1) at ( 2.3,  0.65) {$e^-$};
    \vertex (e2) at ( 2.3, -0.65) {$e^-$};
    \vertex (u2) at ( 2.3, -1.8) {$u$};

    \diagram* {
      (d1) -- [fermion] (eff),
      (d2) -- [fermion] (eff),
      (eff) -- [fermion] (u1),
      (eff) -- [fermion] (e1),
      (eff) -- [fermion] (e2),
      (eff) -- [fermion] (u2),
    };
  \end{feynman}
  \node[below=6pt of eff] {$\mathcal{O}_9 / \Lambda^5$};
\end{tikzpicture}
```
