"""Intervals that resample whole deals, and round matching."""

import numpy as np
import pandas as pd


def boot(df, f, n=2000, seed=0):
    """Point estimate and 95% interval, resampling deals (column `acc`) with replacement."""
    rng = np.random.default_rng(seed)
    g = [x for _, x in df.groupby("acc")]
    v = []
    for _ in range(n):
        try:
            v.append(f(pd.concat([g[i] for i in rng.integers(0, len(g), len(g))])))
        except (ValueError, ZeroDivisionError):  # a resample with only one outcome class
            pass
    v = np.array([x for x in v if x == x])
    return float(f(df)), float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))


def share_raised(d):
    return d.y.mean()


def round_matched_gap(d):
    """Raised share of final-claimed offers minus ordinary offers in the same round (rounds 5+ pooled),
    weighted by the number of final-claimed offers in each round."""
    kk, cl = d.k.clip(upper=5), d.claim.astype(bool)
    n = d[cl].groupby(kk[cl]).size()
    o = d[~cl].groupby(kk[~cl]).y.mean()
    c = d[cl].groupby(kk[cl]).y.mean()
    w = (c - o).dropna()
    return float((w * n.reindex(w.index)).sum() / n.reindex(w.index).sum())
