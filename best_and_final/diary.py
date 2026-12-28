"""Split a diary into dated sentences; read prices and the final cash price."""

import datetime as dt
import re
from collections import Counter

from .text import DATE, MON, background, clean

MI = {m: i + 1 for i, m in enumerate(MON.split("|"))}
ABBR = re.compile(
    r"\b(Mr|Ms|Mrs|Dr|Messrs|Inc|Corp|Co|Ltd|No|St|Jr|Sr|U\.S|L\.P|L\.L\.C|N\.A|a\.m|p\.m|vs|approx|[A-Z])\.\s"
)


def sents(p):
    q = ABBR.sub(lambda m: m.group(0).replace(". ", ".\x00"), p)
    return [x.replace("\x00", " ") for x in re.split(r"(?<=[.;?!])\"?\s+(?=[A-Z\"(])", q) if x.strip()]


MONEY = re.compile(
    r"\$\s?(\d{1,4}(?:,\d{3})*(?:\.\d{1,4})?)(?!s\b)(?![\d])(?!,\d)(?!\.\d)(?!\s*(?:-|to|and|–)?\s*\$?[\d.,]*\s*(?:million|billion|mm\b|bn\b|M\b|B\b|%))",
    re.I,
)
ANON = re.compile(
    r"\b(?:Party|Bidder|Company|Sponsor|Participant|Buyer|Investor|Firm|Strategic(?: Party| Buyer)?|Financial (?:Party|Buyer|Sponsor)|Acquiror|Entity|Counterparty|Bank|Group|Fund|Offeror|Suitor|Industry Participant|Potential (?:Buyer|Acquirer|Purchaser)|PE Firm|Consortium)\s+(?:[A-Z]{1,2}|\d{1,2}|One|Two|Three|Four|Five)\b"
)
NOTOFFER = re.compile(
    r"(?:closing|trading|market|last (?:sale|reported)|average|weighted|52.week|high|low|book) (?:sale |sales |share |stock |trading |closing )?(?:price|value|prices|of)|\bVWAP\b|premium (?:of|to|over)|closed at|traded at|target price|implied (?:per share )?(?:equity )?(?:value|range|valuation)|discounted cash flow|dividend|earnings per share|\bEPS\b|exercise price|par value|net asset value|\bNAV\b|termination fee|tangible book",
    re.I,
)


def deal_price(t, bg):
    """most common '$x ... in cash' outside the diary"""
    from collections import Counter

    u = clean(t[:900000].replace("\n", " "))
    C = Counter()
    for m in re.finditer(
        r"\$\s?(\d{1,4}(?:,\d{3})?(?:\.\d{1,4})?)(?: per (?:share|unit|ADS|Common Share|common share|company share)[\w ,]{0,40}| for each[\w ,]{0,40}| )?\s*(?:net )?(?:,? ?(?:payable )?(?:to (?:the |such )?\w+(?: \w+)?,? )?in cash|,? without interest)",
        u,
        re.I,
    ):
        C[float(m.group(1).replace(",", ""))] += 1
    if not C:
        return (None, 0, 0)
    v, n = C.most_common(1)[0]
    return (v, n, sum(C.values()))


def parse(acc, t=None):
    t = t or load(acc)
    b = background(t)
    nm = re.search(r"CONFORMED NAME:\*\* (.*)", t)
    fd = re.search(r"FILED AS OF DATE\*\*: (\d{8})", t).group(1)
    R = dict(
        acc=acc, name=nm and nm.group(1), filed=fd, form=re.search(r"SUBMISSION TYPE\*\*: (.*)", t).group(1)
    )
    if not b:
        return R | {"bg": 0}
    D, nd, na = deal_price(t, b[1])
    R |= dict(bg=len(b[1]), ndates=b[0], price=D, pn=nd, pshare=nd / max(na, 1))
    yr = int(fd[:4])
    filed = dt.date(yr, int(fd[4:6]), int(fd[6:]))
    ym = [int(x[2]) for x in DATE.findall(b[1]) if x[2]]
    cur = None
    year = ym[0] if ym else yr
    ev = []
    sid = 0
    S = []
    for p in b[1].split("\n"):
        for s in sents(p):
            d = DATE.search(s[:220])
            if d and int(d.group(2)) <= 31:
                if d.group(3):
                    year = int(d.group(3))
                elif cur and MI[d.group(1)] < cur.month - 6:
                    year = cur.year + 1
                try:
                    nd_ = dt.date(year, MI[d.group(1)], int(d.group(2)))
                    if nd_ <= filed + dt.timedelta(days=5):
                        cur = nd_
                except ValueError:
                    pass
            S.append((sid, cur, s))
            sid += 1
    R["sents"] = S
    return R


def price_tokens(s, D):
    out = []
    for m in MONEY.finditer(s):
        v = float(m.group(1).replace(",", ""))
        if D and (not 0.3 * D <= v <= 1.8 * D):
            continue
        pre = s[max(0, m.start() - 75) : m.start()]
        post = s[m.end() : m.end() + 45]
        if NOTOFFER.search(pre[-60:]) or re.search(
            "(?:closing|trading|market|last sale|stock) price", s[max(0, m.start() - 110) : m.start()], re.I
        ):
            continue
        if re.match(r"\s*(?:closing|trading|high|low|on )", post):
            continue
        out.append((m.start(), v))
    return out
