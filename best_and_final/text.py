"""Clean mirror text and find the 'Background of the Merger' section."""

import html
import re


def clean(l):
    l = html.unescape(l)
    l = re.sub(r"\[([^\]\n]{0,200})\]\(\s*#?[^)\n]{0,200}\)", r"\1", l)
    l = re.sub("</?[a-z]+[^>]{0,60}>", " ", l)
    l = l.replace("’", "'").replace("“", '"').replace("”", '"')
    l = re.sub(r"[*_#|\\]+", " ", l)
    return re.sub(r"\s+", " ", l).strip()


HB = re.compile(
    r"^(?:\(?[ivxa-z0-9]{1,4}[.)]\s*)?(?:general;?\s*)?(?:background\s+(?:of|to|and\s+reasons)|(?:merger|transaction) background)\b[^\n]{0,90}",
    re.I,
)
RUNIN = re.compile(
    r"^(?:\(?[ivxa-z0-9]{1,4}[.)]\s*)?background (?:of|to) (?:the )?(?:offer|merger|transactions?|proposed)[\w ]{0,40}[.:]\s+[A-Z]",
    re.I,
)
HE = re.compile(
    r"^(?:\(?[a-z0-9]{1,3}[.)]\s*)?(?:(?:the )?(?:company|board|special committee|transaction committee|parent|partnership|fund|[A-Z][\w.&' -]{1,40})?(?:'s)?\s*)?(?:reasons? (?:for|of)|recommendations? (?:of|and)|certain (?:financial )?(?:projections|forecasts|unaudited)|opinions? of|fairness of|purposes? (?:and|of)|position of|plans for|financing of|interests? of|unaudited|projected financial|summary of (?:material )?financial|intent to tender|persons.assets|person.assets|forward.looking|the merger agreement|vote required|past contacts)",
    re.I,
)
MON = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = re.compile(f"\\b({MON})\\s+(\\d{{1,2}})(?:,\\s*((?:19|20)\\d\\d))?\\b")


def background(t):
    L = [clean(x) for x in t.split("\n")]
    best = None
    for i, c in enumerate(L):
        run = bool(RUNIN.match(c))
        if not run and (len(c) > 110 or not HB.match(c)):
            continue
        if re.search("filing person|business and background", c, re.I):
            continue
        if not run and re.search(r"(?:\s|\.)\d{1,3}$|\.{3}|\"$", c):
            continue
        out = [c] if run else []
        n = 0
        for m in range(i + 1, len(L)):
            d = L[m]
            if not d or re.fullmatch(r"[-\s]*|Table of Contents|\d{1,3}|[A-Z]?-?\d{1,3}", d, re.I):
                continue
            if len(d) < 130 and HE.match(d) and (not d.endswith((".", ","))) and (n > 1500):
                break
            if n > 220000:
                break
            out.append(d)
            n += len(d)
        s = "\n".join(out)
        k = len(DATE.findall(s))
        if k < 5:
            continue
        if best is None or k > best[0]:
            best = (k, s, c[:80])
        if k >= 15:
            break
    return best
