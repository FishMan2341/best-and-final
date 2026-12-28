"""Builds the front page, the details page and the picture and video page from web/*.json.

    python sitegen/build.py            writes the files
    python sitegen/build.py --check    fails if the committed files differ from a fresh build

The templates hold no figures. Every number comes through a {{ expression }} that reads the JSON.
"""

import html
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "sitegen"
W = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "web").glob("*.json")}
URL = "https://fishman2341.github.io/best-and-final/"
REPO = "https://github.com/FishMan2341/best-and-final"
FIRST = 27  # the claim a visitor meets first; the other drawn claims follow in a shuffled order
SEED = 11
MONTHS = "January February March April May June July August September October November December".split()

S, D, C, R, L, F = (W[k] for k in ("summary", "definitions", "coverage", "raises", "limits", "forecast"))
H = S["headline"]
CLAIMS = W["claims"]["claims"]
BY_ID = {c["id"]: c for c in CLAIMS}
e = lambda s: html.escape(str(s), quote=True)


def usd(x):
    return f"${x:,.2f}"


def plain(x):
    """45.0 -> 45, 2.5 -> 2.5"""
    return f"{x:g}"


def pct(x):
    return f"{x:.1f}%"


def day(iso, year=True, short=False):
    d = date.fromisoformat(iso)
    m = MONTHS[d.month - 1]
    return f"{d.day} {m[:3] if short else m}" + (f" {d.year}" if year else "")


def more(base, price):
    return f"{usd(price - base)} more ({pct(100 * (price - base) / base)})"


ONES = "zero one two three four five six seven eight nine ten".split()


def word(n):
    return ONES[n] if n <= 10 else str(n)


# ---------- the price path ----------

LATER_FINALS = {(r["company"], r["claim_date"], r["price_called_final"]) for r in R["rows"]}


def columns(c):
    """Path points for drawing. A signing at the price just offered joins that step."""
    cols = []
    for p in c["price_path"]:
        ev = p["event"]
        if ev == "signed" and cols and cols[-1]["price"] == p["price"] and cols[-1]["ev"] != "claim":
            cols[-1]["signed"] = p["date"]
            continue
        cols.append({"date": p["date"], "price": p["price"], "ev": ev, "signed": None})
    if not c["signed_by_this_buyer"]:
        cols.append({"date": c["signed_date"], "price": c["signed_price"], "ev": "other", "signed": None})
    for k in cols[1:]:
        k["final"] = (c["company"], k["date"], k["price"]) in LATER_FINALS and k["ev"] == "raise"
    return cols


def stage(c):
    cols, base = columns(c), c["price_then"]
    if c["wording_strength"] == "called_final":
        said = "called final"
    elif c["wording_strength"] == "would_not_go_higher":
        said = "would go no higher"
    else:
        said = "called its best"
    span_years = len({k["date"][:4] for k in cols}) > 1
    dip = max([0] + [100 * (base - k["price"]) / base for k in cols])
    chars = max(len(usd(k["price"])) for k in cols)
    top = max(0, max(100 * (k["price"] - base) / base for k in cols))
    out = []
    for i, k in enumerate(cols):
        lift = 100 * (k["price"] - base) / base
        when = day(k["date"], year=span_years, short=True)
        if k["ev"] == "claim":
            what = said
        elif k["ev"] == "first_signing":
            what = "signed"
        elif k["ev"] == "signed":
            what = "signed"
        elif k["ev"] == "other":
            what = "another buyer signed"
        elif k["ev"] == "lower":
            what = "lowered"
        elif k["ev"] == "cut_after_signing":
            what = "cut after signing"
        else:
            what = "called final" if k["final"] else "offered"
        if k["signed"]:
            if k["signed"] == k["date"]:
                what += ", signed"
            else:
                what += f", signed {day(k['signed'], year=span_years, short=True)}"
        if k["ev"] == "claim":
            cls = "col said"
        else:
            kind = "other" if k["ev"] == "other" else "down" if lift < 0 else "up" if lift > 0 else "flat"
            cls = f"col later {kind}" + (" fin" if k.get("final") else "")
        style = f"--p:{abs(lift):.3f};--i:{i}"
        out.append(
            f'<li class="{cls}" style="{style}"><span class="top"><b class="price">{usd(k["price"])}</b><i class="step"></i></span>'
            f'<span class="when"><b>{e(when)}</b> {e(what)}</span></li>'
        )
    return f'<ol class="stage" style="--n:{len(cols)};--c:{chars};--dip:{dip:.3f};--max:{top:.3f}">' + "".join(out) + "</ol>"


def verdict(c):
    if c["outcome"] == "raised":
        gap = c["next_higher_price"] - c["price_then"]
        return f"Raised. The next price was {usd(gap)} higher ({pct(100 * gap / c['price_then'])})."
    return "Not raised."


def filing(c):
    f = c["filing"]
    s = f'<a href="{e(f["url"])}">Filing on sec.gov</a> ({e(f["form"])}, {e(f["section"])})'
    if c["later_change"] and c["later_change"]["source"]:
        host = re.sub(r"^www\.", "", c["later_change"]["source"].split("/")[2])
        s += f'. Later events: <a href="{e(c["later_change"]["source"])}">{e(host)}</a>'
    return s


def claim(c, n):
    return (
        f'<article class="claim" id="claim-{c["id"]}" data-out="{"raised" if c["outcome"] == "raised" else "not"}">'
        f'<div class="offer"><h3 tabindex="-1">{e(c["buyer"])}<span> bidding for </span>{e(c["company"])}</h3>'
        f'<p class="say">{e(c["paraphrase"])}</p><p class="date">{day(c["date"])}</p></div>'
        f"{stage(c)}"
        f'<details class="reveal"><summary>Show what happened</summary></details>'
        f'<div class="ans"><p class="verdict">{e(verdict(c))}</p><p>{e(c["what_happened"])}</p><p class="src">{filing(c)}</p></div>'
        f"</article>"
    )


def in_set(name):
    return [c for c in CLAIMS if c["set"] == name]


def drawn_order():
    rest = [c for c in in_set("random") if c["id"] != FIRST]
    random.Random(SEED).shuffle(rest)
    return [BY_ID[FIRST]] + rest


def picked_order():
    rest = in_set("highlight")
    lead = [c for c in rest if c["story_rank"] == 1]
    rest = [c for c in rest if c["story_rank"] != 1]
    random.Random(SEED).shuffle(rest)
    return lead + rest


def game(cs):
    return "\n".join(claim(c, i) for i, c in enumerate(cs))


def story(rank):
    c = next(c for c in CLAIMS if c["story_rank"] == rank)
    lo, hi = map(int, c["period"].split("-"))
    where = "" if c["period"] == "2022-2024" else f" From our {lo} to {hi} reading, so not one of the {H['claims']}."
    return (
        f'<article class="story open"><div class="tell"><h3>{e(c["buyer"])} and {e(c["company"])}</h3>'
        f'<p>{e(c["paraphrase"])}</p><p>{e(c["what_happened"])}</p>'
        f'<p class="src">{day(c["date"])}.{where} {filing(c)}</p></div>{stage(c)}</article>'
    )


# ---------- charts ----------


def marks():
    """One mark per claim by the winning buyer, in rows by filing year. Raised ones are lifted."""
    rows = []
    for y in D["by_filing_year"]:
        m = "".join(f'<i class="{"up" if i < y["raised"] else ""}"></i>' for i in range(y["claims"]))
        rows.append(
            f'<div class="yr"><p>Filed in <b>{y["year"]}</b> {y["raised"]} of {y["claims"]} raised</p>'
            f'<div class="row" role="img" aria-label="Filed in {y["year"]}: {y["raised"]} of {y["claims"]} raised">{m}</div></div>'
        )
    assert sum(y["claims"] for y in D["by_filing_year"]) == H["claims"]
    assert sum(y["raised"] for y in D["by_filing_year"]) == H["raised"]
    return "".join(rows)


WAY_TEXT = {
    "Winning buyer, main count": ("Winning buyers, our main count", 0),
    "Winning buyer, clear claims only": ("Only the claims an audit called clear", 1),
    "Winning buyer, hedged claims and plain refusals too": ("Hedged claims and plain refusals added, by the audit", 2),
    "Winning buyer, known label errors fixed": ("Known reading errors fixed", 3),
    "Winning buyer, plus ten claims we first missed": ("Ten claims we first missed added", 4),
    "First final price in each deal": ("Only the first final price in each deal", 5),
    "All bidders, main count": ("All bidders, losers included", 6),
    "All bidders, clear claims only": ("All bidders, only the clear claims", 7),
    "Last final price in each deal": ("Only the last final price in each deal", 8),
}
AXIS = 40


def ways():
    pool = [w for w in D["ways"] + D["from_the_audit"] if w["name"] in WAY_TEXT]
    assert len(pool) == len(WAY_TEXT)
    pool.sort(key=lambda w: WAY_TEXT[w["name"]][1])
    out = []
    for w in pool:
        x = lambda v: f"{100 * v / AXIS:.2f}%"
        n = f"{w['raised']} of {w['out_of']}" if "raised" in w else w["note"]
        band = f'<i class="band" style="left:{x(w["low_pct"])};right:{100 - 100 * w["high_pct"] / AXIS:.2f}%"></i>' if "low_pct" in w else ""
        rng = f"{w['low_pct']:.1f}% to {w['high_pct']:.1f}%" if "low_pct" in w else "no interval"
        val = pct(w["rate_pct"]) if "raised" in w else f"about {w['rate_pct']:.0f}%"
        lead = {0: " main", 8: " last"}.get(WAY_TEXT[w["name"]][1], "")
        out.append(
            f'<tr class="{lead.strip()}"><th scope="row">{WAY_TEXT[w["name"]][0]}<small>{n}</small></th>'
            f'<td class="plot" aria-hidden="true"><span>{band}<i class="dot" style="left:{x(w["rate_pct"])}"></i></span></td>'
            f'<td class="val">{val}<small>{rng}</small></td></tr>'
        )
    return "".join(out)


def bars():
    t = S["final_versus_other_offers"]["show_this"]
    out = []
    for key, name in (("called_final", "Offers called final"), ("other_offers", "The same buyers' other offers")):
        r = t[key]
        out.append(
            f'<div class="bar"><p>{name}</p><div class="track"><i style="width:{r["raised_pct"]}%"></i></div>'
            f'<p class="n"><b>{pct(r["raised_pct"])}</b> {r["raised"]} of {r["offers"]} later raised</p></div>'
        )
    return "".join(out)


def rounds():
    cell = lambda r: f"{r['raised']} of {r['offers']}"
    return "".join(
        f'<tr><th scope="row">{r["round"]}</th><td>{cell(r["called_final"])}</td><td>{cell(r["other_offers"])}</td></tr>'
        for r in S["simple_table"]["rows"]
    )


def raise_steps():
    rows = sorted(R["rows"], key=lambda r: (r["step_pct"], r["step_dollars"]))
    out = []
    for r in rows:
        d = "the same day" if r["days_to_raise"] == 0 else "a day later" if r["days_to_raise"] == 1 else f"{r['days_to_raise']} days later"
        tip = f"{r['company']}, {r['buyer']}: {usd(r['price_called_final'])} to {usd(r['next_price'])}, {pct(r['step_pct'])}, {d}"
        out.append(f'<i style="--p:{r["step_pct"]}" data-tip="{e(tip)}"></i>')
    return "".join(out)


def raise_table():
    rows = sorted(R["rows"], key=lambda r: (r["step_pct"], r["step_dollars"]))
    return "".join(
        f'<tr><th scope="row">{e(r["company"])}<small>{e(r["buyer"])}</small></th><td>{usd(r["price_called_final"])}</td><td>{usd(r["next_price"])}</td>'
        f'<td>{pct(r["step_pct"])}</td><td>{r["days_to_raise"]}</td><td>{usd(r["signed_price"])}</td>'
        f'<td class="why">{e(r["before_note"][0].upper() + r["before_note"][1:])}{". " + e(r["doubtful"][0].upper() + r["doubtful"][1:]) if r["doubtful"] else ""}</td></tr>'
        for r in rows
    )


def before():
    notes = [r["before_note"] for r in R["rows"] if r["before"] == "other"]
    other = f": {e(notes[0])}" if len(notes) == 1 else ""
    return "".join(
        f'<li><b>{b["claims"]}</b><span>{e(b["label"])}{other if b["key"] == "other" else ""}</span></li>'
        for b in R["what_came_before"]
    )


def all_claims():
    name = {"random": "Drawn at random", "highlight": "Picked by hand", "not_featured": "Left out of the game"}
    out = []
    for c in CLAIMS:
        res = f"Raised to {usd(c['next_higher_price'])}" if c["outcome"] == "raised" else "Not raised"
        why = f"<small>{e(c['not_featured_because'][0].upper() + c['not_featured_because'][1:])}</small>" if c["not_featured_because"] else ""
        out.append(
            f'<tr><th scope="row">{e(c["company"])}<small>{e(c["buyer"])}</small></th><td>{day(c["date"], short=True)}</td><td>{usd(c["price_then"])}</td>'
            f'<td>{res}</td><td class="why">{name[c["set"]]}{why}</td><td><a href="{e(c["filing"]["url"])}" aria-label="Filing for {e(c["company"])}">Filing</a></td></tr>'
        )
    return "".join(out)


def limits():
    return "".join(f"<li>{e(x)}</li>" for x in L["limits"])


def prior():
    return "".join(
        f'<li>{e(p["authors"])}, <a href="{e(p["url"])}">{e(p["title"])}</a> ({p["year"]}). {e(p["what"])}</li>' for p in L["prior_work"]
    )


SETS = W["claims"]["sets"]
LEVEL = re.search(r"(\d+)% interval", S["main_sentence"]).group(1)
FC = F["cleaned_offers_main_test"]["corrected"]
SPARK = next(c for c in CLAIMS if c["story_rank"] == 1)
STEP = round(100 * (SPARK["next_higher_price"] - SPARK["price_then"]) / SPARK["price_then"], 3)
GRID = "".join(f'<i class="{"up" if i < H["raised"] else ""}"></i>' for i in range(H["claims"]))
INTERVAL = re.search(r"interval (\d+% to \d+%)", S["main_sentence"]).group(1)
assert "about one in four" in S["main_sentence"]
assert SETS["random"] == {"claims": len(in_set("random")), "raised": sum(c["outcome"] == "raised" for c in in_set("random"))}
assert SETS["highlight"] == {"claims": len(in_set("highlight")), "raised": sum(c["outcome"] == "raised" for c in in_set("highlight"))}


# ---------- the front page ----------

FRONT = json.loads((HERE / "front.json").read_text(encoding="utf-8"))


def money(x):
    """91.0 -> $91, 114.5 -> $114.50"""
    return f"${x:,.0f}" if x == int(x) else usd(x)


ONE_IN = round(H["claims"] / H["raised"])
CENTS = round(100 * R["first_step"]["dollars"]["median"])
LINE = f"About 1 in {ONE_IN} “final” offers went up."
STORY = (
    f"Roche called {money(SPARK['price_then'])} a share its best and final offer for Spark, a drug company. "
    f"The same day, it signed at {money(SPARK['signed_price'])}."
)
SHARE_ALT = f"An auctioneer shouts for more, with one hand in the air. The words beside him say: {LINE}"
assert SPARK["date"] == next(p["date"] for p in SPARK["price_path"] if p["event"] == "signed")
assert SPARK["signed_price"] == SPARK["next_higher_price"]


def front_rounds():
    out = []
    for r in FRONT["rounds"]:
        c = BY_ID[r["id"]]
        up = c["outcome"] == "raised"
        assert c["period"] == "2022-2024" and c["signed_by_this_buyer"] and (c["signed_price"] > c["price_then"]) == up
        gap = c["signed_price"] - c["price_then"]
        fields = dict(then=money(c["price_then"]), signed=money(c["signed_price"]), step=f"{100 * gap:.0f}")
        out.append(
            dict(id=c["id"], say=r["say"].format(**fields), end=r["end"].format(**fields), up=up, then=fields["then"], after=fields["signed"], step=round(100 * gap / c["price_then"], 3))
        )
    ups = sum(r["up"] for r in out)
    assert len(out) == ONE_IN * ups  # the picked rounds keep the mix of the full count
    close = f"We picked these {word(len(out))}. {word(ups).capitalize()} went up, about the same mix as our full count."
    return json.dumps(dict(rounds=out, close=close), ensure_ascii=False).replace("<", "\\u003c")


ROUNDS = front_rounds()


def fill(text):
    env = dict(globals())
    return re.sub(r"\{\{(.+?)\}\}", lambda m: str(eval(m.group(1).strip(), env)), text, flags=re.S)


OUT = {
    HERE / "index.template.html": ROOT / "site" / "index.html",
    HERE / "details.template.html": ROOT / "site" / "details" / "index.html",
    HERE / "media.template.html": HERE / "media.html",
}


def main():
    bad = []
    for src, dst in OUT.items():
        if not src.exists():
            continue
        text = fill(src.read_text(encoding="utf-8"))
        if "--check" in sys.argv:
            if dst.read_text(encoding="utf-8") != text:
                bad.append(dst.name)
        else:
            dst.write_text(text, encoding="utf-8", newline="\n")
    if bad:
        sys.exit("Out of date: " + ", ".join(bad))


if __name__ == "__main__":
    main()
