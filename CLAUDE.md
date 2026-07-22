# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment

- **Platform**: Windows 11
- **Permitted shell commands**: `dir` and `powershell` (configured in `.claude/settings.local.json`)
- Use Unix-style paths when possible (forward slashes); fall back to PowerShell syntax when Windows-specific commands are needed.

## Project: Offshore Boat Research Framework

AI-assisted research tool for selecting a Pacific liveaboard passage-maker (38-50ft, two crew).

### Directory Structure

```
data/
  boatdata.json       -- Monohull source data (sailboatdata.com Algolia export, BOM-encoded UTF-8)
  catdata.json        -- Catamaran source data (run data/catdata.ps1 to generate)
  boatdata.ps1        -- PowerShell fetch script: monohulls, LOA 35-52, first_built >= 1985
  catdata.ps1         -- PowerShell fetch script: catamarans, LOA 35-55, first_built >= 1985

src/
  screener.py         -- CLI entry point: python src/screener.py [--top N] [--cards N]
  filters.py          -- Hard filter logic (LOA range, capsize ratio, hull type)
  scoring.py          -- Weighted normalized scoring engine (missing criteria skipped)
  reporter.py         -- Markdown report generator

config/
  criteria.yaml       -- User-editable weights, thresholds, filter parameters

reports/
  shortlist.md        -- Master ranked table (Phase 1 output)
  cards/              -- Per-boat detail cards (top N boats)
  research/           -- Phase 2 qualitative research reports (one per boat)

prompts/
  research_template.md  -- Template for Phase 2 research sessions

design/
  DESIGN.md           -- Architecture documentation
```

### Key Data Notes

- `data/boatdata.json` is UTF-8 with BOM (PowerShell `Out-File` quirk) -- load with `utf-8-sig`
- Current data is post-2000 monohulls only; re-run `data/boatdata.ps1` for 1985+ data
- Run `data/catdata.ps1` to fetch catamaran data before including cats in scoring

### Running the Screener

```bash
python src/screener.py                      # default config
python src/screener.py --top 50 --cards 25  # custom output size
```

Output: `reports/shortlist.md` + `reports/cards/*.md`

### Phase 2 Research Workflow

For each top-ranked boat, use the template at `prompts/research_template.md` to run a
structured Claude Code research session. Save output to `reports/research/<boat_slug>.md`.

### Scoring Criteria (offshore Pacific liveaboard)

| Criterion       | Weight | Notes                                     |
|-----------------|--------|-------------------------------------------|
| Comfort ratio   | 25%    | Ted Brewer; 30+ good, 38+ excellent       |
| D/L ratio       | 25%    | 175+ good, 300+ excellent offshore        |
| Ballast ratio   | 20%    | 35%+ preferred; missing = skipped         |
| SA/D ratio      | 15%    | Sweet spot ~17.0; inverted parabola score |
| Min draft       | 10%    | Lower = better anchorage access           |
| Production era  | 5%     | 1985 baseline; newer = small bonus        |

Missing criteria are skipped and weights redistributed proportionally.
