# Best and Final

When a buyer says "this is our best and final offer", how often does it later pay more?

Companies that agree to be bought publish a diary of the talks. This project reads those diaries, finds the moments when a buyer
said its price was final, and checks what the same buyer did next.

**About one time in four.** In all-cash US public-company deals that ended in a signed agreement (2022-2024 filings), the buyer that signed had
called a price final 110 times. It later offered more after 26 of them: 23.6%, with a 95% interval of 15% to 32%. For comparison, buyers
raised 73% of their other offers.

The rules were fixed before the filings were opened. Four of the five pass-or-fail tests passed; the fifth, on wording, did not.

- [RESULT.md](RESULT.md): every mark, the accuracy checks and the limits
- [PREREG.md](PREREG.md) and [AMENDMENTS.md](AMENDMENTS.md): the rules, and what changed before opening
- [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md): everything tried, failures included
- [labels/](labels): every hand verdict
- [game/](game): 39 checked claims for a guessing game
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
The verdicts were made by one reader, an AI model (Claude).
