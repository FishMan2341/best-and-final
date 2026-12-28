import numpy as np
import pandas as pd

from best_and_final.forecast import collapse
from best_and_final.score import flag_verified
from best_and_final.stats import boot, round_matched_gap, share_raised


def test_round_matching_removes_a_pure_round_effect():
    # Later rounds are raised less and hold more claims, but within a round claims change nothing.
    d = pd.DataFrame(
        [dict(acc=i, k=1, claim=i < 2, y=i % 2) for i in range(10)]
        + [dict(acc=i, k=2, claim=i < 18, y=0) for i in range(10, 20)]
    )
    assert abs(round_matched_gap(d)) < 1e-9
    assert d[d.claim].y.mean() < d[~d.claim].y.mean()


def test_interval_contains_estimate_and_uses_deals():
    d = pd.DataFrame(dict(acc=np.repeat(range(30), 4), y=np.repeat([0, 1, 1], 40)))
    m, lo, hi = boot(d, share_raised, 300)
    assert lo < m < hi
    assert hi - lo > 0.2  # clustering by deal: far wider than 120 independent rows would give


def test_collapse_keeps_a_rising_path():
    g = pd.DataFrame(dict(acc="a", sid=[1, 2, 3, 4], price=[10.0, 9.0, 11.0, 99.0], D=12.0, date=[None] * 4))
    g["date"] = pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-04"])
    assert collapse(g).price.tolist() == [10.0, 11.0]


def test_verified_flags_match_side_and_price():
    Z = pd.DataFrame(dict(acc=["a", "a", "b"], win=[True, False, True], price=[10.0, 10.0, 10.0]))
    V = pd.DataFrame(dict(acc=["a"], signed_buyer=[True], price=[10.004]))
    assert flag_verified(Z, V) == [1.0, 0.0, 0.0]
