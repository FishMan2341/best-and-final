"""Find statements by a buyer that its price is final."""

import re

from .diary import price_tokens
from .offers import ASKV, BIDV, bidder_of

BF = re.compile(
    r"best[ -]and[ -]final|final[ -]and[ -]best|last,? (?:and )?best|(?:was|is|represent(?:s|ed|ing)|constitut(?:es|ed|ing)|reflect(?:s|ed|ing)|as) (?:\w+(?: \w+)?(?:'s|') |its |their |his |the )?(?:absolute )?(?:final|best|highest|maximum|last)(?: and \w+)? (?:offer|price|bid|proposal|amount)\b(?! (?:reasonably|that (?:could|would) be|available|obtain|received|process|deadline))",
    re.I,
)
REF = re.compile(
    r"(?:not|no longer|neither) (?:be )?(?:willing|prepared|able|in a position|authorized|interested in) (?:to |in )?(?:\w+ )?(?:increas\w+|rais\w+|offer\w* (?:more|above|any (?:more|higher))|pay\w* (?:more|above|any|a higher)|improv\w+ (?:its|the|their|on)|go(?:ing)? (?:above|higher|beyond)|exceed)|unwilling to (?:\w+ )?(?:increase|raise|go (?:above|higher)|pay more|exceed|improve)|(?:would|could|will|can) ?not (?:further )?(?:increase|raise|pay (?:more|above|a higher)|go (?:above|higher|beyond)|exceed|be (?:increas|rais)\w+|offer (?:more|a higher))|no (?:further|additional) (?:increases?|room|price (?:increase|improvement))",
    re.I,
)
MAXP = re.compile(
    r"(?:maximum|highest) (?:price|amount|value|offer)(?: per share)? (?:that )?(?:it|they|he|she|\w+) (?:was|would|could|were|is|had been)",
    re.I,
)
NEG = re.compile(
    r"""\b(?:not (?:necessarily |yet |really )?(?:\S+ ){0,3}|close to |near(?:ing)? |approaching |less than |rather than )(?:its |their |the |a |an )?[\"']?\s*$""",
    re.I,
)
HEDGE = re.compile(
    r"\b(?:believ\w+|belief|speculat\w+|view that|likely|may not|might not|hop\w+|if|whether|unless|until|in order to|expect\w* to|work(?:ing)? toward\w*|would be submitting|(?:the )?(?:company|board|special committee|committee|partnership) (?:was|is|were|would|could|will)|on behalf of the (?:company|board|special committee)|terminat\w+ fee|expense|determine|consider(?:ed)? (?:whether|the))\b",
    re.I,
)
SOL = re.compile(
    r"\b(?:request\w*|ask\w*|invit\w*|solicit\w*|seek\w*|sought|instruct\w*|encourag\w*|obtain\w*|call(?:ed)? for|elicit\w*|negotiat\w+ for|hear|should|must|to submit|to provide|to deliver|to make|to put forward|to confirm|deadline|due|review\w*|evaluat\w+|compar\w+|receiv\w+|pending|round of|await\w*|discuss\w* the|process letter)\b(?:(?!\bthat (?:its|their|the|this|it|\w+'s)\b|\bbut\b|;)[^.]){0,110}$",
    re.I,
)
CLAIMV = re.compile(
    r"\b(?:indicat\w+|stat(?:ed|ing|es)|advis(?:ed|ing)|informed|informing|characteri[sz]\w+|describ\w+|designat\w+|communicat\w+|noted|noting|emphasi\w+|stress\w+|reiterat\w+|convey\w+|said|told|represent(?:ed|s|ing)|reaffirm\w+|confirmed|confirming|made clear|explain\w+|insist\w+|submitt(?:ed|ing)|constitut\w+|respond\w+ with|(?:increas|rais)(?:ed|e|ing)|offered|proposed|provided|delivered|made|was|reported|contact\w+|called)\b",
    re.I,
)


def finals(R, ev):
    """v2: buyer's reported 'no more money' claims, one per (bidder, price)"""
    out = []
    S = R["sents"]
    lex = R["lex"]
    W = R["winner"]
    prev = []
    D = R["price"]
    seen = set()
    B = [e for e in ev if e["side"] == "bid"]
    for i, (sid, d, s) in enumerate(S):
        for kind, rx in (("BF", BF), ("REF", REF), ("MAX", MAXP)):
            m = rx.search(s)
            if not m:
                continue
            pre = s[: m.start()]
            post = s[m.end() :]
            if NEG.search(pre[-40:]) or HEDGE.search(pre[-95:]) or (not CLAIMV.search(pre[-260:])):
                continue
            if re.search(
                r"\bnot (?:yet )?(?:stated|said|indicated|represented|characterized)\b[^.]{0,70}$|\bto confirm that\b[^.]{0,70}$|\bnegotiate for\b[^.]{0,30}$",
                pre,
            ) or re.search(r"^[^.]{0,30}\b(?:would|were|are|is|was) (?:be )?due\b", post):
                continue
            sol = SOL.search(pre)
            if sol and (
                not re.search(
                    r"\b(?:submitted|stated|indicated|informed|said|represent\w+|constitut\w+|characteri\w+|described|designated)\b[^.]{0,80}$",
                    sol.group(0),
                )
            ):
                continue
            if kind == "REF" and re.search(
                r"\b(?:company|board|committee|special committee)\b[^,;]{0,25}$", pre[-45:], re.I
            ):
                continue
            if re.search(
                r"^[^.]{0,40}\b(?:termination fee|stock portion|exchange ratio|reverse|escrow|terms of the (?:merger )?agreement|position on)",
                post,
                re.I,
            ):
                continue
            w = bidder_of(s, m.start(), prev[-2:], lex)
            w = "WIN" if w in ("Parent", W) else w
            P = price_tokens(s, D)
            near = [v for q, v in P if 0 <= q - m.end() <= 220]
            bef = [v for q, v in P if q < m.start()]
            tight = [
                v
                for q, v in P
                if 0 <= q - m.end() <= 75
                and re.match(
                    r"""[\"']?(?: \w+){0,4}? ?(?:price |offer |proposal |bid )?(?:of|at|was|is|would be|above|beyond|than|to|from)(?: [\w']+){0,5}? ?$""",
                    s[m.end() : q],
                )
            ]
            if tight:
                price = tight[0]
                src = "same"
            elif bef:
                price = bef[-1]
                src = "same"
            elif near:
                price = near[0]
                src = "same"
            else:
                price = None
                src = "last"
                for q_ in range(i - 1, max(-1, i - 4), -1):
                    z = S[q_][2]
                    Pz = [
                        (q, v)
                        for q, v in price_tokens(z, D)
                        if not ASKV.search(z[max(0, q - 230) : q])
                        or re.search(r"(?:increas|rais)\w+[^$]{0,60}\bto\s*$", z[:q])
                    ]
                    if Pz and BIDV.search(z) and (not re.search("decline to|level of|undisturbed", z)):
                        wz = bidder_of(z, Pz[-1][0], [], lex)
                        wz = "WIN" if wz in ("Parent", W) else wz
                        if wz in (w, "?"):
                            price = Pz[-1][1]
                            src = "prev"
                            break
                if price is None:
                    c = [e for e in B if e["who"] == w and e["sid"] <= sid]
                    if c and (not d or not c[-1]["date"] or (d - c[-1]["date"]).days <= 10):
                        price = c[-1]["price"]
            if price is None or w == "?" or (w, price) in seen:
                break
            if abs(price / D - 1) > 0.6:
                break
            seen.add((w, price))
            out.append(
                dict(
                    sid=sid,
                    date=d,
                    kind=kind,
                    src=src,
                    phrase=m.group(0),
                    who=w,
                    s=s,
                    mpos=m.start(),
                    price=price,
                )
            )
            break
        prev.append(s)
        prev = prev[-3:]
    return out
