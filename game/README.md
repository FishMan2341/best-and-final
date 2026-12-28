# Guessing game material

`claims.json` and `claims.csv` hold the same 39 claims. The player reads what the buyer said and guesses whether it later offered more.

**There are no quotes.** Each claim has a short paraphrase in our own words, the strength of the wording, the section of the filing and a sec.gov link.
Field by field: [../web/README.md](../web/README.md).

- `random` (20 claims, 4 raised): 14 from a plain random draw of 2016-2021 claims (2 raised), plus 6 drawn at random from the 2022-2024 test within
  raised and not raised, so that the set matches a rate of about one in five. One drawn claim (Walmart and Vizio) was replaced by the next in the
  draw because it turned out to be conditional.
- `highlight` (15 claims, 10 raised): picked by hand because they are striking.
- `not_featured` (4 claims, all raised): accurate as worded, but not good examples. The reason is in `not_featured_because`.

**18 of the 39 were raised. This is not a fair sample. Never use the game to suggest a rate, and tell the player so.**

Prices are checked by `posttest/check_prices.py` against the filing text: the claim, every later step, the signed price, the signing date, and
that no price in between was missed. `check_anchors.csv` holds the sentence number of each claim. The check used a mirror's text, not sec.gov.
Two later events come from outside the filing: Taubman's price cut and the closing of the Twitter deal. Their `later_change` has a source link.

A higher offer is normal bargaining. Do not describe a buyer as lying or bluffing. Say "not raised": some of those buyers signed at a lower price.
