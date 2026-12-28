# Best and Final

When a buyer says "this is our best and final offer", how often does it later pay more?

Companies that agree to be bought must publish a diary of the talks. This project reads those diaries, finds the moments
when a buyer said its price was final, and checks what the same buyer did next.

Status: locked test in progress. The rules are in [PREREG.md](PREREG.md), everything tried is in
[RESEARCH_LEDGER.md](RESEARCH_LEDGER.md), and the outcome will be in `RESULT.md`.

## Run it

```
pip install -e .[test]
pytest
python -m best_and_final.build   <folder of filings, one .gz each>  <tables folder>
python -m best_and_final.review  <filings> <tables> <cards folder>
python -m best_and_final.score   <tables> <verified claims csv> models/frozen.joblib result.json
```

Filing text is not in this repository. Code is MIT licensed. Filings are public records on [SEC EDGAR](https://www.sec.gov/edgar).
