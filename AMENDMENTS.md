# Amendments to PREREG.md

## 1. Fetch order (2026-12-28, before any locked filing was opened, parsed or read)

**What changed.** The plan was to visit monthly files in random order until the 2.5 GB cap. The 2022, 2023 and part of the 2024 files turned out
to be laid out so that one filing can cost 10 MB. The order is now: (1) deals with no Form 425, S-4 or F-4 under the target's
number between 400 days before and 30 days after the filing, cheapest first; (2) the other 179 deals, if the cap allows.

**Why it is fair.** Those forms signal a stock deal or a blank-cheque merger, which cannot be eligible. On the exploration set they
appear for 44.5% of ineligible filings and 4.3% of eligible ones. The byte cost of a filing depends on where its row sits in the
mirror's file. Neither uses anything the filing says about bids. About 85 filings fetched under the old order are kept.

**Effect.** More eligible deals under the same cap. About 4% of eligible cash deals, probably ones where shares were also discussed,
may be under-represented.

**Also fixed.** The first fetcher missed filings stored outside the file's dictionary page and marked 31 as absent. Only `fetch.py` changed.

---

# Changes made after the test

Everything below was made on 2026-12-28, **after** the locked test was scored (`test-result`) and after an independent audit. The frozen code
(`best_and_final/`), the fitted models, `result.json`, `PREREG.md` and both tags are unchanged. No new filing was opened.

## 2. Forecast leak

An offer was marked "called final" if the buyer called that price final on any day, later days included: 26 of 69 marks. `posttest/forecast_corrected.py`
keeps a mark only if the claim is dated on or before the offer, refits on 2016-2021 and scores 2022-2024 once. It adds the audit's rule (baseline plus
the mark). 42 marks are left (26 were later, one had no date).
It was not blind: the auditor's version of the same check had been read first. **S1 and S2 passed with the leak in them.** On the main test the corrected model
is 0.030 [-0.003, 0.062] above the rule, so the site will show no model. `posttest/gap_timing.py` makes the same check on P1, which holds.

## 3. Game prices and quotes

- Everbridge: the next higher price was $32.00, not $35.00. Catalent: $63.00, not $63.50. The old check asked whether our price appeared later, not
  whether it was the next one. `posttest/check_prices.py` now fails on any price in between that has not been reviewed. All 39 game claims and 27 of the 28
  raises pass; Alteryx's "low $40s" has no exact price to check.
- The recheck also changed three stories. GP Strategies' buyer called $21.30 final too, then came down to $20.85. PCM's raise followed a jump in its share price. The
  price Perceptron signed had survived a late attempt to lower it.
- All quotes are gone. Each claim has a short paraphrase, the strength of the wording, the section name and the sec.gov link. The machine-matched
  phrases were also removed from `data/explore_claims_machine.csv`. **Earlier commits still hold the short quotes.** Decide on that before the repository is made public.
- Taubman, GP Strategies, Tabula Rasa and Qualtrics are no longer highlights. AMRI, Morgans, Datto and Cotiviti stay, reworded, because they came from the random draw.

## 4. Words

"Kept" became "not raised". `later_change` marks deals where the price later fell, rose or was fought over. The "73% of other offers" is
replaced by 57%, which uses no hindsight. The coverage note and "read twice" were wrong and are corrected in `RESULT.md`.

## 5. Labels

The main labels are untouched. `labels/corrections.csv` lists four fixes, one of them new (ForgeRock). `labels/net_misses.csv` gains the audit's four
missed claims. They appear only in sensitivity rows. New: `labels/raises.csv` and `labels/signed_lower.csv`.

## 6. Where we differ from the audit

1. **Galaxy Gaming, $3.20.** The buyer said in advance that a counteroffer "would be" final. `PREREG.md` treats that wording as hedged, so by our own rule it is
   not a missed claim. It is listed as asked; without it the row reads 29 of 118, 24.6%.
2. **Meridian, $34.00.** Both of us count it as raised in the corrected row, because the range moved up to $34-35. But the deal signed at $34.00. If it is
   not raised, the corrected rate is 25 of 109, 22.9%.
3. **May 2023** was not all missed: 4 of 21 filings were read.
4. **ForgeRock and Thorne's Sponsor C** used almost the same words ("not at or above" a price). The audit drops the first and calls the second weak. We
   follow it on ForgeRock. Dropping both gives 27 of 136 for all bidders, 19.9%. Neither affects the winning-buyer count.
5. **Year weighting** gives 25.2% in our run against 25.3%. The difference does not matter.
