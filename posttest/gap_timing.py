"""POST-TEST: how the round-matched gap (P1) changes when a claim must be dated by the day of the offer.

Needs the locked filings, tables and card key, which are not in git (they hold filing text).
Every hand-verified claim is dated by its earliest sentence.

    python -m posttest.gap_timing <filings> <tables> <card key csv> <out.json>
"""

import json
import os
import sys

import numpy as np
import pandas as pd

from best_and_final import forecast as f
from best_and_final.build import read_gz
from best_and_final.diary import parse
from best_and_final.score import flag_verified
from best_and_final.stats import boot, round_matched_gap


def claim_dates(filings, key):
    V = pd.read_csv("labels/verified_claims.csv", dtype={"acc": str, "cards": str})
    card = pd.read_csv("labels/pass1.csv").drop_duplicates("card").set_index("card").id
    K = pd.read_csv(key, dtype={"acc": str}).set_index("id")
    when = {
        a: {s: d for s, d, _ in parse(a, read_gz(os.path.join(filings, a + ".gz")))["sents"]} for a in V.acc.unique()
    }
    out = {}
    for r in V.itertuples():
        rows = [K.loc[card[int(c)]] for c in r.cards.split()]
        s = min(int(k.sid) for k in rows if k.acc == r.acc)
        out[(r.acc, bool(r.signed_buyer), round(r.price, 2))] = when[r.acc].get(s)
    return V, out


def count(d):
    return dict(offers=len(d), raised=int(d.y.sum()))


def by_round(D, final):
    k = D.k.clip(upper=5)
    return [
        dict(round="5+" if i == 5 else str(i), final=count(D[(k == i) & final]), other=count(D[(k == i) & ~final]))
        for i in range(1, 6)
    ]


def main(filings, tables, key, out, n=2000):
    V, first = claim_dates(filings, key)
    B, C = (pd.read_parquet(os.path.join(tables, x + ".parquet")) for x in "BC")
    Z = f.signed_offers(B, C)
    r = dict(status="POST-TEST: a check on P1, not a pre-registered result")
    for name, D in (("cleaned", f.clean_path(Z)), ("uncleaned", Z)):
        D = D.assign(claim=flag_verified(D, V)).reset_index(drop=True)
        t = [first.get((a, bool(w), round(p, 2))) for a, w, p in zip(D.acc, D.win, D.price)]
        late = np.array([bool(c and x and d and x > d) for c, x, d in zip(D.claim, t, D.date)])
        fin, rest = D[D.claim == 1], D[D.claim == 0]
        r[name] = dict(
            final=count(fin),
            other=count(rest),
            by_round=by_round(D, (D.claim == 1).values),
            final_said_by_offer_day=count(D[(D.claim == 1).values & ~late]),
            not_said_by_offer_day=count(D[(D.claim == 0).values | late]),
            called_final_only_on_a_later_day=int(late.sum()),
            as_published=boot(D, round_matched_gap, int(n)),
            later_claims_dropped=boot(D[~late], round_matched_gap, int(n)),
            later_claims_counted_as_ordinary=boot(D.assign(claim=np.where(late, 0.0, D.claim)), round_matched_gap, int(n)),
        )
    with open(out, "w", newline="\n") as h:
        json.dump(r, h, indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
