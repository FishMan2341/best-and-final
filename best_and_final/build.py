"""Build tables of deals, offers and claims from parsed diaries."""

import gzip
import os
import re
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from .claims import finals
from .diary import ANON, parse
from .offers import offers
from .text import clean

STAGE = {
    "draftma": r"(?:draft|mark-?up|revised (?:draft|version)|comments) (?:of|on|to) (?:the |a )?(?:\w+ )?(?:definitive )?merger agreement|draft merger agreement",
    "excl": "exclusiv",
    "dilig": "due diligence",
    "nda": "confidentiality agreement|non-?disclosure",
    "fair": "fairness opinion|render its opinion",
    "finan": "debt commitment|financing commitment|commitment letter",
}
STAGE = {k: re.compile(v, re.I) for k, v in STAGE.items()}


def one(a, t):
    """One filing -> (deal header, offer rows, claim rows). `a` is the accession number, `t` the text."""
    try:
        r = parse(a, t)
        H = {k: r.get(k) for k in ("acc", "name", "filed", "form", "bg", "ndates", "price", "pn", "pshare")}
        if not r["bg"]:
            return (H, [], [])
        out = clean(t[:400000].replace("\n", " "))
        H["xr"] = len(re.findall("exchange ratio", t, re.I))
        H["cvr"] = len(re.findall(r"contingent value right|\bCVRs?\b", t))
        H["spactxt"] = len(re.findall("trust account", t, re.I))
        H["goshop"] = len(re.findall("go-?shop", t, re.I))
        H["ngrp"] = bool(re.search("13e-3|going.private transaction", out, re.I))
        S = r["sents"]
        H["d0"] = next((d for _, d, _ in S if d), None)
        H["d1"] = max([d for _, d, _ in S if d], default=None)
        if not r["price"]:
            return (H, [], [])
        D = r["price"]
        ev = offers(r)
        fs = finals(r, ev)
        H["winner"] = r["winner"]
        H["n_anon"] = len({w for _, _, s in S for w in [m.group(0) for m in ANON.finditer(s)]})
        cum = {}
        run = {k: 0 for k in STAGE}
        for i, _, s in S:
            for k, rx in STAGE.items():
                run[k] += bool(rx.search(s))
            cum[i] = dict(run)
        bids = [e for e in ev if e["side"] == "bid" and e["who"] != "?"]
        asks = [e for e in ev if e["side"] == "ask"]
        rows = []
        for n, e in enumerate(bids):
            me = [x for x in bids[:n] if x["who"] == e["who"]]
            oth = [x for x in bids[:n] if x["who"] != e["who"]]
            later = [x["price"] for x in bids[n + 1 :] if x["who"] == e["who"]]
            mx = D if e["who"] == "WIN" else max(later, default=None)
            la = [x for x in asks if x["sid"] < e["sid"]]
            f = [
                x
                for x in fs
                if x["who"] == e["who"]
                and e["sid"] <= x["sid"] <= e["sid"] + 2
                and (x["price"] == e["price"])
            ]
            pr = [x["price"] for x in me] + [e["price"]]
            dd = lambda x: (e["date"] - x).days if e["date"] and x else np.nan
            row = dict(
                acc=a,
                sid=e["sid"],
                date=e["date"],
                who=e["who"],
                price=e["price"],
                low=e["low"],
                D=D,
                k=len(me) + 1,
                win=e["who"] == "WIN",
                y=int(mx is not None and mx > e["price"] * 1.0005),
                room=mx / e["price"] - 1 if mx else 0,
                nb=len({x["who"] for x in oth}) + 1,
                ncomp_above=len({x["who"] for x in oth if x["price"] > e["price"]}),
                last_raise=pr[-1] / pr[-2] - 1 if len(pr) > 1 else np.nan,
                prev_raise=pr[-2] / pr[-3] - 1 if len(pr) > 2 else np.nan,
                cum_raise=pr[-1] / pr[0] - 1,
                days_prev=dd(me[-1]["date"]) if me else np.nan,
                days_first=dd(me[0]["date"]) if me else 0,
                days_start=dd(H["d0"]),
                vs_other=e["price"] / max([x["price"] for x in oth]) - 1 if oth else np.nan,
                ask_gap=la[-1]["price"] / e["price"] - 1 if la else np.nan,
                nask=len(la),
                rng=int(e["low"] is not None),
                width=e["price"] / e["low"] - 1 if e["low"] else 0,
                final=int(bool(f)),
                cents=(
                    0
                    if abs(e["price"] % 1) < 1e-06
                    else 1 if abs(e["price"] * 2 % 1) < 1e-06 else 2 if abs(e["price"] * 4 % 1) < 1e-06 else 3
                ),
                pos=e["sid"] / len(S),
                **{"st_" + k: v for k, v in cum[e["sid"]].items()},
                s=e["s"]
            )
            rows.append(row)
        cl = []
        for x in fs:
            if x["price"] is None or x["who"] == "?":
                continue
            later = [
                b["price"]
                for b in bids
                if b["who"] == x["who"]
                and (b["sid"] > x["sid"] or (b["sid"] == x["sid"] and b["pos"] > x["mpos"] + 150))
            ]
            mx = D if x["who"] == "WIN" else max(later, default=None)
            cl.append(
                dict(
                    acc=a,
                    name=r["name"],
                    sid=x["sid"],
                    date=x["date"],
                    who=x["who"],
                    price=x["price"],
                    phrase=x["phrase"],
                    kind=x["kind"],
                    src=x["src"],
                    D=D,
                    later=mx,
                    y=int(mx is not None and mx > x["price"] * 1.0005),
                    s=x["s"],
                    ctx=" ".join((z for j, _, z in S if x["sid"] - 2 <= j <= x["sid"] + 1)),
                )
            )
        return (H, rows, cl)
    except Exception as e:
        return (dict(acc=a, err=repr(e)[:200]), [], [])


def read_gz(path):
    return gzip.open(path, "rt", encoding="utf-8", errors="replace").read()


def _job(path):
    return one(os.path.basename(path)[:-3], read_gz(path))


def cash_filter(H):
    """Keep deals with one clear all-cash price: no share exchange, no blank-cheque company."""
    ok = (H.pn >= 4) & H.price.between(0.5, 1500) & (H.xr <= 6) & (H.spactxt <= 5)
    return ok.fillna(False).astype(bool)


def build(paths, workers=4):
    with Pool(workers) as p:
        R = p.map(_job, sorted(paths), chunksize=8)
    H = pd.DataFrame([x[0] for x in R])
    B = pd.DataFrame([y for x in R for y in x[1]])
    C = pd.DataFrame([y for x in R for y in x[2]])
    if "err" not in H:
        H["err"] = None
    H["cash"] = cash_filter(H)
    ok = set(H[H.cash].acc)
    return H, B[B.acc.isin(ok)].reset_index(drop=True), C[C.acc.isin(ok)].reset_index(drop=True)


def main(docs, out):
    H, B, C = build([os.path.join(docs, f) for f in os.listdir(docs) if f.endswith(".gz")])
    os.makedirs(out, exist_ok=True)
    for n, d in (("H", H), ("B", B), ("C", C)):
        d.to_parquet(os.path.join(out, n + ".parquet"))
    print(
        "filings",
        len(H),
        "diaries",
        int((H.bg > 0).sum()),
        "cash deals",
        int(H.cash.sum()),
        "errors",
        int(H.err.notna().sum()),
    )
    print(
        "offers", len(B), "by signed buyer", int(B.win.sum()), "claims", len(C), "in deals", C.acc.nunique()
    )


if __name__ == "__main__":
    main(*sys.argv[1:3])
