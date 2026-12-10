# Build the papers

Builds the official 2-page submission and the extended technical report. Each is compiled twice so
references and labels resolve. Requires `pdflatex` on PATH (MiKTeX or TeX Live).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_papers.ps1
```

Outputs:

- `paper/submission/short.pdf` (must remain exactly 2 pages)
- `paper/extended/main.pdf`

# Build the database

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_db.ps1
```

Builds `data/aiaf.sqlite` from `runs/` with `--full-detail` (all structured events, final creeds, selected
call bodies). Use `-Full` for the complete local database with every prompt; keep it out of Git.

See [docs/database.md](../docs/database.md) and [data/README.md](../data/README.md).
