"""POST-TEST CORRECTION of the forecast. Written after the locked test was scored and audited.

The frozen forecast has a leak: an offer was marked "called final" if the buyer called that price final on ANY day,
later days included. Here the mark needs a claim dated on or before the day of the offer. Models are refitted on the
exploration years only (2016-2021) and scored on the locked years (2022-2024). The frozen package is imported, not changed.

    python -m posttest.forecast_corrected <exploration tables> <locked tables> <out.json>
"""

import json
import os
import sys

import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

from best_and_final import forecast as f
from best_and_final.stats import boot


def same_day_flags(Z, C):
    """Keep `claim` only where the first claim at that price is dated on or before the offer. No date, no mark."""
    first = {}
    for a, w, p, d in zip(C.acc, C.who, C.price.round(2), C.date):
        if pd.notna(d):
            k = (a, w, p)
            first[k] = min(first.get(k, d), d)
    Z = Z.reset_index(drop=True)
    keep = []
    for c, a, w, p, d in zip(Z.claim, Z.acc, Z.who, Z.price, Z.date):
        t = first.get((a, w, round(p, 2)))
        keep.append(float(bool(c) and t is not None and pd.notna(d) and t <= d))
    return Z.assign(claim=keep)


def load(folder, cleaned):
    B, C = (pd.read_parquet(os.path.join(folder, x + ".parquet")) for x in "BC")
    Z = f.signed_offers(B, C)
    Z = f.clean_path(Z) if cleaned else Z
    return Z.reset_index(drop=True), same_day_flags(Z, C)


def compare(explore, locked, n):
    A, X = f.design(explore), f.design(locked)
    X = X.reindex(columns=A.columns)
    said = f.BASE + ["c"]
    P = locked[["acc", "y"]].copy()
    for name, cols, make in (
        ("baseline", f.BASE, f.lr),
        ("rule_baseline_plus_said_final", said, f.lr),
        ("all_inputs_logistic", list(A), f.lr),
        ("all_inputs_forest", list(A), f.rf),
    ):
        P[name] = make().fit(A[cols], explore.y).predict_proba(X[cols])[:, 1]
    names = [c for c in P if c not in ("acc", "y")]
    auc = lambda c: lambda d: roc_auc_score(d.y, d[c])
    gain = lambda a, b: lambda d: roc_auc_score(d.y, d[a]) - roc_auc_score(d.y, d[b])
    r = dict(offers=len(P), deals=int(P.acc.nunique()), raised=int(P.y.sum()))
    r["auc"] = {c: boot(P, auc(c), n) for c in names}
    r["brier"] = {c: brier_score_loss(P.y, P[c]) for c in names}
    r["gain_over_baseline"] = {c: boot(P, gain(c, names[0]), n) for c in names[1:]}
    r["gain_over_rule"] = {c: boot(P, gain(c, names[1]), n) for c in names[2:]}
    return r


def simple_table(Z):
    """The rule as a table: share raised, by round and by whether the price had been called final that day."""
    k = Z.k.clip(upper=5)
    return [
        dict(round=("5+" if i == 5 else str(i)), said_final=bool(c), offers=len(g), raised=int(g.y.sum()))
        for (i, c), g in Z.groupby([k, Z.claim])
    ]


def main(explore, locked, out, n=2000):
    r = dict(status="POST-TEST CORRECTION: made after the locked test was scored and audited, not a pre-registered result")
    for name, cleaned in (("cleaned", True), ("uncleaned", False)):
        (_, a), (raw, b) = load(explore, cleaned), load(locked, cleaned)
        r[name] = compare(a, b, int(n))
        r[name]["marks"] = dict(frozen=int(raw.claim.sum()), dated_by_offer_day=int(b.claim.sum()))
        r[name]["simple_table"] = simple_table(b)
    with open(out, "w", newline="\n") as h:
        json.dump(r, h, indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
