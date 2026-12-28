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

All labels were made by one reader, an AI model (Claude). No filing text is stored here.
