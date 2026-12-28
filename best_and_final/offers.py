"""Turn dated sentences into offers: price, side, and which bidder."""

import re
from collections import Counter

from .diary import ANON, price_tokens

ASKV = re.compile(
    r"\bcounter-?\s?(?:offer|propos|ed\b)|\b(?:would|could|might|may) (?:be (?:willing|prepared|able|likely) to |likely |potentially )?(?:support|recommend|accept|approve|consider|transact at|entertain|be (?:acceptable|supportive|receptive|sufficient))|\b(?:request|ask|urg|encourag|press|push)(?:ed|ing|s)? (?:that |for |to |[\w. ]{1,40}?)?(?:\w+ ){0,8}?(?:increase|raise|improve|offer|price|pay|purchase)|\b(?:authorized|directed|instructed|direct|instruct) [^.]{0,160}\b(?:propose|counter|seek|request|respond|communicate|convey|ask|negotiate|inform|offer|obtain|pursue)|\bseek (?:a|an) (?:price|increase|higher)|minimum (?:price|of)|\bless than\b|lower than|should not commit|(?:board|committee|company|directors) (?:had |has |was |were )?(?:believed|believes|view\w*|determined|concluded|decided|expected)[^$]{0,120}|(?:if|whether) (?:it|they|parent|\w+(?: \w+)?) (?:would|could|might) be (?:willing|able|prepared)|(?:to be|be) communicated to|told (?:them|him|her|it) that (?:the board|the company)|\bat least \$|\bfloor\b|\bno less than|\bnot less than|price (?:closer|near)|(?:company|board|committee)(?:'s)? (?:counter|proposed price|proposal of|request|ask)",
    re.I,
)
BIDV = re.compile(
    r"\b(?:offer|propos|bid|indicat|increas|rais|submit|deliver|willing|prepared|purchase|acquir|letter of intent|valu|revis|improv|agree|final|pay|merger consideration|consideration)\w*",
    re.I,
)
ANALYSIS = re.compile(
    "fairness|discounted|analys[ie]s|52.week|precedent|valuation (?:range|analys)|per share range of|research analyst|price target|stock price|share price (?:of|had|was|decl|fell|incr)|(?:shares|stock|common stock|units) (?:closed|had closed|traded|was trading)|exercise price|break.?up fee|expenses? (?:of|reimb)|dividend|book value per share",
    re.I,
)
STOP = set(
    "The A An On In At By From To For Of And Or As It Its They Their Such This That Following During After Before Later Also While Each Both Between Company Board Committee Special Transaction Strategic Independent Directors Merger Agreement Offer Proposal Parent Purchaser Buyer Acquiror Acquirer Sub Party Bidder Sponsor Participant Investor Firm Group Mr Ms Mrs Dr Messrs Inc Corp LLC LLP LP Ltd NYSE Nasdaq NASDAQ SEC Delaware New York Common Stock Share Shares Per No Not Any All Other Initial Revised Second Third First Final Written Non CEO CFO Chairman President Chief Executive Officer Management Senior Representatives Financial Legal Indication Interest Letter Intent LOI IOI NDA Exclusivity Confidentiality If When Subject Based Our We Under With Certain One Two Three Four Five January February March April May June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday U.S United States Capital Markets Securities Partners Goldman Sachs Morgan Stanley J.P JPMorgan Barclays Citi Citigroup Lazard Evercore Centerview Moelis Jefferies Guggenheim Houlihan Lokey Credit Suisse BofA Merrill Lynch Wells Fargo UBS Deutsche Bank Stifel Piper Jaffray Sandler Raymond James William Blair Perella Weinberg PJT Qatalyst Skadden Wachtell Sullivan Cromwell Kirkland Ellis Latham Watkins Weil Gotshal Cravath Simpson Thacher Bartlett Cooley Fenwick Wilson Sonsini Davis Polk Ropes Gray Debevoise Hogan Lovells Paul Weiss KBW Keefe RBC Leerink Cowen Baird Duff Phelps Voting Support Equity Consideration Price Closing Draft Counsel Additionally However Accordingly Although Notwithstanding Potential Private Public Unsolicited Preliminary Best Term Sheet".split()
)
NAME = r"([A-Z][A-Za-z&.\-]*[A-Za-z](?: [A-Z][A-Za-z&.\-]*[A-Za-z])?)"
PATS = [
    re.compile(p)
    for p in [
        NAME + r"(?:'s|') (?:\w+[ -]){0,4}?(?:offer|proposal|bid|indication|interest|letter)",
        r"(?:offer|proposal|bid|indication of interest|letter of intent|letter|LOI|IOI) (?:\w+ ){0,3}?(?:from|by|of) "
        + NAME,
        NAME
        + " (?:had |has |was |would |orally |verbally |also |again |then |further ){0,2}(?:proposed|offered|submitted|increased|raised|delivered|sent|to acquire|acquire|willing|prepared|proposing|offering|provided a (?:revised|written|non)|interested|interest in)",
        r"(?:acquired|acquisition of (?:the Company|\w+)|transaction|combination|merger|sale of the Company|agreement|discussions|negotiations?) (?:by|with|to) "
        + NAME,
    ]
]


def lexicon(R):
    tgt = set(re.findall("[a-z]+", (R["name"] or "").lower()))
    C = Counter()
    txt = [s for _, _, s in R["sents"]]
    for s in txt:
        got = set()
        for p in PATS:
            for m in p.finditer(s):
                w = [x for x in m.group(1).split() if x not in STOP]
                if not w or w[0] != m.group(1).split()[0]:
                    continue
                if w[0].lower() in tgt or len(w[0]) < 2 or (len(w[0]) == 2 and (not w[0].isupper())):
                    continue
                if re.search(r"(?:Mr|Ms|Mrs|Dr|Messrs)\.?\s*$", s[: m.start(1)]):
                    continue
                got.add(w[0])
        C.update(got)
    return {k for k, v in C.items() if v >= 3 or (v >= 2 and len(C) < 12)}


GEN = re.compile(r"\b(?:Parent|Purchaser|Buyer|Acquiror|Acquirer)\b(?! [A-Z\d]\b)")


def mentions(s, lex):
    L = [(m.start(), re.sub(r"\s+", " ", m.group(0))) for m in ANON.finditer(s)]
    L += [(m.start(), "Parent") for m in GEN.finditer(s)]
    L += [
        (m.start(), m.group(0)) for m in re.finditer(r"\b[A-Z][A-Za-z&.\-]*[A-Za-z]", s) if m.group(0) in lex
    ]
    return sorted(L)


def bidder_of(s, pos, prev, lex):
    L = mentions(s, lex)
    b = [w for p, w in L if p < pos]
    if b:
        return b[-1]
    a = [w for p, w in L if pos < p < pos + 110]
    if a:
        return a[0]
    for q in prev[::-1]:
        L = mentions(q, lex)
        if L:
            return L[-1][1]
    return "?"


def offers(R, dedupe=True):
    D = R["price"]
    S = R["sents"]
    ev = []
    prev = []
    lex = lexicon(R)
    R["lex"] = lex
    for i, (sid, d, s) in enumerate(S):
        pt = price_tokens(s, D)
        if (
            pt
            and BIDV.search(s)
            and (
                not (
                    ANALYSIS.search(s)
                    and (
                        not re.search(
                            r"\b(?:offer|proposal|bid|counter|increase|willing|indication)", s, re.I
                        )
                    )
                )
            )
        ):
            k = 0
            while k < len(pt):
                pos, v = pt[k]
                lo = None
                between = s[pos : pt[k + 1][0]] if k + 1 < len(pt) else ""
                if between and re.search(r"(?:\bto|\band|\bor|-|–|—)\s*$", between) and (len(between) < 45):
                    pre = s[max(0, pos - 45) : pos]
                    if re.search(r"\bfrom\s*$|from (?:its \w+ \w+ of|a price of|an? \w+ of)\s*$", pre):
                        pos, v = pt[k + 1]
                    else:
                        lo = v
                        v = pt[k + 1][1]
                    k += 1
                    if lo and lo > v:
                        lo, v = (v, lo)
                elif (
                    re.search(
                        r"\b(?:from|previous\w*|prior|earlier|original\w*|initial\w*|up from|compared to|above|over|in excess of|than)\b[^$]{0,45}$",
                        s[max(0, pos - 50) : pos],
                    )
                    and len(pt) > 1
                ):
                    k += 1
                    continue
                h = re.match(
                    r"\s?(?:-|–|—)\s?\$?(\d{1,4}(?:\.\d{1,2})?)\b",
                    s[pos:][len(re.match(r"\$\s?[\d,.]*\d", s[pos:]).group(0)) :],
                )
                if h and D and (v < float(h.group(1)) < 1.8 * D):
                    lo, v = (v, float(h.group(1)))
                pre = s[max(0, pos - 230) : pos]
                w = bidder_of(s, pos, prev[-2:], lex)
                ask = bool(ASKV.search(pre))
                if ask and re.search(
                    f"{re.escape(w)}(?:'s|')?[^,;$]{{0,60}}\\b(?:proposed|offered|increased|raised|submitted|(?:was|were|be) (?:prepared|willing)|would (?:increase|pay|raise)|counter\\w*)[^$]{{0,60}}$",
                    pre,
                ):
                    ask = False
                ev.append(
                    dict(sid=sid, date=d, price=v, low=lo, side="ask" if ask else "bid", who=w, s=s, pos=pos)
                )
                k += 1
        prev.append(s)
        prev = prev[-3:]
    c = Counter()
    for e in ev:
        if abs(e["price"] - D) < 0.006 and e["who"] not in ("?", "Parent"):
            c[e["who"]] += 0.34 if ANON.fullmatch(e["who"]) else 1
    W = c.most_common(1)[0][0] if c else "Parent"
    R["winner"] = W
    for e in ev:
        if e["who"] in ("Parent", W):
            e["who"] = "WIN"
    seen = set()
    out = []
    for e in ev:
        key = (e["who"], e["price"], e["side"])
        if dedupe and (key in seen or (e["side"] == "bid" and (e["who"], e["price"], "bid") in seen)):
            continue
        seen.add(key)
        out.append(e)
    return out
