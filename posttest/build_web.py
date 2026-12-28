"""Write web/*.json for the site from the labels and result files in this repository. No filing text is read or written.

    python -m posttest.build_web
"""

import json
import os
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from .rates import DTYPE, corrected, raises, read, spread, year_weighted

MAIN = (
    "In 92 all-cash US public-company deals that ended in a signed agreement (filings from 2022-24 that we could read), "
    "the winning buyer called a price final, or said it would go no higher, 110 times. It later offered more after 26 of "
    "them: about one in four (95% interval 15% to 32%)."
)
NAMES = {
    "FTS International, Inc.": "FTS International",
    "HANGER, INC.": "Hanger",
    "Consolidated Communications Holdings, In": "Consolidated Communications",
    "Qualtrics International Inc.": "Qualtrics",
    "Sisecam Resources LP": "Sisecam Resources",
    "CVENT HOLDING CORP.": "Cvent",
    "Berkshire Grey, Inc.": "Berkshire Grey",
    "Tabula Rasa HealthCare, Inc.": "Tabula Rasa HealthCare",
    "AdTheorent Holding Company, Inc.": "AdTheorent",
    "ALLETE INC": "ALLETE",
    "CITRIX SYSTEMS INC": "Citrix",
    "REALNETWORKS INC": "RealNetworks",
    "Poshmark, Inc.": "Poshmark",
    "Thorne Healthtech, Inc.": "Thorne HealthTech",
    "NGM BIOPHARMACEUTICALS INC": "NGM Bio",
    "Vizio Holding Corp.": "Vizio",
    "EVERBRIDGE, INC.": "Everbridge",
    "Catalent, Inc.": "Catalent",
    "AssetMark Financial Holdings, Inc.": "AssetMark",
    "Thoughtworks Holding, Inc.": "Thoughtworks",
    "Charah Solutions, Inc.": "Charah Solutions",
    "PS BUSINESS PARKS, INC./MD": "PS Business Parks",
    "Manning & Napier, Inc.": "Manning & Napier",
    "Landos Biopharma, Inc.": "Landos Biopharma",
    "POWERSCHOOL HOLDINGS, INC.": "PowerSchool",
    "STARRETT L S CO": "L.S. Starrett",
}
BUYERS = {
    "FTS International": "ProFrac and the Wilks family",
    "Sisecam Resources": "Sisecam Chemicals",
    "RealNetworks": "Rob Glaser",
    "NGM Bio": "The Column Group",
    "Thorne HealthTech": "L Catterton",
    "Qualtrics": "Silver Lake and CPP Investments",
    "Consolidated Communications": "Searchlight and BCI",
    "ALLETE": "CPP Investments and GIP",
    "Citrix": "Vista and Elliott",
}
STORIES = {15: 1, 32: 2, 34: 3, 38: 4, 30: 5}  # game ids: Spark, Everbridge, Sisecam, Twitter, Chico's


def half_up(x, places=1):
    return float(Decimal(repr(round(x, 9))).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP))


def PCT(x):
    return half_up(100 * x)


def jload(p):
    with open(p, encoding="utf-8") as h:
        return json.load(h)


def line(r, name, basis, note=None):
    return dict(
        name=name,
        raised=r["raised"],
        out_of=r["claims"],
        unit="deals" if name.startswith(("Deals", "First", "Last")) else "claims",
        rate_pct=PCT(r["rate"]),
        low_pct=PCT(r["low"]),
        high_pct=PCT(r["high"]),
        basis=basis,
        note=note,
    )


def summary(gap, res, rates):
    u, c = gap["uncleaned"], gap["cleaned"]
    share = lambda d: dict(**d, raised_pct=PCT(d["raised"] / d["offers"]))
    s = res["headline"]["signed_buyers"]
    return dict(
        main_sentence=MAIN,
        headline=dict(
            raised=s["raised"],
            claims=s["n"],
            deals=s["deals"],
            rate_pct=PCT(s["share"][0]),
            low_pct=PCT(s["share"][1]),
            high_pct=PCT(s["share"][2]),
            not_raised=s["n"] - s["raised"],
        ),
        not_raised_means="The filing shows no higher cash price from that buyer later. It does not mean the price stood: "
        f"after {rates['signed_lower_after_not_raised']} of the {s['n'] - s['raised']}, the buyer signed at a lower price.",
        final_versus_other_offers=dict(
            show_this=dict(
                what="Every offer by the winning buyer, as listed in the filing",
                called_final=share(u["final"]),
                other_offers=share(u["other"]),
            ),
            timing_check=dict(
                what="Same, but an offer counts as final only if the buyer had said so by that day",
                called_final=share(u["final_said_by_offer_day"]),
                other_offers=share(u["not_said_by_offer_day"]),
            ),
            tidied_version=dict(
                what="One offer a day, rising prices only. This uses the signed price, known only afterwards, so almost every "
                "offer but the last counts as raised. Do not show it without that explanation",
                called_final=share(c["final"]),
                other_offers=share(c["other"]),
            ),
            caution="Offers are read by a program and matched to claims read by the AI model, so these counts differ from 26 of 110. "
            "Buyers say final when they are near their limit. This does not show that the word makes a price hold.",
        ),
        simple_table=dict(
            what="Offers by the winning buyer, by round, that it later raised (same basis as show_this)",
            rows=[dict(round=x["round"], called_final=x["final"], other_offers=x["other"]) for x in u["by_round"]],
        ),
        second_test=dict(
            period="filings from January and June 2025",
            raised=1,
            claims=9,
            all_bidders_raised=2,
            all_bidders_claims=11,
            verdict="Too few to decide anything. It neither supports nor contradicts the main result.",
        ),
    )


def definitions(rates, V):
    S, C = V[V.signed_buyer], corrected(V)
    return dict(
        plain_range="Depending on how you count, 22% to 26% of the winning buyer's final prices were later raised, about 20% for all "
        "bidders, and 11% if only the last final price in each deal counts.",
        ways=[
            line(rates["main_signed"], "Winning buyer, main count", "planned before the test"),
            line(rates["corrected_signed"], "Winning buyer, known label errors fixed", "after the test"),
            line(rates["corrected_signed_plus_missed"], "Winning buyer, plus ten claims we first missed", "after the test"),
            line(rates["main_all_bidders"], "All bidders, main count", "planned before the test"),
            line(rates["corrected_all_bidders"], "All bidders, known label errors fixed", "after the test"),
            line(rates["deals_with_any_raised"], "Deals with any final price raised", "after the test"),
            line(rates["first_claim_in_each_deal"], "First final price in each deal", "after the test", "the lowest price called final"),
            line(
                rates["last_claim_in_each_deal"],
                "Last final price in each deal",
                "after the test",
                "Lower because a final price that was raised is often followed by another final price, and only the last one counts here.",
            ),
        ],
        from_the_audit=[
            dict(name="Winning buyer, clear claims only", raised=23, out_of=103, rate_pct=22.3, low_pct=12.6, high_pct=31.5),
            dict(name="Winning buyer, hedged claims and plain refusals too", rate_pct=26.0, note="31 to 33 of 120 to 126"),
            dict(name="All bidders, clear claims only", raised=23, out_of=120, rate_pct=19.2),
        ],
        by_filing_year=[
            dict(year=int(y), raised=d["raised"], claims=d["claims"], raised_pct=PCT(d["raised"] / d["claims"]))
            for y, d in rates["by_filing_year"].items()
        ],
        weighted_by_year_pct=PCT(year_weighted(C[C.signed_buyer])[2]),
        weighted_by_year_audit_pct=25.3,
        check=dict(main_claims=len(S), corrected_claims=int(C.signed_buyer.sum())),
    )


def coverage():
    L = pd.read_csv("data/locked_deals_status.csv", dtype=str)
    y, status = L.filingDate.str[:4], L.status
    names = {"fetched": "read", "not in mirror": "not_in_copy", "over cap": "skipped"}
    return dict(
        deals_listed=len(L),
        **{names[k]: int(n) for k, n in status.value_counts().items()},
        by_year=[
            dict(year=int(a), listed=len(g), **{v: int((g.status == k).sum()) for k, v in names.items()}) for a, g in L.groupby(y)
        ],
        skipped_likely_stock_deals=int(((status == "over cap") & (L.stock_forms == "True")).sum()),
        skipped_other=int(((status == "over cap") & (L.stock_forms == "False")).sum()),
        with_readable_diary=334,
        all_cash=180,
        why_some_were_skipped="We stopped at a download limit. Likely stock deals were put last on purpose. The other 109 were mostly "
        "missed because of a bug in our downloader, while filings that cost more to fetch were read.",
        gaps="No filing from January to March 2023 was in the copy we used. May 2023 was mostly missed (4 of 21 read).",
        does_it_matter="The filings we read differ from the rest by year, but not clearly by form type, size or company age. "
        "Weighting the years back to their true mix gives about 25%.",
    )


def wording(res, V):
    w = res["wording"]
    S = V[V.signed_buyer]
    out = []
    for k, name in (("BF", "Called it best, final or last"), ("REF", "Said it would not, or could not, pay more")):
        d, s = w[k], S[S.kind == k]
        out.append(
            dict(
                wording=name,
                raised=d["raised"],
                claims=d["n"],
                rate_pct=PCT(d["share"][0]),
                low_pct=PCT(d["share"][1]),
                high_pct=PCT(d["share"][2]),
                winning_buyers=dict(raised=int(s.y.sum()), claims=len(s)),
            )
        )
    g = w["REF_minus_BF"]
    return dict(
        who="all bidders",
        rows=out,
        gap_points=dict(value=PCT(g[0]), low=PCT(g[1]), high=PCT(g[2])),
        reading="No clear difference. We had expected refusals to be raised more often; that test failed. "
        "The winning-buyer split is shown for completeness; it was not a test and the refusal group is small.",
    )


def raise_rows():
    R = raises()
    rows = []
    for r in R.itertuples():
        co = NAMES[r.company]
        rows.append(
            dict(
                company=co,
                buyer=BUYERS.get(co, r.buyer),
                claim_date=r.claim_date,
                price_called_final=r.price,
                next_price=r.next_price,
                next_price_date=r.next_date,
                signed_price=r.signed_price,
                step_dollars=r.step_dollars,
                step_pct=half_up(r.step_percent),
                total_dollars=r.total_dollars,
                total_pct=half_up(r.total_percent),
                days_to_raise=int(r.days),
                before=r.before,
                before_note=r.before_note,
                doubtful="later judged conditional, not a true final" if co == "Vizio" else None,
                accession=r.acc,
            )
        )
    f = lambda x: {k: half_up(v, 2 if "dollars" in x.name else 1) for k, v in spread(x).items()}
    b = R.before.value_counts()
    labels = dict(
        seller_pushback="The seller said no, or asked for more",
        rival_bid="A rival had bid more",
        other="Something else",
    )
    return dict(
        claims=len(R),
        deals=int(R.acc.nunique()),
        first_step=dict(dollars=f(R.step_dollars), percent=f(R.step_percent)),
        up_to_signed_price=dict(dollars=f(R.total_dollars), percent=f(R.total_percent)),
        days=dict(**f(R.days), same_day=int((R.days == 0).sum()), within_7_days=int((R.days <= 7).sum())),
        what_came_before=[dict(key=k, label=v, claims=int(b.get(k, 0))) for k, v in labels.items()],
        caution="What came just before is not proof of the cause. We did not count how often pushing back got nothing.",
        rows=rows,
        signed_lower=[
            dict(company=NAMES[r.company], buyer=r.buyer, called_final=r.called_final, signed_price=r.signed_price, note=r.note or None)
            for r in pd.read_csv("labels/signed_lower.csv", dtype=DTYPE, keep_default_na=False).itertuples()
        ],
    )


def claims():
    G = jload("game/claims.json")
    for c in G:
        c["story_rank"] = STORIES.get(c["id"])
    n = lambda s: dict(claims=sum(c["set"] == s for c in G), raised=sum(c["set"] == s and c["outcome"] == "raised" for c in G))
    return dict(
        notice="These 39 claims are not a fair sample. 18 were raised, which is far more than in the full count (about one in four).",
        sets={s: n(s) for s in ("random", "highlight", "not_featured")},
        claims=G,
    )


def forecast(F, res):
    def block(k, old):
        d = F[k]
        three = lambda v: [round(x, 3) for x in v]
        return dict(
            offers=d["offers"],
            original_with_leak=dict(baseline=three(old["baseline_auc"]), model=three(old["full_auc"]), gain=three(old["gain"])),
            corrected=dict(
                baseline=three(d["auc"]["baseline"]),
                simple_rule=three(d["auc"]["rule_baseline_plus_said_final"]),
                model=three(d["auc"]["all_inputs_forest"]),
                logistic=three(d["auc"]["all_inputs_logistic"]),
                model_minus_baseline=three(d["gain_over_baseline"]["all_inputs_forest"]),
                model_minus_simple_rule=three(d["gain_over_rule"]["all_inputs_forest"]),
            ),
        )

    return dict(
        show_on_site=False,
        why="On the main test the model does not clearly beat a simple rule (round number, days, and whether the buyer has said final). "
        "It also only works for a buyer already known to win. Show the simple table in summary.json instead.",
        original_marks="The original forecast tests, S1 and S2, passed with a leak in them: some offers were marked final because of "
        "something the buyer said on a later day.",
        unit="AUC: 0.5 is a coin flip, 1.0 is perfect. Each list is value, low, high (95%).",
        cleaned_offers_main_test=block("cleaned", res["forecast_cleaned"]),
        uncleaned_offers=block("uncleaned", res["forecast_uncleaned"]),
    )


def limits():
    return dict(
        limits=[
            "Only deals that were signed. If a buyer said final and the talks died, there is no filing to read.",
            "Only all-cash bids for US public companies, in filings from 2022 to 2024.",
            "378 of 667 filings were read. Early 2023 is missing.",
            "AI models did all the reading. No person has checked the labels. A second AI model from the same family agreed on whether the "
            "price was raised in 139 of 140 claims.",
            "The filings are written by the company and its lawyers after the fact. A claim they left out cannot be counted.",
            "26 raises come from 20 deals. Two deals gave three each.",
            "The second test, on 2025 filings, was too small: 1 of 9.",
            "The game claims were read in a converted copy of the filings, not on sec.gov.",
        ],
        do_not_say=[
            "that a buyer lied or bluffed: a higher price is normal bargaining, and often a rival had appeared",
            "that pushing back works one time in four",
            "that saying final makes a price hold",
            "that this is the first count: we found no published count, which is not the same thing",
        ],
        prior_work=[
            dict(
                authors="Liu, Officer and Tu",
                title="Negotiation, auction, or negotiauction?! Evidence from the field",
                year=2023,
                url="https://www.aeaweb.org/conference/2024/program/paper/rntssT5k",
                what="841 deals. Winning bidders make three to four bids on average; about 8% use a single first-and-final offer.",
            ),
            dict(
                authors="Gorbenko, Green and Mirani",
                title="Deal Terms in Takeovers",
                year=2026,
                url="https://www.brettgreen.info/drafts/deal_terms.pdf",
                what="Every formal offer in 673 US mergers, 2015-2021, collected by hand from the same filing section.",
            ),
        ],
        prior_work_sentence="We found no published count of how often a final merger price is later raised.",
        credits=[
            "Filings: SEC EDGAR (public record).",
            "Deal index from kl3m-index-edgar-filings by the ALEA Institute, CC BY 4.0, filtered.",
            "2022-24 filing text read in EDGAR_FILINGS_DATASET by anonymous-md, CC BY-NC 4.0. No text from it is shown.",
        ],
    )


def build():
    V, res = read(), jload("result.json")
    rates, gap, F = (jload(f"posttest/{x}.json") for x in ("rates", "gap_timing", "forecast_corrected"))
    return {
        "summary": summary(gap, res, rates),
        "definitions": definitions(rates, V),
        "coverage": coverage(),
        "wording": wording(res, V),
        "raises": raise_rows(),
        "claims": claims(),
        "forecast": forecast(F, res),
        "limits": limits(),
    }


def main():
    os.makedirs("web", exist_ok=True)
    for k, v in build().items():
        with open(f"web/{k}.json", "w", encoding="utf-8", newline="\n") as h:
            json.dump(v, h, indent=1, ensure_ascii=False)
            h.write("\n")


if __name__ == "__main__":
    main()
