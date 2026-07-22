# Boat Research Framework — System Design

**Date**: 2026-03-01
**Status**: Draft v1.0
**Purpose**: Pacific offshore liveaboard boat selection — quantitative screener + AI-assisted research

---

## Data Constraints (Discovered)

The current `data/boatdata.json` was fetched with filters applied at source:
- **hull_type = mono only** (no catamarans in current dataset)
- **first_built >= 2000** (modern boats only — classic offshore designs excluded)
- **loa 35–52ft** (already roughly filtered)
- **736 total records** | 471 pass capsize < 2.0 | ~64 in target LOA 38–50ft range

> **Note**: Many highly-regarded offshore designs (Valiant 40, Pacific Seacraft 40, Hallberg-Rassy classics, Shannon, Westsail) are pre-2000 and absent. To include them, re-run `data/boatdata.ps1` with `first_built` filter removed. Catamaran data requires a separate query with `hull_type:cat`.

**Missing data rates:**

| Field            | Missing (value=0) | Impact       |
|------------------|-------------------|--------------|
| `capsize_ratio`  | 2 (0.3%)          | Negligible   |
| `comfort_ratio`  | 24 (3.3%)         | Low          |
| `disp_len_ratio` | 24 (3.3%)         | Low          |
| `bal_disp_ratio` | 61 (8.3%)         | Moderate     |

---

## Directory Structure

```
PRIVATE Boat Plans/
├── data/
│   └── boatdata.json              # Source: sailboatdata.com Algolia export
├── src/
│   ├── screener.py                # CLI entry point
│   ├── scoring.py                 # Scoring engine (normalization + weighting)
│   ├── filters.py                 # Hard filter logic
│   └── reporter.py                # Markdown report generation
├── config/
│   └── criteria.yaml              # User-editable weights, thresholds, filters
├── reports/
│   ├── shortlist.md               # Master ranked table (Phase 1 output)
│   └── cards/                     # Per-boat detail cards (top N)
├── prompts/
│   └── research_template.md       # Phase 2 research prompt template
├── design/
│   └── DESIGN.md                  # This file
└── CLAUDE.md
```

---

## Phase 1 — Quantitative Screener

### CLI Interface

```bash
python src/screener.py [--config config/criteria.yaml] [--top 30] [--cards 15]
```

Options:
- `--config` — path to criteria YAML (default: `config/criteria.yaml`)
- `--top N` — rows in shortlist table (default: 30)
- `--cards N` — generate per-boat card files for top N (default: 15)
- `--data` — path to JSON source (default: `data/boatdata.json`)

### Data Flow

```
boatdata.json
    │
    ▼
[filters.py] — Apply hard filters → rejected set (logged)
    │
    ▼
[scoring.py] — Score each boat on weighted criteria → scored records
    │
    ▼
[reporter.py] — Generate shortlist.md + cards/*.md
    │
    ▼
reports/shortlist.md
reports/cards/<boat_slug>.md
```

### Hard Filters (`filters.py`)

Applied sequentially; boats failing any filter are excluded with reason logged:

| Filter | Field | Condition | Reason |
|--------|-------|-----------|--------|
| LOA range | `loa` | 38.0 ≤ loa ≤ 50.0 | Outside target size |
| Capsize | `capsize_ratio` | csr < 2.0 (skip if csr = 0) | Unsafe offshore |
| Hull type | `hull_type` | in allowed list from config | Not target type |

### Scoring Engine (`scoring.py`)

Each criterion is independently normalized to 0–100, then multiplied by its weight. Final score = weighted sum (0–100).

#### Criterion Formulas

**`comfort_ratio`** — Ted Brewer comfort (higher = better motion at sea)
```
score = clamp((value - 10) / 40 * 100, 0, 100)
# 10 → 0pts  |  30 → 50pts  |  50+ → 100pts
```

**`disp_len_ratio`** — Displacement/Length ratio (higher = offshore seakeeping)
```
score = clamp((value - 50) / 250 * 100, 0, 100)
# 50 → 0pts  |  175 → 50pts  |  300+ → 100pts
```

**`bal_disp_ratio`** — Ballast ratio % (higher = stiffer, better righting moment)
```
score = clamp((value - 20) / 25 * 100, 0, 100)
# 20% → 0pts  |  32.5% → 50pts  |  45%+ → 100pts
# If value = 0 (missing): score = None, criterion skipped, weights redistributed
```

**`sa_disp_ratio`** — Sail area/displacement (sweet spot ~17 for offshore)
```
score = clamp(100 - ((value - 17.0) ** 2) * 3.0, 0, 100)
# 17 → 100pts  |  15 or 19 → 88pts  |  13 or 21 → 52pts
# Penalizes both overpowered (racing) and underpowered (slug)
```

**`min_draft`** — Minimum available draft in feet (lower = better anchorage access)
```
If min_draft > 0:  score = clamp((8.0 - min_draft) / 4.0 * 100, 0, 100)
If min_draft = 0:  use max_draft with 20pt penalty
# 4ft → 100pts  |  6ft → 50pts  |  8ft+ → 0pts
```

**`first_built`** — Production era (newer = small bonus for materials/standards)
```
score = clamp((year - 2000) / 20 * 100, 0, 100)
# 2000 → 0pts  |  2010 → 50pts  |  2020+ → 100pts
```

#### Missing Data Handling

- If a criterion value is 0 (missing), that criterion is **skipped** for that boat
- Remaining criteria weights are **redistributed proportionally** to sum to 100%
- Boats with >2 missing criteria are **flagged** in the report with `⚠ incomplete data`
- `capsize_ratio = 0` → boat **passes filter** (benefit of doubt) but flagged

#### Default Weights (`config/criteria.yaml`)

```yaml
scoring:
  weights:
    comfort_ratio:   0.25
    disp_len_ratio:  0.25
    bal_disp_ratio:  0.20
    sa_disp_ratio:   0.15
    min_draft:       0.10
    first_built:     0.05
```

Weights must sum to 1.0. User can adjust in YAML without touching code.

---

## Phase 1 Output Formats

### `reports/shortlist.md` — Master Ranked Table

```markdown
# Offshore Boat Shortlist — Pacific Liveaboard Scorer
Generated: 2026-03-01 | Config: config/criteria.yaml
Filters: LOA 38–50ft | Capsize <2.0 | hull: mono
Total in JSON: 736 | Post-filter: 471 | In LOA range: 64

## Ranked Results

| Rank | Boat | LOA | CSR | Comfort | D/L | Ballast% | SA/D | Score |
|------|------|-----|-----|---------|-----|----------|------|-------|
| 1 | Boat Name 40 | 40.0 | 1.71 | 42.1 | 298 | 41% | 16.8 | 87.3 |
...

## Eliminated by Hard Filters
- 2 boats: capsize_ratio ≥ 2.0
- N boats: outside LOA range
```

### `reports/cards/<boat_slug>.md` — Per-Boat Detail Card

```markdown
# Boat Name 40

**Overall Score**: 87.3 / 100  **Rank**: #1 of 64
**Sailboatdata.com**: [View record](permalink)

## Specifications
| Field | Value | Criterion Score | Weight |
|-------|-------|-----------------|--------|
| Comfort Ratio | 42.1 | 92/100 | 25% |
| D/L Ratio | 298 | 99/100 | 25% |
| Ballast Ratio | 41% | 84/100 | 20% |
| SA/D Ratio | 16.8 | 99/100 | 15% |
| Min Draft | 5.5ft | 63/100 | 10% |
| First Built | 2008 | 40/100 | 5% |

## Key Facts
- **Rig**: Cutter | **Hull**: Full keel | **Designer**: X | **Builder**: Y
- **LOA**: 40.0ft | **LWL**: 37.5ft | **Beam**: 12.8ft | **Displacement**: 18,500 lbs
- **CSR**: 1.71 ✓ | **Built**: 2006–present | **Number built**: 45

## Notes
[content field from sailboatdata.com]

## Research Status
- [ ] Qualitative research complete (see reports/research/<boat_slug>.md)
```

---

## Phase 2 — Qualitative Research Generator

### Overview

For each boat in the shortlist top N, Claude Code performs structured web research using a consistent template. This produces comparable, structured reports across all candidates.

### Research Prompt Template (`prompts/research_template.md`)

Used as context for Claude Code when researching each boat. Contains:

1. Boat specs (auto-filled from Phase 1 data)
2. Structured research questions (same for every boat)
3. Required output format

**Research sections** (consistent across all boats):

| Section | What we want |
|---------|--------------|
| Builder & Designer Reputation | Offshore capability, build quality history |
| Known Issues | Structural, osmotic, systems problems by year/hull |
| Offshore Track Record | Ocean passages, circumnavigations, blue-water evidence |
| Pacific Community | Popularity, owner groups, parts/service in Pacific ports |
| Market & Pricing | Typical asking price, resale liquidity |
| Liveaboard Suitability | Interior, storage, headroom, systems for 2+ year liveaboard |
| Summary Verdict | Recommended / Consider / Pass with rationale |

### Research Workflow

```bash
# User command pattern (Phase 2):
# In Claude Code chat, for each top candidate:
#   "Research the [Boat Name] using the template in prompts/research_template.md
#    and save the report to reports/research/<boat_slug>.md"
```

Or via a helper script that generates the prompt for each boat:

```bash
python src/generate_research_prompts.py --from reports/shortlist.md --top 10
# Outputs: prompts/research_<boat_slug>.md for each top boat
# Each file is a ready-to-paste prompt for Claude Code research session
```

### `reports/research/<boat_slug>.md` Output Structure

```markdown
# [Boat Name] — Research Report
Researched: YYYY-MM-DD | Sources: [list]

## Summary Verdict
**Recommendation**: Recommended / Consider / Pass
**Rationale**: 2–3 sentence summary

## Specs Reference
[Auto-filled from Phase 1 card]

## 1. Builder & Designer Reputation
...

## 2. Known Issues
...

## 3. Offshore Track Record
...

## 4. Pacific Community
...

## 5. Market & Pricing
...

## 6. Liveaboard Suitability
...

## Sources
- [link 1]
- [link 2]
```

---

## Configuration File (`config/criteria.yaml`)

```yaml
# Boat Research Framework — Scoring Configuration
# Edit weights and thresholds; run src/screener.py to regenerate reports

data:
  source: data/boatdata.json

filters:
  loa_min: 38.0
  loa_max: 50.0
  capsize_ratio_max: 2.0
  hull_types:
    - mono
    # - cat   # uncomment when catamaran data is added

scoring:
  # Weights must sum to 1.0
  weights:
    comfort_ratio:   0.25   # Ted Brewer comfort ratio
    disp_len_ratio:  0.25   # Displacement/Length ratio
    bal_disp_ratio:  0.20   # Ballast/Displacement ratio
    sa_disp_ratio:   0.15   # Sail Area/Displacement ratio (sweet spot)
    min_draft:       0.10   # Minimum draft (shoal option preferred)
    first_built:     0.05   # Production era (modernity bonus)

output:
  reports_dir: reports
  top_n: 30                 # Rows in shortlist table
  cards_n: 15               # Per-boat card files to generate
```

---

## Implementation Notes

- **Python 3.x** — standard library only (json, yaml via PyYAML, pathlib)
- **PyYAML** — only external dependency (`pip install pyyaml`)
- All paths relative to project root
- Reports overwritten on each run (deterministic output)
- Script prints summary to stdout: boats scored, filtered, top 5 preview

---

## Known Limitations & Future Work

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| JSON is mono-only, post-2000 | Misses classic offshore designs | Re-run boatdata.ps1 without year/hull filter |
| Scoring is purely quantitative | Ignores reputation, build quality | Phase 2 research fills this gap |
| No catamaran data yet | Can't compare to monohulls | Separate Algolia query needed |
| sailboatdata.com may have errors | Some ratios may be wrong | Cross-check top candidates manually |
| No listing price data | Can't filter by budget | Phase 3: YachtWorld integration |

---

## Open Questions for User

1. **Classic boats**: Do you want to re-fetch data without the `first_built >= 2000` filter to include Valiant 40, Pacific Seacraft, etc.?
2. **Catamarans**: Do you want a separate catamaran dataset for comparison?
3. **SA/D sweet spot**: 17.0 assumed for offshore — adjust if you prefer more or less performance bias?
4. **Ballast missing data**: 61 boats (8.3%) have no ballast data — skip criterion or assign a neutral 50/100?
5. **Budget filter**: Should budget be a hard filter or just informational at this stage?
