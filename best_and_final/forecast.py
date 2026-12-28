"""Forecast whether the same buyer will offer more."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

BASE = ["k", "days_first", "days_start"]


def feats(d):
    """Inputs known on the day of the offer."""
    F = pd.DataFrame(index=d.index)
    for c in [
        "k",
        "nb",
        "ncomp_above",
        "last_raise",
        "cum_raise",
        "days_prev",
        "days_first",
        "days_start",
        "vs_other",
        "ask_gap",
        "nask",
        "rng",
        "cents",
    ] + [c for c in d if c.startswith("st_")]:
        F[c] = d[c].astype(float)
    for c in ["days_prev", "days_first", "days_start"] + [c for c in d if c.startswith("st_")]:
        F[c] = np.log1p(F[c].clip(lower=0))
    for c in ["last_raise", "cum_raise", "vs_other", "ask_gap"]:
        F[c] = F[c].clip(-0.5, 0.5)
    return F


def cv(d, cols, mk, reps=5):
    """Out-of-fold forecasts; a deal is never split across folds."""
    p = np.zeros(len(d))
    for s in range(reps):
        g = d.acc.map(
            {a: i for i, a in enumerate(np.random.default_rng(s).permutation(d.acc.unique()))}
        ).values
        for tr, te in GroupKFold(8).split(d, d.y, g):
            m = mk().fit(cols.iloc[tr], d.y.iloc[tr])
            p[te] += m.predict_proba(cols.iloc[te])[:, 1]
    return p / reps


def lr():
    return make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(C=0.1, max_iter=2000),
    )


def rf():
    return make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        RandomForestClassifier(400, min_samples_leaf=12, random_state=0, n_jobs=1),
    )


def collapse(g):
    """One offer per day, rising path only. Uses the signed price, so it is hindsight cleaning."""
    g = g.sort_values("sid")
    g = g[g.price <= g.D * 1.0005]
    g = g.groupby(g.date.fillna("x"), sort=False).tail(1)
    keep = []
    mx = 0
    for i, p in zip(g.index, g.price):
        if p > mx * 1.0005:
            keep.append(i)
            mx = p
    g = g.loc[keep].copy()
    g["k"] = range(1, len(g) + 1)
    pr = g.price.values
    g["last_raise"] = [np.nan] + list(pr[1:] / pr[:-1] - 1)
    g["cum_raise"] = pr / pr[0] - 1
    dts = list(g.date)
    f = lambda a, b: (a - b).days if a and b else np.nan
    g["days_prev"] = [np.nan] + [f(a, b) for a, b in zip(dts[1:], dts[:-1])]
    g["days_first"] = [f(a, dts[0]) for a in dts]
    return g


def signed_offers(B, C):
    """Offers by the buyer that signed, flagged when the finder saw a finality claim at that price."""
    key = set(zip(C.acc, C.who, C.price.round(2)))
    Z = B[B.win].reset_index(drop=True)
    Z["claim"] = [float((a, w, round(p, 2)) in key) for a, w, p in zip(Z.acc, Z.who, Z.price)]
    return Z


def clean_path(Z):
    return pd.concat([collapse(g) for _, g in Z.groupby("acc") if len(g)]).reset_index(drop=True)


def design(Z):
    return feats(Z).assign(c=Z.claim)


def fit(Z):
    G = design(Z)
    return dict(full=rf().fit(G, Z.y), baseline=lr().fit(G[BASE], Z.y), cols=list(G), base=BASE)


def predict(model, Z):
    G = design(Z).reindex(columns=model["cols"])
    return model["full"].predict_proba(G)[:, 1], model["baseline"].predict_proba(G[model["base"]])[:, 1]
