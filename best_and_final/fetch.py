"""Fetch chosen filings from a parquet mirror on Hugging Face by byte range.

Only what is needed is read: the footer, two small id columns, then the text column of a row group,
stopping as soon as the wanted filings have been decompressed. Polite by design: two connections, two
requests a second, about 1.5 MB/s, short turns under a shared lock folder, and safe to stop and resume.
"""

import argparse
import collections
import gzip
import io
import json
import os
import random
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests
import zstandard

UA = {"User-Agent": "generic-research-client/1.0"}
REPO = "anonymous-md/EDGAR_FILINGS_DATASET"
RATE, GAP, MAX_TURN = 1.5e6, 0.5, 14 * 60


class TurnOver(Exception):
    pass


class Meter:
    """Shared pacing and byte count."""

    def __init__(self):
        self.lock, self.next, self.total = threading.Lock(), 0.0, 0
        self.stop_at = float("inf")  # end of the turn: retries never hold the shared lock past this
        self.save = lambda total: None

    def add(self, n):
        with self.lock:
            self.total += n
            self.save(self.total)

    def nap(self, seconds):
        """Wait before a retry, or give up quietly when the turn is over; the next turn resumes."""
        if time.time() + seconds > self.stop_at:
            raise TurnOver("network still down at the end of the turn")
        time.sleep(seconds)

    def wait(self, nbytes=0):
        with self.lock:
            t = max(time.time(), self.next)
            self.next = t + max(GAP, nbytes / RATE)
        time.sleep(max(0, t - time.time()))


METER, LOCAL = Meter(), threading.local()


def session():
    if not hasattr(LOCAL, "s"):
        LOCAL.s = requests.Session()
        LOCAL.s.headers.update(UA)
    return LOCAL.s


class Remote:
    def __init__(self, path, repo=REPO):
        self.url = f"https://huggingface.co/datasets/{repo}/resolve/main/{path}"
        self.resolve()

    def resolve(self):
        for k in range(40):  # patient: rides out about half an hour without a network
            METER.wait()
            try:
                r = session().head(self.url, allow_redirects=False, timeout=60)
            except requests.RequestException:
                METER.nap(min(60, 5 * (k + 1)))
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                METER.nap(20 * (k + 1))
                continue
            break
        if r.status_code >= 400:
            raise IOError(f"{r.status_code} {self.url}")
        self.size = int(r.headers.get("x-linked-size") or r.headers.get("content-length") or 0)
        loc = r.headers.get("location") or self.url
        self.cdn = "https://huggingface.co" + loc if loc.startswith("/") else loc

    def get(self, a, b):
        """Bytes [a, b)."""
        for k in range(40):
            METER.wait(b - a)
            try:
                r = session().get(self.cdn, headers={"Range": f"bytes={a}-{b - 1}"}, timeout=120)
            except requests.RequestException:
                METER.nap(min(60, 5 * (k + 1)))
                continue
            if r.status_code == 206 and len(r.content) == b - a:  # a cut-off reply is retried
                METER.add(len(r.content))
                return r.content
            if r.status_code in (401, 403):  # signed link expired
                self.resolve()
            METER.nap(min(60, 2 * (k + 1)))
        raise IOError("range read failed " + self.url)

    def footer(self, cache, guess=60000):
        """Parquet metadata, kept on disk so that it is read once."""
        if os.path.exists(cache):
            self.foot = open(cache, "rb").read()
        else:
            t = self.get(max(0, self.size - guess), self.size)
            n = int.from_bytes(t[-8:-4], "little")
            if n + 8 > len(t):
                t = self.get(self.size - n - 8, self.size)
            self.foot = t[-(n + 8) :]
            with open(cache, "wb") as f:
                f.write(self.foot)
        return pq.read_metadata(io.BytesIO(b"PAR1" + self.foot))


class Sparse(io.RawIOBase):
    """A file made of the byte ranges already fetched."""

    def __init__(self, size, segs):
        self.sz, self.segs, self.p = size, segs, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, o, w=0):
        self.p = o if w == 0 else (self.p + o if w == 1 else self.sz + o)
        return self.p

    def tell(self):
        return self.p

    def size(self):
        return self.sz

    def read(self, n=-1):
        n = self.sz - self.p if n < 0 else n
        for a, d in self.segs:
            if a <= self.p and self.p + n <= a + len(d):
                r = d[self.p - a : self.p - a + n]
                self.p += n
                return r
        raise IOError(f"range not fetched: {self.p}+{n}")


def crange(c):
    a = min(x for x in (c.data_page_offset, c.dictionary_page_offset) if x)
    return a, a + c.total_compressed_size


def read_small(rf, md, g, names):
    rg = md.row_group(g)
    cols = {rg.column(j).path_in_schema: rg.column(j) for j in range(rg.num_columns)}
    segs = [(a, rf.get(a, b)) for a, b in (crange(cols[n]) for n in names)]
    segs.append((rf.size - len(rf.foot), rf.foot))
    f = pa.PythonFile(Sparse(rf.size, segs), mode="r")
    return pq.ParquetFile(f, metadata=md, pre_buffer=False).read_row_group(
        g, columns=names, use_threads=False
    )


def _varint(b, i):
    r = s = 0
    while True:
        x = b[i]
        i += 1
        r |= (x & 127) << s
        s += 7
        if x < 128:
            return r, i


def _struct(b, i):
    """Just enough thrift to read a parquet page header."""
    zz = lambda n: (n >> 1) ^ -(n & 1)
    d, fid = {}, 0
    while True:
        h = b[i]
        i += 1
        if h == 0:
            return d, i
        t, dl = h & 15, h >> 4
        if dl:
            fid += dl
        else:
            v, i = _varint(b, i)
            fid = zz(v)
        if t in (1, 2):
            d[fid] = t == 1
        elif t == 3:
            d[fid] = b[i]
            i += 1
        elif t in (4, 5, 6):
            v, i = _varint(b, i)
            d[fid] = zz(v)
        elif t == 7:
            i += 8
        elif t == 8:
            n, i = _varint(b, i)
            d[fid] = b[i : i + n]
            i += n
        elif t == 12:
            d[fid], i = _struct(b, i)
        else:
            raise ValueError(f"thrift type {t}")


MAGIC = b"\x28\xb5\x2f\xfd"  # start of a zstd frame


def _values(page):
    """Byte-array values of one decompressed plain data page. Version 1 pages start with levels, version 2 do not."""
    for p in (0, 4 + int.from_bytes(page[:4], "little")):
        out = []
        while p + 4 <= len(page):
            n = int.from_bytes(page[p : p + 4], "little")
            out.append(page[p + 4 : p + 4 + n])
            p += 4 + n
        if p == len(page):
            return out
    return []


def _from_dictionary(rf, a, b, wanted, step=750000):
    """Stream the dictionary page from its start until every wanted filing has been seen."""
    left, pos, out, p, dc, end = set(wanted), a, bytearray(), 0, None, b
    while left:
        n = int.from_bytes(out[p : p + 4], "little") if p + 4 <= len(out) else None
        if n is not None and p + 4 + n <= len(out):
            v = bytes(out[p + 4 : p + 4 + n])
            p += 4 + n
            hit = next((x for x in left if x.encode() in v[:600]), None)
            if hit:
                left.discard(hit)
                yield hit, v
            if p > 5e7:
                del out[:p]
                p = 0
            continue
        if pos >= end:
            return
        stop = min(end, pos + step)
        buf = rf.get(pos, stop)
        pos = stop
        if dc is None:
            h, j = _struct(buf, 0)
            end = a + j + h[3]
            dc = zstandard.ZstdDecompressor().decompressobj()
            buf = buf[j : j + h[3]]
        out += dc.decompress(buf)


STEM = re.compile(rb"\*\*(\d{10}-\d\d-\d{6})")


def _scan_plain(buf):
    """Yield (offset, accession, text) for each filing in raw bytes that hold whole or cut plain pages."""
    i = buf.find(MAGIC)
    while i >= 0:
        try:
            d = zstandard.ZstdDecompressor().decompressobj()
            page = d.decompress(buf[i:])
            rows = _values(page) if d.eof else []
        except zstandard.ZstdError:
            rows = []
        for v in rows:
            m = STEM.search(v[:600])
            yield i, m.group(1).decode() if m else "", v
        i = buf.find(MAGIC, i + 4)


def probe(rf, md, g):
    """How many rows of the text column sit in the dictionary page, and where the plain pages start."""
    rg = md.row_group(g)
    col = next(rg.column(j) for j in range(rg.num_columns) if rg.column(j).path_in_schema == "parsed_md")
    a, b = crange(col)
    head = rf.get(col.data_page_offset, min(b, col.data_page_offset + 12000))
    i = n_dict = 0
    while col.data_page_offset + i < b:
        if i + 200 > len(head) and col.data_page_offset + len(head) < b:  # more index pages than expected
            head += rf.get(col.data_page_offset + len(head), min(b, col.data_page_offset + i + 60000))
        h, j = _struct(head, i)
        v2 = 8 in h
        if (h[8][4] if v2 else h[5][2]) == 0:
            break
        n_dict += h[8 if v2 else 5][1]
        i = j + h[3]
    return a, b, col.data_page_offset, n_dict, col.data_page_offset + i


def cost(p, sizes, r):
    """Bytes needed to reach row `r`."""
    a, b, d0, n_dict, plain = p
    if r < n_dict:
        return (d0 - a) * sum(sizes[: r + 1]) / max(1, sum(sizes[:n_dict]))
    return 300000 + (b - plain) * sizes[r] / max(1, sum(sizes[n_dict:]))


def one_text(rf, p, ids, sizes, acc):
    """The text of one filing, reading as little as possible."""
    a, b, d0, n_dict, plain = p
    order = {s[:20]: i for i, s in enumerate(ids)}
    r = order[acc]
    if r < n_dict:
        return next((v for _, v in _from_dictionary(rf, a, d0, {acc})), None)
    per_char = (b - plain) / max(1, sum(sizes[n_dict:]))
    start = plain + per_char * sum(sizes[n_dict:r])
    lo, hi = int(max(plain, start - 150000)), int(min(b, start + per_char * sizes[r] + 150000))
    buf = rf.get(lo, hi)
    while True:
        seen = [(order[k], v) for _, k, v in _scan_plain(buf) if k in order]
        for i, v in seen:
            if i == r and len(v) >= 0.9 * sizes[r]:
                return v
        first, last = (seen[0][0], seen[-1][0]) if seen else (r, r)
        back = lo > plain and (not seen or first >= r)
        fwd = hi < b and (not seen or last <= r)
        if not back and not fwd:
            return None
        if back:
            n = int(max(plain, lo - 200000 - 1.2 * per_char * sum(sizes[r : first + 1])))
            buf, lo = rf.get(n, lo) + buf, n
        if fwd:
            n = int(min(b, hi + 200000 + 1.2 * per_char * sum(sizes[last : r + 1])))
            buf, hi = buf + rf.get(hi, n), n


def own_dead_lock(lock, name):
    """True only for a lock this program left behind when it was killed."""
    try:
        m = re.match(re.escape(name) + r" pid=(\d+)", open(os.path.join(lock, "owner.txt")).read())
        return (
            bool(m)
            and m.group(1)
            not in subprocess.run(
                ["tasklist", "/FI", f"PID eq {m.group(1)}", "/NH"], capture_output=True, text=True
            ).stdout
        )
    except OSError:
        return False


def acquire(lock, name):
    while True:
        try:
            os.mkdir(lock)
            with open(os.path.join(lock, "owner.txt"), "w") as f:
                f.write(f"{name} pid={os.getpid()} time={time.strftime('%Y-%m-%d %H:%M:%S')}")
            return
        except FileExistsError:
            if own_dead_lock(lock, name):
                shutil.rmtree(lock, ignore_errors=True)
                continue
            print("lock busy", time.strftime("%H:%M"), flush=True)
            time.sleep(20)


def plan_file(path, X, cache):
    """Locate the wanted filings of one parquet file. Saved, so each file is searched once."""
    f = os.path.join(cache, path.replace("/", "_") + ".plan.json")
    if os.path.exists(f):
        return json.load(open(f))
    rf = Remote(path)
    md = rf.footer(os.path.join(cache, path.replace("/", "_") + ".foot"))
    left, out = set(X.acc), []
    for g in range(md.num_row_groups):
        rg = md.row_group(g)
        s = next(
            c.statistics for c in map(rg.column, range(rg.num_columns)) if c.path_in_schema == "accession"
        )
        if not left:
            break
        if s is not None and s.has_min_max and not any(s.min <= c <= s.max for c in X.cik10):
            continue
        small = read_small(rf, md, g, ["file_stem", "char_count"])
        ids, sizes = small["file_stem"].to_pylist(), small["char_count"].to_pylist()
        hit = [a for a in left if any(i.startswith(a) for i in ids)]
        if hit:
            p = probe(rf, md, g)
            for acc in hit:
                r = next(i for i, x in enumerate(ids) if x.startswith(acc))
                out.append(dict(acc=acc, path=path, g=g, p=p, ids=ids, sizes=sizes, cost=cost(p, sizes, r)))
            left -= set(hit)
    with open(f + ".tmp", "w") as h:
        json.dump(out, h)
    os.replace(f + ".tmp", f)
    return out


def run(deals, out, cache, cap_mb, lock, seed=5):
    """One polite turn. `deals` needs acc, cik, filingDate and `later` (fetched only after the rest).

    Order: deals not marked `later` first, then cheapest first. Cost depends on where a row happens to sit in the
    file, not on what the filing says. Returns "done", "cap" or "more".
    """
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    spent_file = os.path.join(cache, "bytes.txt")
    spent = int(open(spent_file).read()) if os.path.exists(spent_file) else 0
    count, t0 = collections.Counter(), None
    todo = deals.assign(ym=deals.filingDate.str[:7], cik10=deals.cik.astype(int).map("{:010d}".format))
    out_of_time = lambda: time.time() - t0 > MAX_TURN
    over_cap = lambda more=0: spent + METER.total + more > cap_mb * 1e6

    def locate(item):
        if out_of_time() or over_cap():
            count["unplanned"] += 1
            return []
        try:
            return plan_file(*item, cache)
        except Exception as e:
            count["unplanned" if isinstance(e, TurnOver) else "error"] += 1
            print("not located yet", item[0], repr(e)[:120], flush=True)
            return []

    remotes = {}

    def grab(w):
        if out_of_time():
            count["left"] += 1
            return
        if over_cap(w["cost"]):
            count["capped"] += 1
            return
        try:
            rf = remotes.get(w["path"]) or remotes.setdefault(w["path"], Remote(w["path"]))
            v = one_text(rf, w["p"], w["ids"], w["sizes"], w["acc"])
            if v is None:
                raise IOError("not found in pages " + w["acc"])
            tmp = os.path.join(cache, w["acc"] + ".tmp")
            with gzip.open(tmp, "wb", 6) as f:
                f.write(v)
            os.replace(tmp, os.path.join(out, w["acc"] + ".gz"))
            count["ok"] += 1
        except Exception as e:
            count["left" if isinstance(e, TurnOver) else "error"] += 1
            print("will retry", w["acc"], repr(e)[:120], flush=True)
        if count["ok"] % 10 == 0:
            print(
                dict(count),
                round((spent + METER.total) / 1e6),
                "MB",
                round(time.time() - t0),
                "s",
                flush=True,
            )

    def save(total):
        with open(spent_file, "w") as f:
            f.write(str(spent + total))

    acquire(lock, "best-and-final")
    t0 = time.time()
    METER.stop_at, METER.save = t0 + MAX_TURN, save
    try:
        listing = os.path.join(cache, "files.json")
        if not os.path.exists(listing):
            METER.wait()
            r = session().get(f"https://huggingface.co/api/datasets/{REPO}", timeout=60).json()
            with open(listing, "w") as f:
                json.dump([x["rfilename"] for x in r["siblings"]], f)
        files = collections.defaultdict(list)
        for x in json.load(open(listing)):
            m = re.search(r"data/.*v1-(\d{4}-\d\d).*\.parquet$", x)
            if m:
                files[m.group(1)].append(x)
        items = [(p, X) for ym, X in todo.groupby("ym") for p in files[ym]]
        random.Random(seed).shuffle(items)
        with ThreadPoolExecutor(2) as ex:
            found = [w for L in ex.map(locate, items) for w in L]
            print(
                "located",
                len({w["acc"] for w in found}),
                "of",
                len(todo),
                dict(count),
                round((spent + METER.total) / 1e6),
                "MB",
                flush=True,
            )
            if not count["unplanned"]:
                later = dict(zip(deals.acc, deals.later))
                have = {f[:-3] for f in os.listdir(out)}
                found = [w for w in found if w["acc"] not in have]
                found.sort(key=lambda w: (later[w["acc"]], w["cost"]))
                print(
                    "to fetch",
                    len(found),
                    "first group MB",
                    round(sum(w["cost"] for w in found if not later[w["acc"]]) / 1e6),
                    flush=True,
                )
                list(ex.map(grab, found))
    finally:
        shutil.rmtree(lock, ignore_errors=True)
        with open(spent_file, "w") as f:
            f.write(str(spent + METER.total))
        print("lock released", dict(count), "spent MB", round((spent + METER.total) / 1e6), flush=True)
    if count["unplanned"] or count["left"] or count["error"]:
        return "cap" if over_cap() else "more"
    return "cap" if count["capped"] else "done"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("deals", "out", "cache", "lock"):
        ap.add_argument("--" + a, required=True)
    ap.add_argument("--cap-mb", type=float, default=2500)
    k = ap.parse_args()
    d = pd.read_csv(k.deals, dtype=str).drop_duplicates("acc")
    d["later"] = d.has_stock_forms == "True"
    state = run(d, k.out, k.cache, k.cap_mb, k.lock)
    print("state", state, flush=True)
    raise SystemExit(dict(done=0, cap=4, more=3)[state])
