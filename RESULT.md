# Result of the locked test

Scored once on 2026-12-28 from the frozen code (`test-freeze`). Raw output: [result.json](result.json). Rules: [PREREG.md](PREREG.md).

Every number below is about **all-cash US public-company deals that ended in a signed agreement**, from filings made in 2022-2024.
Deals that collapsed leave no diary, so this says nothing about how often a "final" offer ends the talks.

## Marks

| | Test | Result | Verdict |
|---|---|---|---|
| P0 | Share of the signed buyer's final claims it later raised | **26 of 110, 23.6% [14.7, 32.5]**, 92 deals | no pass mark |
| | Same, all bidders | 28 of 140, 20.0% [12.6, 27.9], 101 deals | |
| P1 | Final-claimed minus ordinary offers, same round | **-49.0 points [-59.1, -38.8]** (18.0% of 89 against 72.7% of 334) | **pass** |
| S1 | Forecast against round number plus days, cleaned offers | AUC 0.812 against 0.707, gain 0.105 [0.068, 0.142], 423 offers | **pass** |
| S2 | Same, uncleaned offers | AUC 0.748 against 0.628, gain 0.119 [0.086, 0.151], 679 offers | **pass** |
| S3 | "Won't pay more" raised more often than "best and final" | 9 of 44 against 19 of 96, +0.7 points [-13.6, 16.2] | **fail** |
| S4 | Losing bidders, final minus ordinary, same round | -19.7 points [-33.6, -4.1], 34 against 494 offers | **pass** |

Intervals are 95%, from resampling whole deals 2,000 times.

Beside P1, as promised: uncleaned offers -35.4 [-45.4, -25.2]; the finder's own flags -47.2 [-57.8, -36.1].
Counting any added value, not only price, changes nothing (26 of 110). Losing bidders alone: 2 of 30 raised, 6.7% [0.0, 16.7].
P1 and S4 match hand-read claims to machine-read offers, so their counts differ from the hand count.

S3 failing means the +12.8 points seen on the exploration set was probably noise. The two kinds of wording look the same here.

The exploration set (2016-2021) gave 20.1% for signed buyers and 20.3% for all bidders, counted by machine.

P1 is not evidence that saying "final" makes an offer final. Buyers say it when they are near their limit.

## Result with known errors corrected

| | Signed buyers | All bidders | `REF` minus `BF` |
|---|---|---|---|
| Main result | 26 of 110, 23.6% [14.7, 32.5] | 28 of 140, 20.0% [12.6, 27.9] | +0.7 |
| First-pass errors corrected | 26 of 109, 23.9% [15.1, 32.5] | 28 of 138, 20.3% [12.3, 28.1] | +1.6 |
| Also adding six claims the net missed | 28 of 115, 24.3% [15.7, 33.1] | 30 of 144, 20.8% [13.5, 28.0] | +0.1 |

The first-pass errors are in [labels/pass1_errors.csv](labels/pass1_errors.csv): one verdict written on the wrong card, and two claims whose
condition was in a neighbouring sentence. The missed claims are in [labels/net_misses.csv](labels/net_misses.csv). The last row was not planned.

## Accuracy on the locked set

| | |
|---|---|
| Finder precision | 101 of 114 hits genuine, 88.6% [81.5, 93.2] |
| Finder recall, distinct claims | 99 of 140, 70.7% [62.7, 77.6] |
| Finder recall, every genuine statement | 101 of 215, 47.0% [40.4, 53.6] |
| Offer precision | 55 of 60 right, 91.7% [81.9, 96.4] ([labels/offer_check.csv](labels/offer_check.csv)) |
| Wide-net recall, six diaries read in full | 2 of 3 all-cash claims found |
| Wide-net recall, wider search | at least 6 more claims exist beside the 140 |
| Repeat reading of 60 cards | 60 of 60 agree on genuine or not |

Finder recall is measured against the wide net, so true recall is a little lower. The wider search was made after scoring; it covers only sentences
that state a dollar price. Three of the 55 right offers repeat an earlier offer.

The finder misses mostly refusals, and those it misses were raised more often (12 of 41) than those it finds (16 of 99). A count by
machine alone would run low.

## What was used

- 667 locked filings (2022-2024), 378 fetched before the 2.5 GB cap, in the order set out in [AMENDMENTS.md](AMENDMENTS.md). Of the rest, 44 are not in the
  mirror and 245 did not fit. The order put likely all-cash deals first, by download cost.
- 334 filings had a readable diary; 180 were all-cash deals.
- 484 cards read twice: 216 genuine statements, which make 140 distinct claims. Nine statements were left out, mostly because the price was not all cash
  ([labels/excluded_claims.csv](labels/excluded_claims.csv)).
- 2025 onward was not opened.

## Limits

- One reader, an AI model (Claude), made every label. The repeat check was the same reader, who could remember the first pass. It shows consistency, not truth.
- Company names were visible, so the reader may have known some outcomes in the first pass.
- A few reading rules were settled in the second pass, before scoring. They are in [labels/README.md](labels/README.md).
- A diary is written by the seller's lawyers after the fact. A claim they left out cannot be counted.
- A higher price after a "final" offer is ordinary bargaining. Often a rival had appeared or the seller had come back with a counter-offer.

## Departures from the plan

1. The fetch order changed before any locked filing was opened (`AMENDMENTS.md`). Only `fetch.py` differs from the freeze.
2. The corrected table's last row and the wider search were added after scoring.
