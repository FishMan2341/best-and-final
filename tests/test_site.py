"""The site and the picture and video page are built from web/*.json, and every figure on them is in those files."""

import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sitegen"))
import build  # noqa: E402

SITE = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def words(page):
    page = re.sub(r"<(script|style|head)\b.*?</\1>", " ", page, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", page))


def forms(x, out):
    """Every way a number in the JSON may be printed."""
    if isinstance(x, dict):
        [forms(v, out) for v in x.values()]
    elif isinstance(x, list):
        [forms(v, out) for v in x]
    elif isinstance(x, str):
        out.update(NUM.findall(x))
        out.update(str(int(n)) for n in re.findall(r"\d+", x))
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        x = abs(x)
        out.update({f"{x:g}", str(x), f"{x:,.2f}", f"{x:.1f}", f"{round(x)}"})
        if x < 1:
            out.add(f"{round(100 * x)}")
    return out


def test_pages_are_a_fresh_build():
    subprocess.run([sys.executable, "sitegen/build.py", "--check"], cwd=ROOT, check=True)


def test_templates_hold_no_typed_figures():
    for name in ("index.template.html", "media.template.html"):
        t = (ROOT / "sitegen" / name).read_text(encoding="utf-8")
        t = re.sub(r"\{\{.+?\}\}", " ", t, flags=re.S)
        assert not NUM.findall(words(t)), name
        for a in re.findall(r'(?:content|alt|aria-label)="([^"]*)"', t):
            assert not re.search(r"\d", a) or a in ("1200", "630", "#c4e6cb") or "width=" in a, a
        for title in re.findall(r"<title>(.*?)</title>", t):
            assert not re.search(r"\d", title)


def test_every_figure_shown_is_in_the_json():
    ok = forms(build.W, set())
    for c in build.CLAIMS:  # differences worked out from two prices in the same record
        if c["next_higher_price"]:
            gap = c["next_higher_price"] - c["price_then"]
            ok |= {f"{gap:,.2f}", f"{100 * gap / c['price_then']:.1f}"}
    ok |= {str(build.C["deals_listed"] - build.C["read"]), str(build.AXIS)}
    for page in (SITE, (ROOT / "sitegen" / "media.html").read_text(encoding="utf-8")):
        stray = {n for n in NUM.findall(words(page)) if n not in ok and n.lstrip("0") not in ok}
        assert not stray, stray


def test_each_offer_shows_its_own_record():
    for c in build.CLAIMS:
        found = re.search(rf'<article class="claim" id="claim-{c["id"]}" data-out="(\w+)">(.*?)</article>', SITE, re.S)
        if c["set"] == "not_featured":
            assert not found
            continue
        out, body = found.groups()
        assert out == ("raised" if c["outcome"] == "raised" else "not")
        text = words(body)
        for s in (c["company"], c["buyer"], c["paraphrase"], c["what_happened"]):
            assert s in text
        assert c["filing"]["url"] in body
        shown = [float(x.replace(",", "")) for x in re.findall(r'<b class="price">\$([\d,.]+)</b>', body)]
        assert shown[0] == c["price_then"]
        want = {p["price"] for p in c["price_path"]} | ({c["signed_price"]} if not c["signed_by_this_buyer"] else set())
        assert set(shown) == want
        assert max(shown[1:], default=0) >= (c["next_higher_price"] or 0)


def test_sets_and_order():
    drawn, picked = build.drawn_order(), build.picked_order()
    n = build.SETS
    assert (len(drawn), sum(c["outcome"] == "raised" for c in drawn)) == (n["random"]["claims"], n["random"]["raised"])
    assert (len(picked), sum(c["outcome"] == "raised" for c in picked)) == (n["highlight"]["claims"], n["highlight"]["raised"])


def test_words_we_do_not_use():
    text = words(SITE).lower()
    for w in ("bluff", "honest", " kept", "first ever", "first count"):
        assert w not in text
    assert "no person has checked the labels" in text and "not investment advice" in text
    for c in build.CLAIMS:  # paraphrases are never put in quotation marks
        assert not re.search(r'["“”]\s*' + re.escape(html.escape(c["paraphrase"], quote=True)), SITE)
    for credit in build.L["credits"]:
        assert html.escape(credit) in SITE
