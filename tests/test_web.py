"""Ties web/*.json to the labels. Counts are recomputed here from the CSV files, not taken from the build script."""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "web").glob("*.json")}
csv = lambda p: pd.read_csv(ROOT / p, dtype={"acc": str, "accession": str})
V = csv("labels/verified_claims.csv")
S = V[V.signed_buyer]
LINK = re.compile(r"https://www\.sec\.gov/Archives/edgar/data/\d+/(\d{18})/")


def every_string(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from every_string(v)
    elif isinstance(x, list):
        for v in x:
            yield from every_string(v)
    elif isinstance(x, str):
        yield x


def test_web_files_match_a_fresh_build(monkeypatch):
    monkeypatch.chdir(ROOT)
    from posttest.build_web import build

    assert json.loads(json.dumps(build())) == WEB


def test_headline_comes_from_the_labels():
    h = WEB["summary"]["headline"]
    assert (h["raised"], h["claims"], h["deals"]) == (S.y.sum(), len(S), S.acc.nunique()) == (26, 110, 92)
    assert h["rate_pct"] == round(100 * S.y.mean(), 1)
    t = WEB["summary"]["main_sentence"]
    assert "In 92 all-cash" in t and "110 times" in t and "after 26 of them" in t and "15% to 32%" in t
    assert (round(h["low_pct"]), int(h["high_pct"])) == (15, 32)


def test_definitions_recount():
    fix = csv("labels/corrections.csv")
    C = V.copy()
    for r in fix.itertuples():
        m = (C.acc == r.acc) & (C.price == r.price) & (C.buyer == r.buyer)
        assert m.sum() == 1
        if r.action == "drop":
            C = C[~m]
        else:
            C.loc[m, "y"] = 1
    W, M = C[C.signed_buyer], csv("labels/net_misses.csv")
    last = W.loc[W.groupby("acc").price.idxmax()]
    first = W.loc[W.groupby("acc").price.idxmin()]
    want = {
        "Winning buyer, main count": (S.y.sum(), len(S)),
        "Winning buyer, known label errors fixed": (W.y.sum(), len(W)),
        "Winning buyer, plus ten claims we first missed": (W.y.sum() + M.raised.sum(), len(W) + len(M)),
        "All bidders, main count": (V.y.sum(), len(V)),
        "All bidders, known label errors fixed": (C.y.sum(), len(C)),
        "Deals with any final price raised": (W.groupby("acc").y.max().sum(), W.acc.nunique()),
        "First final price in each deal": (first.y.sum(), len(first)),
        "Last final price in each deal": (last.y.sum(), len(last)),
    }
    got = {w["name"]: (w["raised"], w["out_of"]) for w in WEB["definitions"]["ways"]}
    assert got == want
    for w in WEB["definitions"]["ways"]:
        assert w["rate_pct"] == pytest.approx(100 * w["raised"] / w["out_of"], abs=0.051)
        assert w["low_pct"] < w["rate_pct"] < w["high_pct"]


def test_wording_and_years_recount():
    for row, kind in zip(WEB["wording"]["rows"], ("BF", "REF")):
        d = V[V.kind == kind]
        assert (row["raised"], row["claims"]) == (d.y.sum(), len(d))
    for r in WEB["definitions"]["by_filing_year"]:
        d = S[S.filed.astype(str).str[:4] == str(r["year"])]
        assert (r["raised"], r["claims"]) == (d.y.sum(), len(d))


def test_coverage_recount():
    L = csv("data/locked_deals_status.csv")
    c = WEB["coverage"]
    assert c["deals_listed"] == len(L) == c["read"] + c["skipped"] + c["not_in_copy"]
    assert (c["read"], c["skipped"], c["not_in_copy"]) == tuple((L.status == s).sum() for s in ("fetched", "over cap", "not in mirror"))
    assert c["skipped"] == c["skipped_likely_stock_deals"] + c["skipped_other"]
    may = L[L.filingDate.str.startswith("2023-05")]
    assert f"({(may.status == 'fetched').sum()} of {len(may)} read)" in c["gaps"]
    assert not (L[L.filingDate.between("2023-01-01", "2023-03-31")].status == "fetched").any()


def test_raises_match_the_raised_labels():
    key = lambda d, p: sorted(zip(d.acc, d[p].round(2)))
    R = csv("labels/raises.csv")
    assert key(R, "price") == key(V[V.y == 1], "price")
    w = WEB["raises"]
    assert sorted((r["accession"], r["price_called_final"]) for r in w["rows"]) == key(S[S.y == 1], "price")
    assert (w["claims"], w["deals"]) == (len(w["rows"]), len({r["accession"] for r in w["rows"]})) == (26, 20)
    signed = {(a, round(p, 2)): q for a, p, q in zip(S.acc, S.price, S.signed_price)}
    for r in w["rows"]:
        assert r["price_called_final"] * 1.0005 < r["next_price"] <= r["signed_price"] * 1.0005
        assert r["signed_price"] == signed[(r["accession"], r["price_called_final"])]
        days = (pd.Timestamp(r["next_price_date"]) - pd.Timestamp(r["claim_date"])).days
        assert r["days_to_raise"] == days >= 0
        assert r["step_dollars"] == pytest.approx(r["next_price"] - r["price_called_final"], abs=1e-6)
    med = lambda k: pd.Series([r[k] for r in w["rows"]]).median()
    assert w["days"]["median"] == med("days_to_raise")
    assert w["first_step"]["dollars"]["median"] == pytest.approx(med("step_dollars"))
    assert w["up_to_signed_price"]["percent"]["median"] == pytest.approx(med("total_pct"), abs=0.06)
    assert sum(b["claims"] for b in w["what_came_before"]) == 26


def test_signed_lower_list():
    low = S[(S.y == 0) & (S.signed_price < S.price * 0.9995)]
    got = {(r["called_final"], r["signed_price"]) for r in WEB["raises"]["signed_lower"]}
    assert got == set(zip(low.price, low.signed_price)) and len(got) == 7


def test_game_claims_are_consistent():
    W = WEB["claims"]
    G = W["claims"]
    assert len(G) == 39 and [c["id"] for c in G] == list(range(1, 40))
    assert sum(c["outcome"] == "raised" for c in G) == 18 and "18 were raised" in W["notice"]
    for c in G:
        P = c["price_path"]
        assert P[0] == dict(date=c["date"], price=c["price_then"], event="claim")
        assert [p["date"] for p in P] == sorted(p["date"] for p in P), c["company"]
        up = [p["price"] for p in P[1:] if p["event"] == "raise" and p["price"] > c["price_then"] * 1.0005]
        assert c["outcome"] == ("raised" if up else "not raised")
        assert c["next_higher_price"] == (up[0] if up else None)
        assert bool(up) == (c["before_the_raise"] is not None)
        if c["signed_by_this_buyer"]:
            assert dict(date=c["signed_date"], price=c["signed_price"], event="signed") in P
        assert LINK.fullmatch(c["filing"]["url"])[1] == c["filing"]["accession"].replace("-", "")
        assert c["filing"]["section"].startswith("Background of the ")
        assert c["wording_strength"] in ("called_final", "would_not_go_higher", "other")
        assert (c["set"] == "not_featured") == (c["not_featured_because"] is not None)
    by = {c["company"]: c for c in G}
    assert (by["Everbridge"]["next_higher_price"], by["Everbridge"]["signed_price"]) == (32.0, 35.0)
    assert (by["Catalent"]["next_higher_price"], by["Catalent"]["signed_price"]) == (63.0, 63.5)
    assert by["Taubman Centers"]["later_change"]["price"] == 43.0 and by["Twitter"]["later_change"]
    ranks = sorted(c["story_rank"] for c in G if c["story_rank"])
    assert ranks == [1, 2, 3, 4, 5] and all(c["set"] != "not_featured" for c in G if c["story_rank"])


def test_locked_game_claims_agree_with_the_labels():
    Y = {(a, round(p, 2)): y for a, p, y in zip(V.acc, V.price, V.y)}
    n = 0
    for c in WEB["claims"]["claims"]:
        if c["period"] == "2022-2024":
            assert Y[(c["filing"]["accession"], round(c["price_then"], 2))] == (c["outcome"] == "raised"), c["company"]
            n += 1
    assert n == 14


def test_forecast_file_says_do_not_show():
    f, raw = WEB["forecast"], json.loads((ROOT / "posttest/forecast_corrected.json").read_text())
    assert f["show_on_site"] is False and "leak" in f["original_marks"]
    old = json.loads((ROOT / "result.json").read_text())["forecast_cleaned"]
    m = f["cleaned_offers_main_test"]
    assert m["original_with_leak"]["model"][0] == round(old["full_auc"][0], 3)
    assert m["corrected"]["model_minus_simple_rule"] == [round(x, 3) for x in raw["cleaned"]["gain_over_rule"]["all_inputs_forest"]]
    assert m["corrected"]["model_minus_simple_rule"][1] < 0  # why the site shows no model


def test_no_quotes_and_careful_words():
    for name, x in WEB.items():
        for t in every_string(x):
            assert not re.search(r"[\"“”]", t), (name, t)
            assert not re.search(r"\b(kept|liar|bluff)\b", t, re.I), (name, t)
