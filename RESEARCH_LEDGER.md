# Research ledger

Everything tried, including what failed. Exploration used 949 filings from 2016-2021. No 2022+ filing was used.

## Ideas considered for the merger diary

| Idea | Outcome |
|---|---|
| How often is a "final" offer raised? | **Used.** 20.3% of 212 machine-found claims |
| Forecast whether the same buyer will raise | **Used, then dropped after the audit.** It had a leak; see the end |
| Which "final" offers get raised, from wording and context | **Failed.** Best AUC 0.56, no usable signal |
| Will a signed deal collapse? | **Dropped.** About 22 likely failures in 839 deals; too few |
| Higher bid or topping bid after signing | **Dropped, not tested.** Published base rate is near 9%; needs 8-K dates the index lacks |
| Shareholder revolt or appraisal | **Dropped, not tested** |
| Gain from first offer to signed price | **Dropped.** Already published; median +6.6% here |
| Seller "not below $X" floors | **Dropped.** 55 found, about 1 in 5 broken; parser too weak on sellers |

## Claim finder versions

| Version | Change | Claims raised |
|---|---|---|
| v0 | Simple phrase match | Not trusted: caught sellers asking for final bids |
| v1 | Added speaker and verb checks | 27% |
| v2 | Negation, hedge and solicitation rules | 27% |
| v2 + price fix | Price must come from the same sentence, the three before it, or the buyer's last bid within 10 days | **20%** |

The price fix mattered most. Before it, an older and lower bid was sometimes attached to a claim, which made a "final" that was not raised look raised.

## Other parser errors found and fixed

"$420 million" read as $42; "$30s" read as $30; market prices read as offers; duplicate filings of one deal.

## Forecast variants (area under the curve, 8 folds by deal)

| Variant | Baseline | Model |
|---|---|---|
| Cleaned path, 802 offers | 0.734 | **0.827**, gain 0.093 [0.069, 0.120] |
| Uncleaned, 1,204 offers | 0.630 | 0.744, gain 0.114 [0.088, 0.141] |
| Trained to 2019, tested on 2020-21, 240 offers | 0.773 | 0.862, gain 0.089 [0.039, 0.144] |
| One offer per deal | 0.633 | 0.780 |
| Uncleaned, without days since previous offer | 0.630 | 0.733 |
| Uncleaned, without any timing or raise size | 0.630 | 0.713 |
| Baseline plus the final claim only | 0.734 | 0.793 |
| All bidders, signer unknown (845 filings) | 0.524 | 0.654 |
| Raise of more than 5% still to come | 0.637 | 0.725 |
| Shuffled labels (should be 0.5) | - | 0.47 |

Logistic regression and a random forest were both tried with and without the claim. The forest was frozen.

## Hand checks on fresh exploration filings (104 not used for tuning)

- 21 of 26 finder claims genuine (81%); all 21 outcomes correct; 4 of 21 raised.
- 84 of 108 signed-buyer offers right (78%). Main error: a seller's counteroffer read as a bid.

## Closest published work

Liu, Officer and Tu (2023, 841 deals): winning bidders make three to four bids on average, and about 8% make a single first-and-final offer.
[Gorbenko, Green and Mirani (2026 draft)](https://www.brettgreen.info/drafts/deal_terms.pdf): every formal offer in 673 mergers completed 2015-2021, collected by hand
from the same filing section. Added after the audit; both papers were searched and neither reports how often a final offer is later raised.
Also [Gkatzelis and others](https://arxiv.org/abs/2503.10910) (theory; cited by the audit, not read by us). We found no published count, and claim nothing as first.

Boone and Mulherin (2007); Liu and Officer (2019); Liu, Officer and Tu (2023, 841 deals and 4,696 bids read by hand);
Boone and others (2024). The last three were searched for "best and final" with no hit. That is not proof that nobody has
counted it.

## Added when writing the pre-registration

- The scout code was split into modules by a mechanical rewrite. All 2,395 offers, 212 claims and both models' forecasts came out identical.
- A wide net was added for hand reading. On 100 exploration deals it gave 233 cards, 55 of them finder hits, and showed that the finder misses
  refusals, such as a buyer saying it cannot go above a price.
- 45 blinded exploration cards were read to settle the edge cases in `PREREG.md`.
- The all-bidder rate was the scout's headline. The headline is now the signed buyer's rate, because its outcome is always visible in the filing.

## Locked test, 2022-2024 (scored once)

Full table in [RESULT.md](RESULT.md).

- Signed buyers raised 26 of 110 hand-read final claims (23.6%); all bidders 28 of 140 (20.0%).
- Round-matched gap -49.0 points, passed. Forecast passed on cleaned and uncleaned offers. Losing bidders passed.
- **Failed:** flat refusals are not raised more often than "best and final" claims (+0.7 points; exploration had shown +12.8).
- After scoring: corrected first-pass errors, then a wider search for claims the net missed. It found six, two of them raised.

## After the audit (not planned, not blind)

- **The forecast had a leak**: 26 of 69 "said final" marks came from later days. Corrected on cleaned offers: 0.775, against 0.707 for the baseline and 0.746 for
  the baseline plus "said final". Gain over that rule +0.030 [-0.003, 0.062]. Dropped from the site. The exploration figures above carry the same leak.
- P1 with dated claims: -46.2 or -42.8 points, against -49.0 as scored. It holds.
- Other counts of the same labels: 22% to 26% for winning buyers, about 20% for all bidders, 11% for the last "final" in each deal.
- The auditor's 2025 test: 1 of 9. Too few to decide anything.
