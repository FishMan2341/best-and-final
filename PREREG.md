# Pre-registration: is "best and final" final?

Written before any filing in the locked set was fetched, opened, parsed or scored. The git tag `test-freeze`
marks this file, the code in `best_and_final/`, and the fitted models in `models/frozen.joblib`.

## Question

When a buyer negotiating for a public company says its price is final, how often does the same buyer
later offer more? And is a "final" offer raised less often than an ordinary offer made in the same round?

## What the data can and cannot say

The source is the "Background of the Merger" section that a target company files after a deal is **signed**.
Every deal here ended in a signed merger agreement with one of the bidders. Talks that collapsed are missing.
A buyer that said "final" and then walked away for good, leaving no deal, is not in the data. So every result
is worded **"in all-cash US public-company deals that ended in a signed agreement"**. The filings are written by
the target's side after the fact, and they may leave out or soften statements.

## Data

- Exploration set: filings dated 2016-2021. All choices below were made on it (`RESEARCH_LEDGER.md`).
- Locked set: `data/locked_deals.csv`, 667 deals filed 2022-01-01 to 2024-12-31. One filing per deal
  (order: DEFM14A, SC 14D9, DEFM14C, PREM14A, PREM14C). Chosen from index data only. Blank-cheque companies,
  banks and every company that also appears in the exploration years were removed.
- Filings dated 2025 onward stay sealed for an independent auditor.
- Text comes from the open mirror `anonymous-md/EDGAR_FILINGS_DATASET`. Download cap 2.5 GB. Files are visited
  in a seeded random order, so if the cap is hit the fetched part is still a random sample of months.
  Filings missing from the mirror are counted and reported.
- Eligible deals: the frozen `cash_filter` in `build.py` (one clear all-cash price). Nothing is added by hand.
  Hand reading may remove a deal only if its price turns out not to be all cash per share, or its signed price was
  misread and cannot be corrected. Every removal is listed.

## The hand count

### Which sentences are read

`review.candidates` picks every sentence that matches the frozen claim finder's patterns, plus a deliberately loose
wide net. All of them are read by one reader (an AI model, Claude) in two passes.

**Pass 1, outcome hidden.** Cards are shuffled across deals. A card shows the sentence and up to three sentences
before it. It does not show the signed price, any later sentence, or whether the finder caught it. The verdicts are
committed to git before pass 2 starts. Limits: names inside the text are visible, and the reader may
remember some well-known deals.

**Pass 2, outcome recorded.** For each genuine claim the reader sees the later sentences and the signed price, then records
whether that buyer later offered more. Pass 1 verdicts are not changed in pass 2. If pass 2 shows that a verdict was wrong,
the error is listed and the result is also given with it corrected.

**Repeat check.** 60 random cards are judged a second time in a new order, and the agreement rate is reported.

### Definitions

1. **Genuine claim.** The filing reports that a buyer told the seller's side that its price is its final, best, last or highest
   price, or that it will not or cannot pay more. All of these must hold:
   - *Who said it.* A bidder, or an adviser, officer or shareholder representative speaking for it. Statements by the seller,
     guesses by the seller's advisers, and beliefs of the board do not count.
   - *Relayed statements* count when they report what the bidder said ("the bank told the board that Party A had stated...").
     A later mention of an earlier claim counts only if it is the first place that claim appears.
   - *Described offers* count: "submitted a best and final offer of $20.00" is a claim even if the seller had asked for
     best and final offers. These are tagged `solicited`.
   - *Process labels do not count.* "Final bid", "final round" or "final proposal" as the name of a stage is not a claim unless
     the filing says the buyer described it as final, or it also says best, last or highest.
   - *Price only.* A refusal to move on other terms does not count.
   - *A price must be attached*: named, or clearly the buyer's offer then on the table. For a range, the top of the range.
2. **Kinds.** `BF`: says the offer is best, final, last or highest. `REF`: says it will not, cannot, or is not willing to pay
   more. If a claim has both, it is `BF`. `MAX` wording ("the highest price it could pay") is counted as `BF`.
3. **Not genuine, but tagged:** `H` hedged or conditional on something other than time ("unlikely to", "not materially higher",
   "at this time", "before diligence", "unless", "approaching its limit", "any such offer would be final").
   `D` a plain refusal of one request ("declined to raise its offer") with no statement about its limit.
4. **Conditional finals.** A deadline ("final, expires at 5 pm") does not stop a claim being genuine. A condition that leaves the
   price open does (tag `H`).
5. **One claim** is one deal, one buyer, one price. Repeats at the same price count once, at the first statement.
   A new "final" at a higher price is a new claim.
6. **Same buyer** includes its affiliates, its parent, and a group it leads or joins. It does not include a rival.
7. **Raised (primary)** means the filing shows the same buyer later proposing or agreeing to a cash price per share more than 0.05%
   higher, at any time up to the filing date, spoken or written, including after signing. Changes in total deal value
   with the same price per share do not count.
8. **Raised in any way (secondary)** also counts added value for shareholders at the same or a higher cash price, such as a contingent
   payment or a special dividend. Changes to fees, go-shops or timing do not count.
9. **Stock or mixed deals.** Claims about a price that is not all cash are left out of every rate and listed. If a contingent
   payment comes with the cash, the price is the cash part.
10. **Signed buyer** is the bidder that signed the merger agreement the filing describes. Everyone else is a losing bidder.

## Primary results

**P0, the headline count, no pass mark.** Among genuine claims by the buyer that signed, the share later raised, with a 95%
interval from resampling whole deals (2,000 draws). It is published whatever it is, next to the share for all bidders.

**P1, pass or fail.** Among offers by the signed buyer in all-cash deals that ended in a signed agreement, offers with a hand-verified final claim are raised
less often than ordinary offers in the same round (rounds 1, 2, 3, 4, 5+). **Pass: the 95% interval of the round-matched
difference, resampling deals, lies wholly below zero.** Offers and outcomes on both sides come from the frozen parser and the cleaned
path (one offer a day, rising prices). A claim marks an offer when the deal, the side and the price match.
The same test with the finder's own flags, and on uncleaned offers, is reported beside it and does not change the verdict.

## Secondary results

| | Test | Pass mark |
|---|---|---|
| S1 | Frozen forecast against round number plus days, cleaned offers | 95% interval of the AUC gain above zero |
| S2 | Same, uncleaned offers, using the model fitted on uncleaned exploration offers | 95% interval of the AUC gain above zero |
| S3 | Flat refusals (`REF`) raised more often than `BF` claims, all bidders | 95% interval of the difference above zero |
| S4 | Losing bidders: final claims raised less often than their ordinary offers in the same round | 95% interval of the matched difference below zero |

S1 and S2 use the finder's own claim flag, because that is what the models were fitted on. The cleaned path drops parsed prices above the
signed price, which uses hindsight; S2 exists because of that. S3 and S4 are likely to be underpowered.

## Parser accuracy (reported, no pass mark)

- Finder precision: share of finder hits judged genuine in pass 1.
- Finder recall: share of genuine claims found by the finder, against all genuine claims in the wide net.
- Wide-net recall: six random eligible diaries are read in full, looking for genuine claims the net missed.
- Offer precision: 60 random signed-buyer offers from the cleaned path are checked for price, buyer and direction.

## What was seen on the exploration set

212 finder claims in 156 deals: 20.3% raised [15.1, 25.7]; signed buyers 20.1%, losing bidders 20.8%. Round-matched
gap -42.7 points [-50.0, -35.6]. Forecast AUC 0.827 against 0.734. `REF` minus `BF` +12.8 points [-0.7, 26.6].
About four in five finder claims were genuine on a fresh sample. A first look at wide-net cards suggests the finder misses roughly
a third of genuine claims, mostly refusals. The exploration rate is therefore not a forecast of the hand count.

## Rules

One fetch, one build, one scoring run. No code in `best_and_final/` that affects a result changes after the freeze. If something breaks, the fix and
the reason go in `RESULT.md`, with the result before and after. Every mark is reported, passed or failed.
