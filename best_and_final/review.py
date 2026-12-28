"""Reading cards for the two hand passes.

Pass 1 cards hide the outcome: no signed price, no company name field, nothing after the claim sentence,
shuffled across deals, and no hint about whether the automatic finder caught the sentence.
"""

import hashlib
import json
import os
import random
import re
import sys

import pandas as pd

from .build import read_gz
from .claims import BF, MAXP, REF
from .diary import parse

# Deliberately loose: anything that could be a "final price" or "won't pay more" statement.
WIDE = re.compile(
    r"\b(?:final|best|highest|maximum|max|last|full(?:est)?|ceiling|upper limit|top)\b[^.;]{0,30}"
    r"\b(?:offers?|price[sd]?|bids?|proposals?|amounts?|value|consideration|per share|number)\b"
    r"|\b(?:not|no longer|unwilling|unable|never|neither|nor|no|cannot|without|refus\w+|declin\w+|limited|little)\b[^.;]{0,90}"
    r"\b(?:increas\w+|rais(?:e|ed|ing)|improv\w+|higher|more than|above|exceed\w*|in excess|"
    r"additional (?:value|consideration)|room|flexibility|go up)\b"
    r"|take[- ]it[- ]or[- ]leave[- ]it|\b(?:stretch\w*|firm (?:on|at)|hold(?:ing)? firm)\b",
    re.I,
)
# Sale-process talk about "final bids" (deadlines, instructions, reviews) with no statement about the price.
PROCESS = re.compile(
    r"\b(?:submi\w+|provid\w+|deliver\w*|request\w*|solicit\w*|invit\w*|deadline|due|timing|instruct\w*|dates?|rounds?|"
    r"receiv\w*|receipt|review\w*|discuss\w*|consider\w*|evaluat\w*|regarding|encourag\w*|ask\w*|seek\w*|obtain\w*|"
    r"terms|expected|until|before|after|of|for|with|make|present)\b[^.;]{0,60}\b(?:final|best|highest|last)\b",
    re.I,
)
SAID = re.compile(
    r"\b(?:stat(?:ed|ing)|indicat\w+|inform\w+|advis\w+|said|told|confirm\w+|characteri\w+|describ\w+|communicat\w+|"
    r"convey\w+|reiterat\w+|represent(?:ed|ing|s)|not(?:ed|ing)|respond\w*|emphasi\w+|express\w*|made clear|explain\w*|"
    r"signal\w*|suggest\w*|respon\w+|believ\w+|constitut\w+|was (?:its|their|the)|as (?:its|their|a))\b",
    re.I,
)
PRICEY = re.compile(r"\$\s?\d|\b(?:price|offer|proposal|bid|consideration|valuation)\b", re.I)
BUYER = re.compile(
    r"\b(?:Parent|Purchaser|Buyer|Acquiror|Party|Bidder|Sponsor|Company [A-Z]\b|its|their|the bidder|counterpart\w*|"
    r"[A-Z][a-z]+'s)\b"
)
# Plain boilerplate that can never be a buyer's own statement about its price.
SKIP = re.compile(
    r"fairness opinion|to the best of|best interests? of|best knowledge|52-week|trading (?:price|day)|closing price|"
    r"highest (?:intraday|closing|trading)|stock price|last (?:reported|closing|trading) ",
    re.I,
)
REFUSE = re.compile(
    r"\b(?:not|no longer|unwilling|unable|never|neither|nor|no|cannot|refus\w+|declin\w+|limited|little)\b[^.;]{0,90}"
    r"\b(?:increas\w+|rais(?:e|ed|ing)|improv\w+|higher|more than|above|exceed\w*|in excess|room|flexibility)\b",
    re.I,
)
CORE = re.compile("|".join(r.pattern for r in (BF, REF, MAXP)), re.I)


def candidates(R):
    """Every sentence worth reading in one parsed diary: the frozen finder's patterns plus the wide net."""
    out = []
    for i, (sid, d, s) in enumerate(R["sents"]):
        core = CORE.search(s)
        wide = (
            WIDE.search(s) and PRICEY.search(s) and BUYER.search(s) and SAID.search(s) and not SKIP.search(s)
        )
        if wide and not core and PROCESS.search(s) and not REFUSE.search(s):
            wide = None
        if core or wide:
            out.append(i)
    return out


def card_id(acc, sid):
    return hashlib.sha256(f"{acc}:{sid}".encode()).hexdigest()[:8]


def blind_card(R, i, before=3, width=420):
    """Text of the claim sentence with up to `before` earlier sentences. Nothing later is shown."""
    S = R["sents"]
    pre = [s if len(s) <= width else "..." + s[-width:] for _, _, s in S[max(0, i - before) : i]]
    return dict(id=card_id(R["acc"], S[i][0]), before=" ".join(pre), quote=S[i][2])


def outcome_card(R, i, chars=600):
    """For pass 2: every later sentence with a price or a change in terms, plus the signed price."""
    S = R["sents"]
    rx = re.compile(r"\$\s?\d|\b(?:increas|rais|improv|revis|higher|CVR|contingent value|dividend)\w*", re.I)
    later = [f"[{sid} {d}] {s[:chars]}" for sid, d, s in S[i + 1 :] if rx.search(s)]
    return dict(
        id=card_id(R["acc"], S[i][0]), signed=R["price"], date=str(S[i][1]), quote=S[i][2], later=later
    )


def make_cards(docs, tables, out, seed=11):
    """Write shuffled pass-1 cards, and a separate key that is not looked at until pass 1 is saved."""
    H = pd.read_parquet(os.path.join(tables, "H.parquet"))
    C = pd.read_parquet(os.path.join(tables, "C.parquet"))
    hit = set(zip(C.acc, C.sid))
    cards, key = [], []
    for acc in sorted(H[H.cash].acc):
        R = parse(acc, read_gz(os.path.join(docs, acc + ".gz")))
        for i in candidates(R):
            sid = R["sents"][i][0]
            cards.append(blind_card(R, i))
            key.append(dict(id=card_id(acc, sid), acc=acc, sid=sid, finder=(acc, sid) in hit))
    random.Random(seed).shuffle(cards)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "pass1_cards.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in cards)
    pd.DataFrame(key).to_csv(os.path.join(out, "key.csv"), index=False)
    print("cards", len(cards), "deals", int(H.cash.sum()))


if __name__ == "__main__":
    make_cards(*sys.argv[1:4])
