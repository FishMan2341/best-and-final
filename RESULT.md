# Result of the locked test

Scored once on 2026-12-28 from the frozen code (`test-freeze`). Raw output: [result.json](result.json). Rules: [PREREG.md](PREREG.md).

**In one sentence.** In 92 all-cash US public-company deals that ended in a signed agreement (filings from 2022-24 that we could read), the winning
buyer called a price final, or said it would go no higher, 110 times. It later offered more after 26 of them: about one in four
(95% interval 15% to 32%).

An independent audit then agreed on 139 of 140 outcomes and asked for fixes. The marks below are exactly as scored. What changed
afterwards is under [Added after the test](#added-after-the-test).

Every number below is about **all-cash US public-company deals that ended in a signed agreement**, from filings made in 2022-2024.
Deals that collapsed leave no diary, so this says nothing about how often a "final" offer ends the talks.

## Marks

| | Test | Result | Verdict |
|---|---|---|---|
| P0 | Share of the signed buyer's final claims it later raised | **26 of 110, 23.6% [14.7, 32.5]**, 92 deals | no pass mark |
| | Same, all bidders | 28 of 140, 20.0% [12.6, 27.9], 101 deals | |
| P1 | Final-claimed minus ordinary offers, same round | **-49.0 points [-59.1, -38.8]** (18.0% of 89 against 72.7% of 334) | **pass** |
| S1 | Forecast against round number plus days, cleaned offers | AUC 0.812 against 0.707, gain 0.105 [0.068, 0.142], 423 offers | **pass, with a leak** (see below) |
| S2 | Same, uncleaned offers | AUC 0.748 against 0.628, gain 0.119 [0.086, 0.151], 679 offers | **pass, with a leak** (see below) |
| S3 | "Won't pay more" raised more often than "best and final" | 9 of 44 against 19 of 96, +0.7 points [-13.6, 16.2] | **fail** |
| S4 | Losing bidders, final minus ordinary, same round | -19.7 points [-33.6, -4.1], 34 against 494 offers | **pass** |

Intervals are 95%, from resampling whole deals 2,000 times.

Beside P1, as promised: uncleaned offers -35.4 [-45.4, -25.2]; the finder's own flags -47.2 [-57.8, -36.1].
Counting any added value, not only price, changes nothing (26 of 110; the audit argues for 27, because Manning & Napier's buyer later
allowed dividends it had barred). Losing bidders alone: 2 of 30 raised, 6.7% [0.0, 16.7].
The 72.7% uses a path tidied with the signed price, which is known only afterwards. Without that tidying the pair is 18.8% against 56.7%.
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

## Added after the test

None of this was planned. Code: [posttest/](posttest). Details of each change: [AMENDMENTS.md](AMENDMENTS.md).

### The forecast had a leak

The input "was this price called final?" was true if the buyer said so on any day. For 26 of the 69 marked offers it said so only later, by a
median of 13 days. **So S1 and S2 passed with a leak in them.** Here the mark needs a claim dated by the day of the offer. All
models were refitted on 2016-2021 only and scored once on 2022-2024 (the auditor had already run a similar check, so this was not blind).

| Area under the curve | Cleaned offers (423), the main test | Uncleaned offers (679) |
|---|---|---|
| Baseline: round number and days | 0.707 [0.666, 0.751] | 0.628 [0.591, 0.670] |
| Original forecast, with the leak | 0.812 | 0.748 |
| **Simple rule: baseline plus "has said final"** | **0.746** [0.704, 0.790] | **0.645** [0.606, 0.686] |
| Corrected forecast (forest) | 0.775 [0.737, 0.817] | 0.725 [0.689, 0.762] |
| Corrected, logistic on the same inputs | 0.778 [0.737, 0.821] | 0.733 [0.696, 0.770] |
| Corrected forecast minus baseline | +0.068 [0.033, 0.102] | +0.096 [0.065, 0.126] |
| **Corrected forecast minus simple rule** | **+0.030 [-0.003, 0.062]** | +0.080 [0.049, 0.109] |

On the main test the model does not clearly beat the simple rule. It does on uncleaned offers, but every version needs to know in
advance which buyer will win. **Recommendation: drop the model from the site and show the simple table.**

P1 has the same timing problem and survives it. 33 of the 89 final offers were called final only on a later day. Without them the gap is
-46.2 points [-58.9, -32.1]; counting them as ordinary offers it is -42.8 [-55.2, -29.4].

### Other ways to count

| | Raised | Rate |
|---|---|---|
| Winning buyer, main count | 26 of 110 | 23.6% [14.7, 32.5] |
| Winning buyer, known errors fixed | 26 of 109 | 23.9% [15.1, 32.5] |
| Winning buyer, plus the ten missed claims now known (six ours, four the audit's) | 29 of 119 | 24.4% [16.7, 32.3] |
| Winning buyer, clear claims only (audit) | 23 of 103 | 22.3% [12.6, 31.5] |
| Winning buyer, hedges and plain refusals too (audit) | 31-33 of 120-126 | about 26% |
| All bidders, known errors fixed | 28 of 137 | 20.4% [12.3, 28.4] |
| All bidders, clear claims only (audit) | 23 of 120 | 19.2% |
| Deals with any final price raised; same for the first in each deal | 20 of 91 | 22.0% [13.2, 30.8] |
| **Last final price in each deal** | 10 of 91 | 11.0% [5.5, 17.6] |

The last row is lower for a simple reason: a "final" that was raised is often followed by another "final", and only the last one counts there.

"Not raised" does not mean the price stood. After 7 of the 84 not-raised claims the buyer signed at a **lower** price
([labels/signed_lower.csv](labels/signed_lower.csv)).

### The 26 raises

From 20 deals; Sisecam and Tabula Rasa give three each. The next price was a median 25 cents or 2.5% higher (range 0.5% to 25%), a median
5 days later (same day to 261 days). The signed price was a median 4.4% above the price called final (0.5% to 31%). Just before the raise, the
seller had said no or asked for more in 23 cases, a rival had bid more in 2, and the share price had risen in 1. That is not proof of cause.
([labels/raises.csv](labels/raises.csv))

### A second test, by the auditor

On filings from January and June 2025: 1 of 9 raised for winning buyers, 2 of 11 for all bidders. That is too few to decide anything.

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

- 667 locked filings (2022-2024), 378 read before the 2.5 GB cap. 44 are not in the mirror and 245 were skipped. 136 of those are likely stock
  deals, put last on purpose. **The other 109 were mostly lost to a bug**: at least 94 failed in our downloader and were passed over while dearer
  filings were read. (An earlier version of this page blamed download cost.)
- **Not neutral by year.** January to March 2023 is absent from the mirror and only 4 of 21 filings from May 2023 were read. Raised share by filing year:
  6 of 40, 11 of 28, 9 of 42. Weighted to the true mix of years the rate is about 25% (audit: 25.3%). The audit found no clear difference by
  form type, size or company age.
- 334 filings had a readable diary; 180 were all-cash deals.
- 484 cards read once with the outcome hidden: 216 genuine statements, which make 140 distinct claims. Only those went to a second pass, for the
  outcome. 60 cards were judged a second time as a check. (An earlier version said all 484 were read twice.) Nine statements were left out, mostly because the price was not all cash
  ([labels/excluded_claims.csv](labels/excluded_claims.csv)).
- 2025 onward was not opened.

## Limits

- **AI models did all the reading. No person has checked the labels.** One reader, an AI model (Claude), made every label. The auditor is a model from
  the same family, so its agreement is weaker evidence than a person's. The repeat check was the same reader, who could remember the first pass. It shows consistency, not truth.
- Company names were visible, so the reader may have known some outcomes in the first pass.
- A few reading rules were settled in the second pass, before scoring. They are in [labels/README.md](labels/README.md).
- A diary is written by the seller's lawyers after the fact. A claim they left out cannot be counted.
- A higher price after a "final" offer is ordinary bargaining. Often a rival had appeared or the seller had come back with a counter-offer.

## Departures from the plan

1. The fetch order changed before any locked filing was opened (`AMENDMENTS.md`). Only `fetch.py` differs from the freeze.
2. The corrected table's last row and the wider search were added after scoring.
