# Hand labels, locked period (2022-2024)

- `pass1.csv`: verdict on every candidate card, made with the outcome hidden and committed before any outcome was opened.
  `G` genuine, `H` hedged or conditional, `D` plain refusal of one request, `X` not a cash price per share, `N` not a claim.
- `repeat_check.csv`: 60 random cards judged a second time in a new order.
- `verified_claims.csv`: one row per deal, buyer and price, with the outcome (pass 2).
- `excluded_claims.csv`: genuine statements left out because the price was not all cash per share.
- `pass1_errors.csv`: first-pass verdicts that the outcome pass showed to be wrong. The main result keeps the first verdicts;
  a corrected result is shown beside it.

Reading rules settled in pass 2, before scoring: where a bid was made as a total value and the filing itself gives the price per
share, that price is used; a stated ceiling ("not above $X") is a claim at $X; "low $40s" counts as above $40.

Added after the test:

- `corrections.csv`: four known errors in the main labels, used only in the corrected counts.
- `net_misses.csv`: ten claims the net missed, six found by us and four by the auditor. Never in the main count.
- `raises.csv`: for each of the 28 raised claims, the next higher price, its date, and what came just before. `next_price` is empty for Alteryx's
  Sponsor A, which named only a range. `verified_claims.csv` often gives the last higher price instead of the next one.
- `signed_lower.csv`: seven claims that were not raised and where the buyer then signed at a lower price.

An AI model (Claude) made all labels. A second model from the same family read the same 140 claims in the audit. No person has checked them.
No filing text is stored here.
