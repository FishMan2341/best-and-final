# Guessing game material

`claims.json` and `claims.csv` hold the same 39 claims. The player sees the quote and guesses whether the buyer later offered more.

- `random` (20 claims, 4 raised): 14 from a plain random draw of 2016-2021 claims (2 raised), plus 6 drawn at random from the 2022-2024 test within
  raised and kept so that the set matches the true rate of about one in five. One drawn claim (Walmart and Vizio) was replaced by the next in the draw
  because it turned out to be conditional.
- `highlight` (19 claims, 14 raised): picked by hand because they are striking. **Never use these to suggest a rate.**

Each entry was checked twice by script against the filing: once in the parsed diary (quote, price nearby, later price afterwards) and once in the raw
text (quote word for word, signed price). The dates were set by reading. `next_higher_price` is the buyer's next higher price;
`signed_price` is the final agreed one.

Before publishing, compare every quote with the original at its sec.gov link. The checks above used a mirror's text (see `../DATA_TERMS.md`).

A raised offer is normal bargaining. Do not describe a buyer as lying or bluffing.
