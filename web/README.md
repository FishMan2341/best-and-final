# Numbers for the site

Eight JSON files, written by `python -m posttest.build_web` from the labels and result files. Do not edit them by hand. `tests/test_web.py` recounts
them from the labels. Rates ending in `_pct` are percentages. `low` and `high` are the ends of the 95% interval, or of the range where the file says so.
Prices are US dollars per share. Dates are year-month-day. `null` means none or not known.

**Rules for the page**

- Use `main_sentence` as written. Say "raised" and "not raised", never "kept".
- Say that AI models did the reading and no person has checked it.
- No quotes. The paraphrases are our words, so do not put them in quotation marks.
- A higher offer is normal bargaining. Never say a buyer lied or bluffed.
- Keep the page non-commercial and show the `credits`.

## summary.json

| Field | Meaning |
|---|---|
| `main_sentence` | The result in words. Use it everywhere |
| `headline` | Claims, deals, how many were raised or not, the rate and its interval |
| `not_raised_means` | Caveat to show near the "not raised" number |
| `final_versus_other_offers.show_this` | 19% of offers called final were later raised, against 57% of the same buyers' other offers |
| `...timing_check` | Same, counting only what the buyer had said by that day |
| `...tidied_version` | 18% against 73%. Uses hindsight. Show only with its explanation, or leave it out |
| `...caution` | Why these counts are not 26 of 110, and what they do not prove |
| `simple_table` | Offers and raises by round, called final or not. Shown instead of a forecast model. Several cells are small |
| `second_test` | The 2025 check: 1 of 9, too few to decide anything |

## definitions.json

`plain_range` is the short text. `ways` lists each way of counting: `raised`, `out_of`, `unit` (claims or deals), the rate, its interval, and `basis`
(planned before the test, or added after it). `from_the_audit` holds the auditor's own counts. `by_filing_year` gives raw counts;
`weighted_by_year_pct` puts the years back to their true mix. `check` is used by the tests.

## coverage.json

`deals_listed` = `read` + `skipped` + `not_in_copy` (missing from the copy of the filings we used). `by_year` splits this. `with_readable_diary` and `all_cash` narrow
the filings read down to the ones that count. The three text fields explain the gaps.

## wording.json

Raised share for all bidders by wording. `gap_points` is the difference in percentage points. `reading` says what it means: no clear difference.

## raises.json

The 26 raised claims of winning buyers.

| Field | Meaning |
|---|---|
| `first_step` | From the price called final to the buyer's next higher price. `low` and `high` are the smallest and largest |
| `up_to_signed_price` | From the price called final to the final agreed price |
| `days` | Days from the claim to the next higher price; `same_day` and `within_7_days` count claims |
| `what_came_before` | What the filing reports just before the raise. Not proof of the cause |
| `rows` | One row per claim. `before` is the group and `before_note` the detail. `doubtful` marks Vizio, later judged conditional |
| `signed_lower` | Seven prices that were not raised, where the buyer then signed lower |

## claims.json

The 39 game claims. Show `notice`: 18 of 39 were raised, which is not the true rate.

| Field | Meaning |
|---|---|
| `id` | 1 to 39, stable |
| `set` | `random`, `highlight` or `not_featured` (true as worded, but a poor example; see `not_featured_because`) |
| `story_rank` | 1 to 5 for the best stories for a reader new to finance |
| `period` | `2016-2021` (exploration) or `2022-2024` (the test) |
| `company`, `buyer`, `date`, `price_then` | Who said it, when, and at what price |
| `paraphrase` | What the buyer said, in our words. Show this before the guess |
| `wording_strength` | `called_final`, `would_not_go_higher` or `other` (best price, best offer) |
| `wording_detail` | How strong the words were, in plain English |
| `outcome` | `raised` or `not raised` |
| `next_higher_price` | The first higher price from the same buyer |
| `before_the_raise` | `seller_pushback`, `rival_bid` or `other`; `null` if not raised |
| `price_path` | Steps in date order. `event` is `claim`, `raise`, `lower`, `first_signing`, `signed` or `cut_after_signing` |
| `signed_price`, `signed_date`, `signed_by_this_buyer` | The final agreement. If `signed_by_this_buyer` is false, another buyer won |
| `what_happened` | The answer text. Show it after the guess |
| `later_change` | Price later lowered, cut, raised after signing, or a buyer that tried to leave. `source` is set when it is not from the filing. `null` means none known to us |
| `filing` | Form, section name, accession number and sec.gov link |

## forecast.json

For the record only: `show_on_site` is false. It holds the original forecast (with the leak) beside the corrected one and the simple rule.

## limits.json

`limits` and `do_not_say` are for the page and its captions. `prior_work` and `prior_work_sentence` cite the closest papers. `credits` must appear on the page.
