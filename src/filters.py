"""Hard filter logic — boats failing any filter are excluded before scoring."""


def apply_filters(boats, config):
    """
    Apply hard filters to a list of boat records.
    Returns (passed, rejected) where rejected is a list of (boat, [reasons]).
    """
    f = config.get('filters', {})
    loa_min = float(f.get('loa_min', 38.0))
    loa_max = float(f.get('loa_max', 50.0))
    csr_max = float(f.get('capsize_ratio_max', 2.0))
    hull_types = f.get('hull_types', ['mono', 'cat'])

    passed = []
    rejected = []

    for boat in boats:
        reasons = []

        loa = float(boat.get('loa') or 0)
        if loa <= 0 or not (loa_min <= loa <= loa_max):
            reasons.append(f"LOA {loa}ft outside {loa_min}–{loa_max}ft")

        csr = float(boat.get('capsize_ratio') or 0)
        if csr > 0 and csr >= csr_max:
            reasons.append(f"CSR {csr:.2f} >= {csr_max}")

        hull = str(boat.get('hull_type') or '')
        if hull_types and hull not in hull_types:
            reasons.append(f"Hull type '{hull}' not in allowed list")

        if reasons:
            rejected.append((boat, reasons))
        else:
            passed.append(boat)

    return passed, rejected
