"""Score the locked test once. Reads tables, frozen models and the hand-verified claims; writes JSON."""

import json
import os
import sys

import joblib
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

from .forecast import clean_path, predict, signed_offers
from .stats import boot, round_matched_gap, share_raised


def flag_verified(Z, V):
    """Mark offers whose price matches a hand-verified claim by the same side (signed or losing buyer)."""
    key = {(a, bool(w), round(p, 2)) for a, w, p in zip(V.acc, V.signed_buyer, V.price)}
    return [float((a, bool(w), round(p, 2)) in key) for a, w, p in zip(Z.acc, Z.win, Z.price)]


def share(d, n):
    out = dict(n=len(d), deals=int(d.acc.nunique()), raised=int(d.y.sum()))
    if len(d):
        out["share"] = boot(d, share_raised, n)
    return out


def gap(d, n):
    c, o = d[d.claim == 1], d[d.claim == 0]
    return dict(final=share(c, n), ordinary=share(o, n), round_matched_gap=boot(d, round_matched_gap, n))


def forecast(Z, model, n):
    Z = Z.copy()
    Z["full"], Z["base"] = predict(model, Z)
    auc = lambda c: lambda d: roc_auc_score(d.y, d[c])
    return dict(
        n=len(Z),
        deals=int(Z.acc.nunique()),
        baseline_auc=boot(Z, auc("base"), n),
        full_auc=boot(Z, auc("full"), n),
        gain=boot(Z, lambda d: roc_auc_score(d.y, d.full) - roc_auc_score(d.y, d.base), n),
        brier=dict(base=brier_score_loss(Z.y, Z.base), full=brier_score_loss(Z.y, Z.full)),
    )


def score(B, C, V, models, n=2000):
    """V: verified claims with columns acc, signed_buyer, price, kind, y (price raised), y_value."""
    S = V[V.signed_buyer.astype(bool)]
    L = V[~V.signed_buyer.astype(bool)]
    Zu = signed_offers(B, C)
    Zc = clean_path(Zu)
    lose = B[~B.win].reset_index(drop=True)
    r = dict(headline=dict(signed_buyers=share(S, n), all_buyers=share(V, n), losing_buyers=share(L, n)))
    r["headline"]["signed_buyers_any_value"] = share(S.assign(y=S.y_value), n)
    r["primary_matched"] = gap(Zc.assign(claim=flag_verified(Zc, V)), n)
    r["matched_uncleaned"] = gap(Zu.assign(claim=flag_verified(Zu, V)), n)
    r["matched_machine_flags"] = gap(Zc, n)
    r["forecast_cleaned"] = forecast(Zc, models["cleaned"], n)
    r["forecast_uncleaned"] = forecast(Zu, models["uncleaned"], n)
    diff = lambda d: d[d.kind == "REF"].y.mean() - d[d.kind == "BF"].y.mean()
    r["wording"] = {k: share(V[V.kind == k], n) for k in sorted(V.kind.unique())}
    r["wording"]["REF_minus_BF"] = boot(V, diff, n)
    r["losing_matched"] = gap(lose.assign(claim=flag_verified(lose, V)), n)
    return r


def main(tables, verified, models, out):
    B, C = (pd.read_parquet(os.path.join(tables, x + ".parquet")) for x in "BC")
    V = pd.read_csv(verified, dtype={"acc": str})
    r = score(B, C, V, joblib.load(models))
    with open(out, "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
