"""tests/unit/test_extrapolation.py"""
from impt.algorithms.extrapolation import StatisticalExtrapolator
from impt.models.mutant import ExecutionStatus
from tests.conftest import make_mutant


def test_wilson_ci_within_bounds():
    ext  = StatisticalExtrapolator(0.95)
    mutants = []
    for i in range(50):
        m = make_mutant()
        m.status = ExecutionStatus.KILLED if i % 3 != 0 else ExecutionStatus.SURVIVED
        mutants.append(m)
    result = ext.estimate(mutants)
    assert 0.0 <= result.lower_bound <= result.estimated_score <= result.upper_bound <= 1.0


def test_all_killed_gives_high_score():
    ext  = StatisticalExtrapolator()
    mutants = []
    for _ in range(30):
        m = make_mutant()
        m.status = ExecutionStatus.KILLED
        mutants.append(m)
    result = ext.estimate(mutants)
    assert result.estimated_score > 0.9


def test_empty_gives_zero():
    ext    = StatisticalExtrapolator()
    result = ext.estimate([])
    assert result.estimated_score == 0.0


def test_different_confidence_levels():
    mutants = []
    for i in range(50):
        m = make_mutant()
        m.status = ExecutionStatus.KILLED if i < 35 else ExecutionStatus.SURVIVED
        mutants.append(m)
    ext90  = StatisticalExtrapolator(0.90)
    ext99  = StatisticalExtrapolator(0.99)
    r90    = ext90.estimate(mutants)
    r99    = ext99.estimate(mutants)
    assert (r99.upper_bound - r99.lower_bound) >= (r90.upper_bound - r90.lower_bound)


# ── Estimated correlation from the Wilson interval (no exhaustive baseline) ──
from impt.algorithms.extrapolation import estimate_correlation


def _wilson(killed: int, total: int):
    mutants = []
    for i in range(total):
        m = make_mutant()
        m.status = ExecutionStatus.KILLED if i < killed else ExecutionStatus.SURVIVED
        mutants.append(m)
    return StatisticalExtrapolator(0.95).estimate(mutants)


def _agreement(s, e):
    return 1 - abs(s - e) / e


def test_estimated_correlation_matches_formula():
    r = _wilson(16, 20)                      # sample score 0.80
    est, low, high = estimate_correlation(r.sample_score, r.estimated_score,
                                          r.lower_bound, r.upper_bound)
    assert est == round(_agreement(0.8, r.estimated_score), 3)
    assert low == round(min(_agreement(0.8, r.lower_bound),
                            _agreement(0.8, r.upper_bound)), 3)
    assert high == 1.0                       # sample score lies inside the interval
    assert 0.0 <= low <= est <= high <= 1.0


def test_estimated_correlation_narrows_with_more_mutants():
    small = _wilson(16, 20)
    large = _wilson(160, 200)
    _, low_small, _ = estimate_correlation(small.sample_score, small.estimated_score,
                                           small.lower_bound, small.upper_bound)
    est, low_large, _ = estimate_correlation(large.sample_score, large.estimated_score,
                                             large.lower_bound, large.upper_bound)
    assert low_large > low_small
    assert est > 0.98


def test_estimated_correlation_handles_edge_cases():
    assert estimate_correlation(0.0, 0.0, 0.0, 0.0) is None       # nothing executed
    r = _wilson(30, 30)                                           # all killed
    est, low, high = estimate_correlation(r.sample_score, r.estimated_score,
                                          r.lower_bound, r.upper_bound)
    assert 0.0 <= low <= est <= high <= 1.0
    r = _wilson(0, 30)                                            # none killed
    est, low, high = estimate_correlation(r.sample_score, r.estimated_score,
                                          r.lower_bound, r.upper_bound)
    assert (est, low, high) == (0.0, 0.0, 0.0)
