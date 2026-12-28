"""The site and the picture and video page are built from web/*.json, and every figure on them is in those files."""

import csv
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sitegen"))
import build  # noqa: E402

SITE = (ROOT / "site" / "details" / "index.html").read_text(encoding="utf-8")  # the full page
FRONT = (ROOT / "site" / "index.html").read_text(encoding="utf-8")  # the short page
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
    for name in ("index.template.html", "details.template.html", "media.template.html"):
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
    ok |= {str(build.C["deals_listed"] - build.C["read"]), str(build.AXIS), str(build.FRONT["photo_year"])}
    for page in (FRONT, SITE, (ROOT / "sitegen" / "media.html").read_text(encoding="utf-8")):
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


def screens(page):
    """The words a reader sees, screen by screen. The game's own changing text is counted apart."""
    body = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", page[page.index("<body") :])
    return [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p))).strip() for p in re.split(r"(?=<section\b|<footer\b)", body)]


def count(text):
    return len([w for w in text.split() if re.search(r"\w", w)])


def game_data():
    return json.loads(re.search(r'id="data">(.*?)</script>', FRONT)[1])


def test_front_page_is_short():
    n = [count(t) for t in screens(FRONT)]
    assert sum(n) <= 250 and max(n) <= 60, n
    assert screens(FRONT)[0].replace("\xa0", " ") == f"Best and Final {build.LINE} Scroll" and count(build.LINE) <= 10
    play = next(t for t in screens(FRONT) if "Did the price go up?" in t)
    data = game_data()
    for r in data["rounds"]:  # the longest thing one round can show at once
        assert count(" ".join([play, r["say"], r["then"], r["after"], "Not this time. It stayed.", r["end"]])) <= 60
        assert data["close"]


def test_front_page_numbers():
    h, spark, text = build.H, build.SPARK, " ".join(screens(FRONT)).replace("\xa0", " ")
    V = list(csv.DictReader(open(ROOT / "labels" / "verified_claims.csv", encoding="utf-8")))
    won = [v for v in V if v["signed_buyer"] == "True"]
    up = sum(v["y"] == "1" for v in won)
    assert f"{up} of {len(won)}" in text and f"{len({v['acc'] for v in won})} US companies" in text
    assert f"About 1 in {round(len(won) / up)} " in text
    assert FRONT.count('<i class="up">') == up and FRONT.count('<i class="">') == len(won) - up
    steps = sorted(r["step_pct"] for r in build.R["rows"])
    assert sum(s < 5 for s in steps) > 0.8 * len(steps)  # "most raises were small"
    assert f"{build.money(spark['price_then'])} was final" in text and f"Then it was {build.money(spark['signed_price'])}" in text
    assert spark["period"] != "2022-2024" and "not counted here" in text


def test_front_page_rounds_match_their_records():
    V = list(csv.DictReader(open(ROOT / "labels" / "verified_claims.csv", encoding="utf-8")))
    data = game_data()
    for r in data["rounds"]:
        c = build.BY_ID[r["id"]]
        mine = [v for v in V if v["acc"].replace("-", "") in c["filing"]["url"] and abs(float(v["price"]) - c["price_then"]) < 0.001]
        assert [(v["signed_buyer"], v["y"]) for v in mine] == [("True", str(int(r["up"])))]  # one of the counted offers
        assert r["then"] in r["say"] and c["company"].split()[0].replace("'", "’") in r["say"]
        assert (r["then"], r["after"]) == (build.money(c["price_then"]), build.money(c["signed_price"]))
    assert [r["up"] for r in data["rounds"]].count(True) * build.ONE_IN == len(data["rounds"])
    assert "We picked these" in data["close"]


def test_front_page_says_the_weak_points():
    text = " ".join(screens(FRONT))
    for s in ("We can’t see the deals that died.", "AI read the papers. No person has checked its work.", "not investment advice", "Library of Congress"):
        assert s in text
    for w in ("bluff", "lied", "median", "interval", "percent"):
        assert w not in text.lower()


def test_links_and_old_addresses():
    pages = {"index.html": FRONT, "details/index.html": SITE}
    ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in pages.items()}
    for p, t in pages.items():
        links = re.findall(r'(?:href|src)="([^"]+)"', t) + [u.split()[0] for s in re.findall(r'srcset="([^"]+)"', t) for u in s.split(",")]
        for link in links:
            if link.startswith("http"):
                continue
            path, _, anchor = link.partition("#")
            target = ((ROOT / "site" / p).parent / path).resolve() if path else ROOT / "site" / p
            target = target / "index.html" if target.is_dir() else target
            assert target.exists(), (p, link)
            assert not anchor or anchor in ids[target.relative_to(ROOT / "site").as_posix()], (p, link)
    old = re.search(r"\^#\(([^)]+)\)", FRONT)[1].split("|")
    named = {a for a in old if "\\" not in a}
    assert named == {"game", "drawn", "picked", "finding", "stories", "limits"} <= ids["details/index.html"]
    assert not named & ids["index.html"]
