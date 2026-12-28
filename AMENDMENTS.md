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
