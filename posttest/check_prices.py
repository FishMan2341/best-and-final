"""Check every price in game/claims.json and labels/raises.csv against the filing text (not in git).

For each claim: the price is stated at the claim; every later step is stated after it, in order, near a matching date;
the signed price and signing date appear in the filing; and every OTHER dollar price that lies between the claim and the next
higher price, and is mentioned before that raise, is on the reviewed list below. The last test catches a missed step in between.

    python -m posttest.check_prices <locked filings> <exploration filings>
"""

import datetime as dt
import json
import os
import re
import sys

import pandas as pd

from best_and_final.build import read_gz
from best_and_final.diary import parse

# (first word of the company name, price): read by hand; not a new bid by this buyer
REVIEWED = {
    ("rouse", 18.5): "the company's ask, turned down",
    ("advancepierre", 40.75): "the company's ask",
    ("aquantia", 14.0): "another bidder",
    ("morgans", 2.5): "other bidders' ideas",
    ("morgans", 3.0): "another bidder, after signing",
    ("morgans", 2.75): "another bidder, after signing",
    ("sciclone", 11.48): "the group's own earlier, higher figure",
    ("sciclone", 12.0): "another bidder, after signing",
    ("electronics", 39.5): "another bidder, after signing",
    ("electronics", 38.85): "another bidder, after signing",
    ("spark", 105.0): "the rival's bid, same evening",
    ("berkshire", 1.35): "the company's ask",
    ("datto", 35.0): "the winning buyer",
    ("datto", 35.5): "the winning buyer",
    ("everbridge", 31.0): "the rival's bid",
    ("thorne", 10.15): "the rival's bid",
    ("thoughtworks", 4.35): "low end of a range the buyer said it would seek approval for, same day as $4.40",
}


def first_word(name):
    return re.sub(r"\W+$", "", name.split()[0]).lower()


def money(x):
    out = []
    for m in re.finditer(r"\$\s?(\d[\d,]*\.?\d*)(?!\S*\s*(?:million|billion))", x):
        s = m.group(1).replace(",", "").rstrip(".")
        if s:
            out.append(float(s))
    return out


def words(d):
    d = dt.date.fromisoformat(d)
    return f"{d:%B} {d.day}"


def check(name, sents, raw, sid, claim, steps, nxt, signed, signed_date):
    """steps: (date, price) after the claim, in order. Returns a list of problems."""
    bad = []
    before = [p for s, _, x in sents if s <= sid + 1 for p in money(x)]
    if claim not in before:
        bad.append(f"claim price {claim} not stated by the time of the claim")
    at, raise_sid = sid, None
    for d, p in steps:
        hits = [s for s, _, x in sents if s >= at and p in money(x)]
        same = [
            s
            for s, day, x in sents
            if s >= at and p in money(x) and (str(day) == d or any(words(d) in y for t, _, y in sents if s - 6 <= t <= s))
        ]
        if not hits:
            bad.append(f"step {p} not after the previous step")
            continue
        if not same:
            bad.append(f"step {p} found, but not near {d}")
        at = (same or hits)[0]
        if p == nxt and raise_sid is None:
            raise_sid = at
    end = raise_sid or max(s for s, _, _ in sents)
    top = nxt or signed * 1.6
    for s, day, x in sents:
        if sid < s <= end:
            for p in money(x):
                if claim * 1.0005 < p < top * 0.9995 and (first_word(name), p) not in REVIEWED:
                    bad.append(f"unreviewed price {p} at sentence {s} ({day})")
    flat = re.sub(r"\s+", " ", raw)
    if signed and signed not in money(flat):
        bad.append(f"signed price {signed} not in filing")
    if signed_date:
        d = dt.date.fromisoformat(signed_date)
        if f"{d:%B} {d.day}, {d.year}" not in flat:
            bad.append(f"signing date {signed_date} not in filing")
    return bad


def main(locked, explore):
    cache = {}

    def load(a):
        if a not in cache:
            p = os.path.join(locked, a + ".gz")
            raw = read_gz(p if os.path.exists(p) else os.path.join(explore, a + ".gz"))
            cache[a] = parse(a, raw)["sents"], raw
        return cache[a]

    n = 0
    G = {c["id"]: c for c in json.load(open("game/claims.json", encoding="utf-8"))}
    for r in pd.read_csv("game/check_anchors.csv").itertuples():
        c = G[r.id]
        steps = [(p["date"], p["price"]) for p in c["price_path"][1:] if p["event"] in ("raise", "lower", "first_signing")]
        S, raw = load(r.accession)
        bad = check(
            c["company"], S, raw, r.claim_sentence, c["price_then"], steps, c["next_higher_price"], c["signed_price"], c["signed_date"]
        )
        n += bool(bad)
        print("game", r.id, c["company"], "OK" if not bad else bad)
    for r in pd.read_csv("labels/raises.csv").itertuples():
        S, raw = load(r.acc)
        if pd.isna(r.next_price):  # "low $40s", no firm price
            continue
        nxt = float(r.next_price)
        bad = check(r.company, S, raw, r.claim_sentence, r.price, [(r.next_date, nxt)], nxt, r.signed_price, None)
        n += bool(bad)
        print("raise", r.company, r.buyer, r.price, "OK" if not bad else bad)
    print("entries with something to look at:", n)


if __name__ == "__main__":
    main(*sys.argv[1:])
