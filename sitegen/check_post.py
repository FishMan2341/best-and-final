"""Checks every figure in the LinkedIn post against web/*.json.  python sitegen/check_post.py <post.md>"""

import re
import sys
from pathlib import Path

import build
from build import C, D, F, H, L, R, SETS, SPARK, STEP, pct, usd

EVER = next(c for c in build.CLAIMS if c["story_rank"] == 2)
way = {w["name"]: w["rate_pct"] for w in D["ways"] + D["from_the_audit"]}
before = {b["key"]: b["claims"] for b in R["what_came_before"]}
model = F["cleaned_offers_main_test"]["corrected"]
agree = re.search(r"(\d+) of (\d+) claims", " ".join(L["limits"])).groups()
rival = re.search(r"by (\d) p\.m\..*the rival at (\$[\d.]+)\.", SPARK["what_happened"]).groups()
cents = f"{100 * R['first_step']['dollars']['median']:.0f}"
FACTS = {
    f"${SPARK['price_then']:.0f}", usd(SPARK["price_then"]), usd(SPARK["next_higher_price"]), usd(SPARK["next_higher_price"] - SPARK["price_then"]),
    pct(STEP), usd(EVER["price_then"]), usd(EVER["signed_price"]), rival[1], rival[0],
    str(H["deals"]), str(H["claims"]), str(H["raised"]), cents, f"{R['first_step']['percent']['median']}%", str(SETS["random"]["claims"]),
    build.LEVEL + "%", *build.INTERVAL.split(" to "),
    f"{way['Winning buyer, clear claims only']:.0f}%", f"{way['Winning buyer, hedged claims and plain refusals too']:.0f}%",
    f"{way['All bidders, main count']:.0f}%", f"{way['Last final price in each deal']:.0f}%",
    str(before["seller_pushback"]), str(before["rival_bid"]), str(before["other"]), str(C["read"]), str(C["deals_listed"]), "2023", *agree,
    str(model["model"][0]), str(model["simple_rule"][0]), *(p["what"].split(" deals")[0] for p in L["prior_work"][:1]),
    re.search(r"(\d+) US mergers", L["prior_work"][1]["what"]).group(1), SPARK["date"][:4], str(int(SPARK["date"][8:])),
}
MEDIA = {"16"}  # seconds of video

text = Path(sys.argv[1]).read_text(encoding="utf-8")
body = re.sub(r"https?://\S+|`[^`]+`", " ", text)  # links and file names
figures = re.findall(r"\$?\d+(?:,\d{3})*(?:\.\d+)?%?", body)
stray = [f for f in figures if f not in FACTS | MEDIA]
post = text.split("---")[0].split("\n", 1)[1]
n = len(re.sub(r"#\w+", "", post).split())
print(f"{len(figures)} figures, {len(stray)} not in the JSON {stray}; the post is {n} words, {len(re.findall(r'#[A-Za-z]+', post))} hashtags")
sys.exit(bool(stray) or n >= 150)
