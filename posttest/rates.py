"""POST-TEST: other ways to count the same labels. Uses only files in this repository.

    python -m posttest.rates posttest/rates.json
"""

import json
import sys

import numpy as np
import pandas as pd

from best_and_final.stats import boot, share_raised

DTYPE = {"acc": str}


def read():
    V = pd.read_csv("labels/verified_claims.csv", dtype=DTYPE)
    V["signed_buyer"] = V.signed_buyer.astype(bool)
    return V


def corrected(V):
    """Main labels with the known errors fixed (labels/corrections.csv)."""
    V = V.copy()
    for c in pd.read_csv("labels/corrections.csv", dtype=DTYPE).itertuples():
        m = (V.acc == c.acc) & (V.price.round(2) == round(c.price, 2)) & (V.buyer == c.buyer)
        assert m.sum() == 1, c.company
        if c.action == "drop":
            V = V[~m]
        else:
            V.loc[m, "y"] = 1
    return V


def missed():
    M = pd.read_csv("labels/net_misses.csv", dtype=DTYPE)
    return M.rename(columns={"raised": "y"}).assign(signed_buyer=True)


def rate(d, n=2000):
    m, lo, hi = boot(d, share_raised, n)
    return dict(raised=int(d.y.sum()), claims=len(d), deals=int(d.acc.nunique()), rate=m, low=lo, high=hi)


def year_weighted(S):
    """Claims weighted so that filing years count as in all 667 deals, read or not."""
    L = pd.read_csv("data/locked_deals_status.csv", dtype=DTYPE)
    mix = L.filingDate.str[:4].astype(int).value_counts(normalize=True)
    by = S.groupby(S.filed.astype(str).str[:4].astype(int)).y.agg(["sum", "size"])
    return by, mix, float((by["sum"] / by["size"] * mix).sum())


def raises():
    """The raised claims of the signed buyers, with sizes and days."""
    R = pd.read_csv("labels/raises.csv", dtype=DTYPE)
    R = R[R.signed_buyer.astype(bool)].copy()
    R["days"] = (pd.to_datetime(R.next_date) - pd.to_datetime(R.claim_date)).dt.days
    R["step_dollars"] = (R.next_price - R.price).round(2)
    R["step_percent"] = 100 * (R.next_price / R.price - 1)
    R["total_dollars"] = (R.signed_price - R.price).round(2)
    R["total_percent"] = 100 * (R.signed_price / R.price - 1)
    return R


def spread(x):
    return dict(median=float(np.median(x)), low=float(min(x)), high=float(max(x)))


def main(out):
    V = read()
    S, C = V[V.signed_buyer], corrected(V)
    CS, M = C[C.signed_buyer], missed()
    by_price = CS.sort_values(["acc", "price"])
    r = dict(status="POST-TEST: other ways to count, chosen after the locked test was scored")
    r["main_signed"] = rate(S)
    r["main_all_bidders"] = rate(V)
    r["corrected_signed"] = rate(CS)
    r["corrected_all_bidders"] = rate(C)
    r["corrected_signed_plus_missed"] = rate(pd.concat([CS, M]))
    r["corrected_all_bidders_plus_missed"] = rate(pd.concat([C, M]))
    r["corrected_signed_meridian_not_raised"] = rate(
        CS.assign(y=np.where(CS.company.str.startswith("MERIDIAN") & (CS.price == 34), 0, CS.y))
    )
    r["deals_with_any_raised"] = rate(CS.groupby("acc", as_index=False).y.max())
    r["first_claim_in_each_deal"] = rate(by_price.drop_duplicates("acc", keep="first"))
    r["last_claim_in_each_deal"] = rate(by_price.drop_duplicates("acc", keep="last"))
    by, mix, w = year_weighted(S)
    r["by_filing_year"] = {
        str(y): dict(raised=int(by["sum"][y]), claims=int(by["size"][y]), share_of_all_deals=float(mix[y])) for y in by.index
    }
    r["weighted_to_all_667_deals_by_year"] = w
    r["signed_lower_after_not_raised"] = int(((S.y == 0) & (S.signed_price < S.price * 0.9995)).sum())
    R = raises()
    r["raises"] = dict(
        claims=len(R),
        deals=int(R.acc.nunique()),
        next_step={k: spread(R["step_" + k]) for k in ("dollars", "percent")},
        to_signed_price={k: spread(R["total_" + k]) for k in ("dollars", "percent")},
        days=spread(R.days),
        within_7_days=int((R.days <= 7).sum()),
        before=R.before.value_counts().to_dict(),
    )
    with open(out, "w", newline="\n") as h:
        json.dump(r, h, indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
