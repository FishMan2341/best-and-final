"""Checks every figure in the LinkedIn post against web/*.json.  python sitegen/check_post.py <post.md>"""

import re
import sys
from pathlib import Path

import build
from build import C, D, FRONT, H, L, ONE_IN, R, SPARK, usd

way = {w["name"]: w["rate_pct"] for w in D["ways"] + D["from_the_audit"]}
before = {b["key"]: b["claims"] for b in R["what_came_before"]}
agree = re.search(r"(\d+) of (\d+) claims", " ".join(L["limits"])).groups()
rival = re.search(r"by (\d) p\.m\..*the rival at (\$[\d.]+)\.", SPARK["what_happened"]).groups()
FACTS = {
    f"${SPARK['price_then']:.0f}", usd(SPARK["next_higher_price"]), *rival, SPARK["date"][:4],
    str(H["claims"]), str(H["raised"]), "1", str(ONE_IN), *build.INTERVAL.split(" to "), f"{way['Last final price in each deal']:.0f}%",
    str(build.CENTS), f"{R['first_step']['percent']['median']}%", str(before["seller_pushback"]),
    str(C["read"]), str(C["deals_listed"]), "2023", *agree, str(FRONT["photo_year"]),
}
MEDIA = {"14"}  # seconds of video

text = Path(sys.argv[1]).read_text(encoding="utf-8")
body = re.sub(r"https?://\S+|`[^`]+`", " ", text)  # links and file names
figures = re.findall(r"\$?\d+(?:,\d{3})*(?:\.\d+)?%?", body)
stray = [f for f in figures if f not in FACTS | MEDIA]
post = text.split("---")[0].split("\n", 1)[1]
n = len(re.sub(r"#\w+", "", post).split())
print(f"{len(figures)} figures, {len(stray)} not in the JSON {stray}; the post is {n} words, {len(re.findall(r'#[A-Za-z]+', post))} hashtags")
sys.exit(bool(stray) or n > 70)
