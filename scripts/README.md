# Build the papers

Builds the official 2-page submission and the extended technical report. Each is compiled twice so
references and labels resolve. Requires `pdflatex` on PATH (MiKTeX or TeX Live).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_papers.ps1
```

Outputs:

- `paper/submission/short.pdf` (must remain exactly 2 pages)
- `paper/extended/main.pdf`
