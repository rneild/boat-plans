"""
Scoring engine — normalizes each criterion to 0–100 then applies weighted sum.
Missing criteria (value = 0 / null) are skipped; remaining weights redistributed.
"""


def _clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, float(v)))


def _get(boat, field):
    """Return float value or 0.0 if missing/null."""
    v = boat.get(field)
    try:
        return float(v) if v else 0.0
    except (TypeError, ValueError):
        return 0.0


def _score_comfort(boat, sanity=None):
    """Ted Brewer comfort ratio. Higher = better motion comfort at sea.
    0pts at 10, 50pts at 30, 100pts at 50+"""
    v = _get(boat, 'comfort_ratio')
    if v <= 0:
        return None
    if sanity and v > sanity.get('comfort_ratio_max', 80.0):
        return None  # bad data
    return _clamp((v - 10) / 40 * 100)


def _score_dlr(boat, sanity=None):
    """Displacement/Length ratio. Higher = heavier/more seaworthy offshore.
    0pts at 50, 50pts at 175, 100pts at 300+"""
    v = _get(boat, 'disp_len_ratio')
    if v <= 0:
        return None
    if sanity and v > sanity.get('disp_len_ratio_max', 600.0):
        return None  # bad data
    return _clamp((v - 50) / 250 * 100)


def _score_ballast(boat, sanity=None):
    """Ballast/Displacement ratio %. Higher = stiffer, better righting moment.
    0pts at 20%, 50pts at 32.5%, 100pts at 45%+"""
    v = _get(boat, 'bal_disp_ratio')
    if v <= 0:
        return None
    if sanity and v > sanity.get('bal_disp_ratio_max', 70.0):
        return None  # bad data
    return _clamp((v - 20) / 25 * 100)


def _score_sa_disp(boat, sweet_spot, sanity=None):
    """SA/D ratio — inverse parabola centered on sweet_spot (default 17.0).
    Penalises both overpowered racing boats and underpowered slugs.
    100pts at sweet_spot, ~88pts at ±2, ~52pts at ±4"""
    v = _get(boat, 'sa_disp_ratio')
    if v <= 0:
        return None
    if sanity and v > sanity.get('sa_disp_ratio_max', 50.0):
        return None  # bad data
    return _clamp(100.0 - ((v - sweet_spot) ** 2) * 3.0)


def _score_draft(boat):
    """Min draft in feet. Lower = better anchorage access.
    100pts at 4ft, 50pts at 6ft, 0pts at 8ft+.
    If no shoal option (min_draft=0), uses max_draft with 20pt penalty."""
    min_d = _get(boat, 'min_draft')
    max_d = _get(boat, 'max_draft')
    if min_d > 0:
        return _clamp((8.0 - min_d) / 4.0 * 100)
    elif max_d > 0:
        return _clamp((8.0 - max_d) / 4.0 * 100 - 20)
    return None


def _score_era(boat):
    """Production era. Newer = small bonus for build standards/materials.
    0pts at 1985, 50pts at 2002, 100pts at 2020+"""
    v = _get(boat, 'first_built')
    if v <= 0:
        return None
    return _clamp((v - 1985) / 35 * 100)


_SCORERS = {
    'comfort_ratio':  _score_comfort,
    'disp_len_ratio': _score_dlr,
    'bal_disp_ratio': _score_ballast,
    'sa_disp_ratio':  lambda b, ss=None, sn=None: _score_sa_disp(b, ss, sn),
    'min_draft':      _score_draft,
    'first_built':    _score_era,
}


def score_boat(boat, config):
    """
    Score a single boat record.

    Returns a dict:
      {
        'scores':          {criterion: 0–100 float},
        'weights_used':    {criterion: weight float},
        'final_score':     float (0–100, rounded to 1dp),
        'missing_criteria': [criterion, ...],
        'data_complete':   bool,
      }
    or None if no criteria could be scored.
    """
    weights = dict(config['scoring']['weights'])
    sweet_spot = float(config['scoring'].get('sa_disp_sweet_spot', 17.0))
    sanity = config['scoring'].get('sanity', {})

    criterion_scores = {}
    missing = []

    for criterion, scorer in _SCORERS.items():
        if criterion not in weights:
            continue
        if criterion == 'sa_disp_ratio':
            result = scorer(boat, sweet_spot, sanity)
        elif criterion in ('comfort_ratio', 'disp_len_ratio', 'bal_disp_ratio'):
            result = scorer(boat, sanity)
        else:
            result = scorer(boat)

        if result is not None:
            criterion_scores[criterion] = round(result, 1)
        else:
            missing.append(criterion)

    if not criterion_scores:
        return None

    # Redistribute weights for missing criteria
    active_weights = {c: weights[c] for c in criterion_scores}
    total_w = sum(active_weights.values())
    if total_w == 0:
        return None

    final_score = sum(
        criterion_scores[c] * w / total_w
        for c, w in active_weights.items()
    )

    # Coverage: fraction of original total weight that has data
    # Boats below the min_coverage threshold are flagged as unreliable
    min_coverage = float(config['scoring'].get('min_coverage', 0.50))
    coverage = total_w / sum(weights.values()) if weights else 0
    reliable = coverage >= min_coverage

    return {
        'scores': criterion_scores,
        'weights_used': active_weights,
        'final_score': round(final_score, 1),
        'missing_criteria': missing,
        'data_complete': len(missing) == 0,
        'coverage': round(coverage, 2),
        'reliable': reliable,
    }
