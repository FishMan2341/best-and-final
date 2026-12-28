# What may be published, and from where

Read on 2026-12-28. This is a careful reading, not legal advice.

| Source | Stated terms | Used for |
|---|---|---|
| `anonymous-md/EDGAR_FILINGS_DATASET` on Hugging Face (2022 to mid 2025, revision `caa29e5`) | **CC BY-NC 4.0.** Non-commercial, credit required, "Derivative works must keep this notice". Its datasheet says "Commercial product training: forbidden". It describes the raw filings as public domain and points to SEC EDGAR for them | Text of the locked set |
| `anonymous-md/EDGAR_FILINGS_DATASET_2016_2021` (revision `d05797f`) | **No licence and no card.** No permission is stated | Text of the exploration set |
| `alea-institute/kl3m-index-edgar-filings` (revision `08a7951`) | **CC BY 4.0.** Credit required | List of deals: names, dates, accession numbers |
| SEC EDGAR | The SEC's website policy says its information "may be copied or further distributed" without its permission, and its FAQ says EDGAR public filing content is free to reuse. It asks to be cited | Links; the right source for quotes |

## Can be published now

- Code (MIT), counts, rates, intervals and charts.
- Facts typed from the filings: company, buyer, date, price, later price, signed price, accession number, sec.gov link.
- Our own labels (genuine or not, raised or not).
- Credit line for the deal list: "Deal index from kl3m-index-edgar-filings by the ALEA Institute, CC BY 4.0, filtered."

- Our own short paraphrases of what a buyer said, with the link and section name.

## Photos on the short page

Both are by Russell Lee, 1939, from the Farm Security Administration collection at the Library of Congress, which lists them as public domain
with no known restrictions. They show a horse sale in Eldorado, Texas, and have nothing to do with any deal in the data.

- [Auctioneer at horse sale](https://www.loc.gov/item/2017741448/), LC-USF33-012537-M3
- [Spectators at a horse sale](https://www.loc.gov/item/2017741450/), LC-USF33-012524-M2

We cropped them and printed them in two colours ([sitegen/photos.py](sitegen/photos.py)). Nothing in them was moved, added or removed.

## Quotes: none for now

No quote is published. Early commits contain short excerpts from public SEC filings; they were read through the mirrors named above and not checked against sec.gov. If one is wanted later, take it from the SEC:

- **Every quote shown in the game or a post.** The claims were read in the mirrors' converted text. Open each sec.gov link, copy the words from the
  filing itself, and cite the filing. That gives an accurate quote and removes any reliance on the mirrors' terms. It matters most for 2016-2021 quotes.
- Any longer passage, or any full diary.

## Do not publish

- Mirror text in bulk, parquet pieces, or a dataset of filing passages taken from the mirrors.
- For a public copy of this repository, consider leaving out `models/frozen.joblib` and `data/explore_offers.csv`: they are numbers, but they come from
  the 2016-2021 mirror, which has no licence. Push only `main` and the tags. Earlier commits hold 39 short quotes.
- The fitted model as part of a paid product without a fresh build from SEC text. It was fitted on features read from mirror text.

## Practical note

EDGAR refused automated requests that used only a generic client name. The SEC asks automated clients to identify themselves with a contact.
Nobody's contact details were used, so nothing here was downloaded from EDGAR. A person can open the 25 to 40 game links in a browser.
