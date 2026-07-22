"""Markdown report generation -- shortlist table and per-boat detail cards."""

import os
import re
from datetime import date


ALL_CRITERIA = [
    ('comfort_ratio',  'Comfort Ratio'),
    ('disp_len_ratio', 'D/L Ratio'),
    ('bal_disp_ratio', 'Ballast Ratio'),
    ('sa_disp_ratio',  'SA/D Ratio'),
    ('min_draft',      'Min Draft'),
    ('first_built',    'Production Era'),
]

TABLE_HEADER = [
    "| Rank | Boat | Hull | LOA | CSR | Comfort | D/L | Ballast% | SA/D | Data | Score |",
    "|------|------|------|-----|-----|---------|-----|----------|------|------|-------|",
]


def slugify(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')


def _raw_value(boat, criterion):
    """Human-readable raw value string for a criterion."""
    def g(f):
        v = boat.get(f)
        try:
            return float(v) if v else 0.0
        except (TypeError, ValueError):
            return 0.0

    if criterion == 'comfort_ratio':
        v = g('comfort_ratio')
        return f"{v:.1f}" if v else "---"
    if criterion == 'disp_len_ratio':
        v = g('disp_len_ratio')
        return f"{int(v)}" if v else "---"
    if criterion == 'bal_disp_ratio':
        v = g('bal_disp_ratio')
        return f"{v:.1f}%" if v else "---"
    if criterion == 'sa_disp_ratio':
        v = g('sa_disp_ratio')
        return f"{v:.1f}" if v else "---"
    if criterion == 'min_draft':
        min_d = g('min_draft')
        max_d = g('max_draft')
        if min_d > 0:
            return f"{min_d}ft"
        elif max_d > 0:
            return f"{max_d}ft (max only)"
        return "---"
    if criterion == 'first_built':
        v = g('first_built')
        return str(int(v)) if v else "---"
    return "---"


def _table_row(rank, item, rank_label=None):
    """Format one table row for the shortlist."""
    b = item['boat']
    r = item['result']
    name  = b.get('post_title', '?')
    hull  = b.get('hull_type', '?')
    loa   = b.get('loa', 0) or 0
    csr   = b.get('capsize_ratio', 0) or 0
    cft   = b.get('comfort_ratio', 0) or 0
    dlr   = b.get('disp_len_ratio', 0) or 0
    bal   = b.get('bal_disp_ratio', 0) or 0
    sa    = b.get('sa_disp_ratio', 0) or 0

    flag  = " !" if not r['data_complete'] else ""
    csr_s = f"{csr:.2f}" if csr else "---"
    cft_s = f"{cft:.1f}" if cft else "---"
    dlr_s = f"{int(dlr)}" if dlr else "---"
    bal_s = f"{bal:.1f}%" if bal else "---"
    sa_s  = f"{sa:.1f}" if sa else "---"
    cov_s = f"{int(r.get('coverage', 0) * 100)}%"
    r_lbl = rank_label if rank_label is not None else str(rank)

    return (
        f"| {r_lbl} | {name}{flag} | {hull} | {loa} | {csr_s} "
        f"| {cft_s} | {dlr_s} | {bal_s} | {sa_s} | {cov_s} | **{r['final_score']}** |"
    )


def generate_shortlist(scored_boats, config, rejected, output_dir):
    """Write reports/shortlist.md. scored_boats must be pre-sorted by score desc."""
    top_n      = config['output'].get('top_n', 40)
    filters    = config.get('filters', {})
    total_in_json = config.get('_total_in_json', '?')

    reliable = [x for x in scored_boats if x['result'].get('reliable', True)]
    low_cov  = [x for x in scored_boats if not x['result'].get('reliable', True)]

    lines = [
        "# Offshore Boat Shortlist -- Pacific Liveaboard Scorer",
        "",
        f"**Generated**: {date.today()}",
        f"**Filters**: LOA {filters.get('loa_min', '?')}-{filters.get('loa_max', '?')}ft"
        f" | Capsize <{filters.get('capsize_ratio_max', '?')}"
        f" | Hull: {', '.join(filters.get('hull_types', []))}",
        f"**Total in JSON**: {total_in_json}"
        f" | **Post-filter**: {len(scored_boats)}"
        f" | **Reliable scores**: {len(reliable)}"
        f" | **Low data (<50% coverage)**: {len(low_cov)}",
        "",
        "## Ranked Results (>=50% data coverage)",
        "",
        "> `Data` column = fraction of scoring weight with usable data.",
        "> `!` = one or more criteria missing but score still considered reliable.",
        "",
        *TABLE_HEADER,
    ]

    for rank, item in enumerate(reliable[:top_n], 1):
        lines.append(_table_row(rank, item))

    if low_cov:
        lines += [
            "",
            "---",
            "",
            f"## Low Data Coverage -- scores unreliable ({len(low_cov)} boats)",
            "",
            "> These boats had <50% of scoring criteria weight available.",
            "> Shown for completeness; research manually before relying on score.",
            "",
            *TABLE_HEADER,
        ]
        for rank, item in enumerate(low_cov, 1):
            lines.append(_table_row(rank, item, rank_label="?"))

    lines += [
        "",
        "---",
        "",
        "## Scoring Weights Used",
        "",
        "| Criterion | Weight |",
        "|-----------|--------|",
    ]
    for crit, label in ALL_CRITERIA:
        w = config['scoring']['weights'].get(crit, 0)
        lines.append(f"| {label} | {int(w * 100)}% |")

    lines += [
        "",
        "---",
        "",
        f"## Eliminated by Hard Filters ({len(rejected)} boats)",
        "",
    ]
    for boat, reasons in rejected:
        lines.append(f"- **{boat.get('post_title', '?')}**: {'; '.join(reasons)}")

    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, 'shortlist.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path


def generate_card(rank, item, output_dir):
    """Write reports/cards/<slug>.md for a single boat."""
    b = item['boat']
    r = item['result']

    name         = b.get('post_title', 'Unknown')
    slug         = slugify(name)
    loa          = b.get('loa', '?')
    lwl          = b.get('lwl', '?')
    beam         = b.get('beam', '?')
    disp         = b.get('displacement', 0) or 0
    csr          = b.get('capsize_ratio', 0) or 0
    min_d        = b.get('min_draft', 0) or 0
    max_d        = b.get('max_draft', 0) or 0
    first_built  = b.get('first_built', 0) or 0
    last_built   = b.get('last_built', 0) or 0
    number_built = b.get('number_built', 0) or 0
    designer     = b.get('designer_name', '?')
    builder      = b.get('builder_name', '?')
    permalink    = b.get('permalink', '')
    content      = (b.get('content') or '').strip()
    hull_type    = b.get('hull_type', '?')
    rig          = ', '.join(b.get('taxonomies', {}).get('rig', ['?']))
    hull_desc    = ', '.join(b.get('taxonomies', {}).get('hull', ['?']))

    built_range = str(first_built) if first_built else '?'
    if last_built > 0:
        built_range += f"-{last_built}"
    elif first_built:
        built_range += "-present"

    cov_pct = int(r.get('coverage', 0) * 100)
    reliable = r.get('reliable', True)

    lines = [
        f"# {name}",
        "",
        f"**Score**: {r['final_score']} / 100  |  **Rank**: #{rank}  |  **Type**: {hull_type}  |  **Data coverage**: {cov_pct}%",
    ]
    if permalink:
        lines.append(f"**Sailboatdata.com**: [{name}]({permalink})")
    if not reliable:
        lines += [
            "",
            "> LOW DATA WARNING: Score based on <50% of criteria weight. Use for reference only.",
        ]
    elif not r['data_complete']:
        lines += [
            "",
            f"> Missing data for: {', '.join(r['missing_criteria'])} -- score redistributed across available criteria.",
        ]

    lines += [
        "",
        "## Scoring Breakdown",
        "",
        "| Criterion | Raw Value | Score | Weight |",
        "|-----------|-----------|-------|--------|",
    ]

    total_active_w = sum(r['weights_used'].values()) or 1
    for crit, label in ALL_CRITERIA:
        raw = _raw_value(b, crit)
        if crit in r['scores']:
            w = r['weights_used'].get(crit, 0)
            pct = int(round(w / total_active_w * 100))
            lines.append(f"| {label} | {raw} | {r['scores'][crit]:.0f}/100 | {pct}% |")
        else:
            lines.append(f"| {label} | {raw} | *not scored* | --- |")

    lines += [
        "",
        "## Key Specifications",
        "",
        "| Field | Value |",
        "|-------|-------|",
        f"| LOA | {loa} ft |",
        f"| LWL | {lwl} ft |",
        f"| Beam | {beam} ft |",
    ]
    if disp:
        lines.append(f"| Displacement | {int(disp):,} lbs |")
    lines += [
        f"| Draft min / max | {min_d} ft / {max_d} ft |",
        f"| Capsize Ratio | {csr:.2f}{'  ok' if 0 < csr < 2.0 else ' (N/A for multihull)' if not csr else ''} |",
        f"| Rig | {rig} |",
        f"| Hull | {hull_desc} |",
        f"| Designer | {designer} |",
        f"| Builder | {builder} |",
        f"| Built | {built_range} |",
    ]
    if number_built > 0:
        lines.append(f"| Number Built | {number_built} |")

    if content:
        lines += [
            "",
            "## Notes (sailboatdata.com)",
            "",
            "```",
            content,
            "```",
        ]

    lines += [
        "",
        "## Research Status",
        "",
        f"- [ ] Qualitative research complete --> `reports/research/{slug}.md`",
    ]

    cards_dir = os.path.join(output_dir, 'cards')
    os.makedirs(cards_dir, exist_ok=True)
    path = os.path.join(cards_dir, f"{slug}.md")
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path
