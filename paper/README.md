# Paper

**Constitutional Alignment: Steering Self-Improving LLM Societies with Convex Potentials**

- `main.tex` --- LaTeX source (manual bibliography, no BibTeX needed).
- `main.pdf` --- compiled 13-page draft.

Build (two passes for references and labels):

```powershell
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

The local MiKTeX installation is missing `microtype`; the preamble does not use it. If you have it
installed and want the typographic refinements, add `\usepackage{microtype}` after `\usepackage{enumitem}`
in `main.tex`.

The paper uses the results in `runs/` (not committed for size): the pilot, the survey, the eight direct
trajectories, the controller 2x2, the constant-crisis and replication runs, the first communication run,
and the convex potential. Phase A (communication x memory, 3 seeds) and the mid-run insertion are
described as running/planned at the draft date; update the results tables when those finish.
