#!/usr/bin/env python3
"""
Offshore Boat Screener -- Phase 1 of the Boat Research Framework.

Usage:
    python src/screener.py
    python src/screener.py --top 50 --cards 20
    python src/screener.py --config config/criteria.yaml

Reads boatdata.json (and optionally catdata.json), applies hard filters,
scores each boat on weighted offshore criteria, and writes Markdown reports.
"""

import argparse
import json
import os
import sys

try:
    import yaml
except ImportError:
    print("Error: PyYAML is required.  Run:  pip install pyyaml")
    sys.exit(1)

# Allow running from project root: python src/screener.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from filters import apply_filters
from scoring import score_boat
from reporter import generate_shortlist, generate_card


def load_config(path):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def load_json(path):
    if not path:
        return []
    if not os.path.exists(path):
        print(f"  [skip] {path} not found")
        return []
    with open(path, encoding='utf-8-sig') as f:
        data = json.load(f)
    records = data if isinstance(data, list) else []
    print(f"  Loaded {len(records):>4} records  <- {path}")
    return records


def main():
    parser = argparse.ArgumentParser(
        description='Score and rank offshore sailboats from sailboatdata.com JSON.'
    )
    parser.add_argument('--config', default='config/criteria.yaml',
                        help='Path to criteria YAML (default: config/criteria.yaml)')
    parser.add_argument('--top', type=int, default=None,
                        help='Rows in shortlist table (overrides config)')
    parser.add_argument('--cards', type=int, default=None,
                        help='Number of per-boat card files to generate (overrides config)')
    args = parser.parse_args()

    if not os.path.exists(args.config):
        print(f"Error: config file not found: {args.config}")
        sys.exit(1)

    config = load_config(args.config)

    if args.top is not None:
        config['output']['top_n'] = args.top
    if args.cards is not None:
        config['output']['cards_n'] = args.cards

    top_n   = config['output'].get('top_n', 40)
    cards_n = config['output'].get('cards_n', 20)
    out_dir = config['output'].get('reports_dir', 'reports')

    # --- Load data ---
    print("\n--- Loading data ---")
    mono_path = config['data'].get('mono_source', 'data/boatdata.json')
    cat_path  = config['data'].get('cat_source', '')
    all_boats = load_json(mono_path) + load_json(cat_path)
    print(f"  Total records: {len(all_boats)}")

    # --- Hard filters ---
    print("\n--- Applying filters ---")
    passed, rejected = apply_filters(all_boats, config)
    print(f"  Passed:   {len(passed)}")
    print(f"  Rejected: {len(rejected)}")

    # --- Scoring ---
    print("\n--- Scoring ---")
    scored     = []
    unscorable = 0
    incomplete = 0
    for boat in passed:
        result = score_boat(boat, config)
        if result is None:
            unscorable += 1
            continue
        if not result['data_complete']:
            incomplete += 1
        scored.append({'boat': boat, 'result': result})

    scored.sort(key=lambda x: x['result']['final_score'], reverse=True)
    print(f"  Scored:          {len(scored)}")
    print(f"  Incomplete data: {incomplete}  (scored on available criteria)")
    print(f"  Unscorable:      {unscorable}  (no usable data -- excluded)")

    config['_total_in_json'] = len(all_boats)

    # --- Reports ---
    print("\n--- Writing reports ---")
    shortlist_path = generate_shortlist(scored, config, rejected, out_dir)
    print(f"  Shortlist: {shortlist_path}")

    for rank, item in enumerate(scored[:cards_n], 1):
        card_path = generate_card(rank, item, out_dir)
        print(f"  Card #{rank:<3}  {card_path}")

    # --- Console preview (reliable boats only) ---
    reliable_scored = [x for x in scored if x['result'].get('reliable', True)]
    preview_n = min(15, len(reliable_scored))
    print(f"\n--- Top {preview_n} Results (reliable data only) ---")
    print(f"{'#':<4} {'Score':<7} {'Type':<5} {'LOA':<5} {'CSR':<5} {'Comfort':<8} {'D/L':<6}  Boat")
    print("-" * 80)
    for rank, item in enumerate(reliable_scored[:preview_n], 1):
        b = item['boat']
        r = item['result']
        flag    = "!" if not r['data_complete'] else " "
        hull    = (b.get('hull_type') or '?')[:4]
        loa     = b.get('loa', 0) or 0
        csr     = b.get('capsize_ratio', 0) or 0
        comfort = b.get('comfort_ratio', 0) or 0
        dlr     = b.get('disp_len_ratio', 0) or 0
        name    = (b.get('post_title') or '?')[:38]
        print(
            f"{rank:<4} {r['final_score']:<7.1f} {hull:<5} {loa:<5.1f} "
            f"{csr:<5.2f} {comfort:<8.1f} {dlr:<6.0f}  {flag} {name}"
        )

    low_cov_n = len(scored) - len(reliable_scored)
    if low_cov_n:
        print(f"\n  (+{low_cov_n} boats with <50% data coverage -- see shortlist.md low-data section)")

    print(f"\nDone.  Reports in: {out_dir}/")
    print(f"  {shortlist_path}")
    print(f"  {out_dir}/cards/  ({min(cards_n, len(reliable_scored))} files)")


if __name__ == '__main__':
    main()
