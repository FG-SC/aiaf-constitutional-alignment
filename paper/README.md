# Papers and hackathon submission

**Constitutional Alignment: Steering Self-Improving LLM Societies with Convex Potentials**
Felipe Gabriel and Lays Rodrigues de Deus --- AI Alignment Hackathon in Brazil 2026, Track 1: Swarms and
multi-agent systems.

## Official submission

- [`submission/short.pdf`](submission/short.pdf) --- **official 2-page write-up** for the AIAF hackathon.
  Exactly 2 pages, self-contained: problem, testbed, results, controller, communication, convex potential,
  discussion, limitations, reproducibility, references.
- [`submission/short.tex`](submission/short.tex) --- LaTeX source.
- [`submission/video_script.md`](submission/video_script.md) --- 3-minute narration script (English, own
  voice, as required).

## Extended report

- [`extended/main.pdf`](extended/main.pdf) --- **13-page technical report**: full design rationale, pilot,
  survey, ABM, all controller replications, prompt appendix, 17 references.
- [`extended/main.tex`](extended/main.tex) --- LaTeX source.

## Hackathon rules (AI Alignment Foundation, Brazil 2026)

Official page: <https://aialignmentfoundation.org/hackathons/brazil-alignment-2026>.

- By **Saturday morning, December 12**, submit a **3-minute video** (narrated in English, in your own voice)
  and a **2-page write-up** describing the project and results.
- Judged on idea/novelty/relevance, soundness/execution, results, and clarity of communication.
- Teams of one to three; in person in Florianopolis or online.
- Track 1 (Swarms and multi-agent systems) is the track this project targets.

The 2-page limit includes everything in the write-up; the extended report is linked for depth, not part of
the official submission.

## Build

From the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_papers.ps1
```

Or manually (two passes each):

```powershell
cd paper\submission
pdflatex -interaction=nonstopmode -halt-on-error short.tex
pdflatex -interaction=nonstopmode -halt-on-error short.tex

cd ..\extended
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

The local MiKTeX installation is missing `microtype`; neither preamble uses it. If you have it installed
and want the typographic refinements, add `\usepackage{microtype}` after `\usepackage{enumitem}`.

The write-ups use the results in `runs/` (not committed for size): the pilot, the survey, the eight direct
trajectories, the controller 2x2, the constant-crisis and replication runs, the first communication run,
and the convex potential. Phase A (communication x memory, 3 seeds) and the mid-run insertion are
described as running/planned at the draft date; update the results tables when those finish.

## See also

- [AUTHORS.md](../AUTHORS.md) --- authors.
- [CITATION.cff](../CITATION.cff) --- citation metadata.
- [reports/README.md](../reports/README.md) --- curated results.
- [docs/README.md](../docs/README.md) --- technical documentation.
