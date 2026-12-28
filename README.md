# Best and Final

**About 1 in 4 "final" offers went up.**

[![An auctioneer shouts for more, with one hand in the air. The words beside him say: About 1 in 4 "final" offers went up.](site/share.png)](https://fishman2341.github.io/best-and-final/)

When a company is for sale, a buyer often says "this is our final price." We read how 92 US companies were sold for cash.
The winning buyers said a price was final, or that they would go no higher, 110 times. They later offered more after 26 of them. Most raises were small.
We only see deals that got signed: if a buyer walked away, there was nothing to read. AI did the reading, and no person has checked its work.

[See it and try it](https://fishman2341.github.io/best-and-final/), or [go straight to the details](https://fishman2341.github.io/best-and-final/details/).

## The technical part

Companies that agree to be bought publish a diary of the talks. This project reads those diaries, finds the moments when a buyer
said its price was final, and checks what the same buyer did next.

**In 92 all-cash US public-company deals that ended in a signed agreement (filings from 2022-24 that we could read), the winning buyer called a price final, or said it would go no higher, 110 times. It later offered more after 26 of them: about one in four (95% interval 15% to 32%).**

For comparison, on the plain list of offers those buyers raised 19% of the offers they called final and 57% of their others. If only the last
"final" in each deal counts, 11% were raised.

The rules were fixed before the filings were opened. Four of the five pass-or-fail tests passed; the fifth, on wording, did not.
An audit then found that both forecast tests had passed with a leak. Corrected, the model does not clearly beat a simple rule on the main test, so we do not use it.

- [RESULT.md](RESULT.md): every mark, the accuracy checks and the limits
- [PREREG.md](PREREG.md) and [AMENDMENTS.md](AMENDMENTS.md): the rules, and what changed before opening
- [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md): everything tried, failures included
- [labels/](labels): every hand verdict
- [posttest/](posttest): everything computed after the test, with its code
- [game/](game): 39 checked claims for a guessing game, in our own words
- [web/](web): the numbers for a site, with a guide to each field
- [site/](site): the short page and the full page in `site/details/`, built from `web/` by [sitegen/](sitegen)
- [DATA_TERMS.md](DATA_TERMS.md): where the filings came from and what may be published

## Run it

```
pip install -e .[test]
pytest
python -m best_and_final.build   <folder of filings, one .gz each>  <tables folder>
python -m best_and_final.review  <filings> <tables> <cards folder>
python -m best_and_final.score   <tables> <verified claims csv> models/frozen.joblib result.json
```

Filing text is not in this repository. Code is MIT licensed. Filings are public records on [SEC EDGAR](https://www.sec.gov/edgar).
AI models did all the reading; no person has checked the labels.

We found no published count of how often a "final" merger price is later raised. Close work:
[Liu, Officer and Tu](https://www.aeaweb.org/conference/2024/program/paper/rntssT5k) on how merger bids proceed, and
[Gorbenko, Green and Mirani](https://www.brettgreen.info/drafts/deal_terms.pdf) on every formal offer in 673 mergers.
