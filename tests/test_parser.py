"""All text here is invented for the tests; none of it comes from a filing."""

import datetime as dt

from best_and_final.claims import finals
from best_and_final.diary import price_tokens, sents
from best_and_final.offers import offers
from best_and_final.review import blind_card, candidates


def diary(*lines, price=12.0):
    S = [(i, dt.date(2020, 1, 1 + i), s) for i, s in enumerate(lines)]
    return dict(acc="t", name="TARGETCO", sents=S, price=price)


def run(*lines, price=12.0):
    R = diary(*lines, price=price)
    ev = offers(R)
    return R, ev, finals(R, ev)


RAISED = (
    "On January 1, 2020, Party A submitted a proposal to acquire the Company for $10.00 per share in cash.",
    "On January 2, 2020, Party A stated that $11.00 per share was its best and final offer.",
    "On January 3, 2020, Party A increased its offer to $12.00 per share in cash.",
)


def test_prices_skip_millions_and_market_prices():
    assert [v for _, v in price_tokens("a fee of $420 million and an offer of $11.50 per share", 12)] == [
        11.5
    ]
    assert price_tokens("the closing price of $11.50 on that day", 12) == []


def test_abbreviations_do_not_split_sentences():
    assert len(sents("Mr. Smith called. The Board met.")) == 2


def test_offers_rise_in_order():
    _, ev, _ = run(*RAISED)
    assert [e["price"] for e in ev if e["side"] == "bid"] == [10.0, 11.0, 12.0]


def test_final_claim_found_with_its_price():
    _, _, f = run(*RAISED)
    assert [(x["kind"], x["price"]) for x in f] == [("BF", 11.0)]


def test_flat_refusal_is_a_claim():
    _, _, f = run(
        RAISED[0],
        "On January 2, 2020, Party A stated that it was not willing to increase its offer of $10.00 per share.",
    )
    assert [x["kind"] for x in f] == ["REF"]


def test_seller_asking_for_final_bids_is_not_a_claim():
    _, _, f = run(
        RAISED[0], "On January 2, 2020, the Company requested that Party A submit its best and final offer."
    )
    assert f == []


def test_blind_card_shows_nothing_after_the_claim():
    R = diary(*RAISED)
    i = candidates(R)[0]
    c = blind_card(R, i)
    assert (
        "11.00" in c["quote"]
        and "12.00" not in c["before"] + c["quote"]
        and set(c) == {"id", "before", "quote"}
    )
