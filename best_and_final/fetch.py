"""Fetch chosen filings from a parquet mirror on Hugging Face by byte range.

Only what is needed is read: the footer, two small id columns, then the text column of a row group,
stopping as soon as the wanted filings have been decompressed. Polite by design: two connections, two
requests a second, about 1.5 MB/s, short turns under a shared lock folder, and safe to stop and resume.
"""

import argparse
import collections
import gzip
import io
import os
import random
import re
import shutil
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


class Meter:
    """Shared pacing and byte count."""

    def __init__(self):
        self.lock, self.next, self.total = threading.Lock(), 0.0, 0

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
                time.sleep(min(60, 5 * (k + 1)))
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(20 * (k + 1))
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
                time.sleep(min(60, 5 * (k + 1)))
                continue
            if r.status_code == 206:
                with METER.lock:
                    METER.total += len(r.content)
                return r.content
            if r.status_code in (401, 403):  # signed link expired
                self.resolve()
            time.sleep(min(60, 2 * (k + 1)))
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


def _from_dictionary(rf, a, b, wanted, step=400000):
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


def _scan_plain(buf, wanted):
    """Find wanted filings in raw bytes holding whole or cut plain pages."""
    i = buf.find(MAGIC)
    while i >= 0:
        try:
            page = zstandard.ZstdDecompressor().decompressobj().decompress(buf[i:])
        except zstandard.ZstdError:
            page = b""
        for x in wanted if page else ():
            if x.encode() in page:
                for v in _values(page):
                    if x.encode() in v[:600]:
                        yield x, v
        i = buf.find(MAGIC, i + 4)


def texts(rf, md, g, ids, sizes, wanted, window=700000):
    """Yield (accession, bytes) for wanted filings in row group `g`.

    Early rows of the text column sit in one dictionary page, later rows in plain pages. `ids` and `sizes` (characters)
    say where each filing should be, so plain pages are reached with a small window that widens if it misses.
    """
    rg = md.row_group(g)
    col = next(rg.column(j) for j in range(rg.num_columns) if rg.column(j).path_in_schema == "parsed_md")
    a, b = crange(col)
    row = {x: next(i for i, s in enumerate(ids) if x in s) for x in wanted}
    head = rf.get(col.data_page_offset, min(b, col.data_page_offset + 40000))
    i = n_dict = 0
    while col.data_page_offset + i < b:  # index pages, then the first plain page
        h, j = _struct(head, i)
        v2 = 8 in h
        if (h[8][4] if v2 else h[5][2]) == 0:
            break
        n_dict += h[8 if v2 else 5][1]
        i = j + h[3]
    plain = col.data_page_offset + i
    early = {x for x in wanted if row[x] < n_dict}
    if early:
        yield from _from_dictionary(rf, a, b, early)
    total = sum(sizes[n_dict:]) or 1
    for x in wanted - early:
        c0 = plain + (b - plain) * sum(sizes[n_dict : row[x]]) / total
        c1 = c0 + (b - plain) * sizes[row[x]] / total
        w, have = window, None
        while True:
            lo, hi = int(max(plain, c0 - w)), int(min(b, c1 + w))
            if have is None:
                buf = rf.get(lo, hi)
            else:
                buf = (rf.get(lo, have[0]) if lo < have[0] else b"") + buf
                buf += rf.get(have[1], hi) if hi > have[1] else b""
            have = lo, hi
            v = next((v for k, v in _scan_plain(buf, {x}) if len(v) > 0.9 * sizes[row[x]]), None)
            if v is not None:
                yield x, v
                break
            if lo == plain and hi == b:
                break
            w *= 3


def acquire(lock, name):
    while True:
        try:
            os.mkdir(lock)
            with open(os.path.join(lock, "owner.txt"), "w") as f:
                f.write(f"{name} pid={os.getpid()} time={time.strftime('%Y-%m-%d %H:%M:%S')}")
            return
        except FileExistsError:
            print("lock busy", time.strftime("%H:%M"), flush=True)
            time.sleep(20)


def run(deals, out, cache, cap_mb, lock, seed=5):
    """One polite turn. `deals` needs columns acc, cik, filingDate. Returns True when nothing is left."""
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    spent_file = os.path.join(cache, "bytes.txt")
    spent = int(open(spent_file).read()) if os.path.exists(spent_file) else 0
    done_file = os.path.join(cache, "absent.txt")
    absent = set(open(done_file).read().split()) if os.path.exists(done_file) else set()
    have = {f[:-3] for f in os.listdir(out)} | absent
    todo = deals[~deals.acc.isin(have)]
    print("to fetch", len(todo), "of", len(deals), "spent MB", round(spent / 1e6), flush=True)
    if todo.empty:
        return True
    count, t0 = collections.Counter(), None
    over = lambda: spent + METER.total > cap_mb * 1e6 or time.time() - t0 > MAX_TURN

    def job(item):
        path, X = item
        if over():
            count["stopped"] += 1
            return
        try:
            rf = Remote(path)
            md = rf.footer(os.path.join(cache, path.replace("/", "_") + ".foot"))
            left = set(X.acc)
            for g in range(md.num_row_groups):
                if over():
                    return
                rg = md.row_group(g)
                s = next(
                    c.statistics
                    for c in map(rg.column, range(rg.num_columns))
                    if c.path_in_schema == "accession"
                )
                if s is not None and s.has_min_max and not any(s.min <= c <= s.max for c in X.cik10):
                    continue
                small = read_small(rf, md, g, ["file_stem", "char_count"])
                ids, sizes = small["file_stem"].to_pylist(), small["char_count"].to_pylist()
                want = {a for a in left if any(a in i for i in ids)}
                for acc, v in texts(rf, md, g, ids, sizes, want) if want else ():
                    tmp = os.path.join(cache, acc + ".tmp")
                    with gzip.open(tmp, "wb", 6) as f:
                        f.write(v)
                    os.replace(tmp, os.path.join(out, acc + ".gz"))
                    left.discard(acc)
                    count["ok"] += 1
            if len(FILES[X.ym.iloc[0]]) == 1 and left:  # whole month searched
                with METER.lock, open(done_file, "a") as f:
                    f.write("".join(a + "\n" for a in left))
                count["absent"] += len(left)
        except Exception as e:
            count["error"] += 1
            print("error", repr(e)[:200], flush=True)

    acquire(lock, "best-and-final")
    t0 = time.time()
    try:
        r = session().get(f"https://huggingface.co/api/datasets/{REPO}", timeout=60).json()
        FILES = collections.defaultdict(list)
        for x in r["siblings"]:
            m = re.search(r"data/.*v1-(\d{4}-\d\d).*\.parquet$", x["rfilename"])
            if m:
                FILES[m.group(1)].append(x["rfilename"])
        todo = todo.assign(ym=todo.filingDate.str[:7], cik10=todo.cik.astype(int).map("{:010d}".format))
        items = [(p, X) for ym, X in todo.groupby("ym") for p in FILES[ym]]
        random.Random(seed).shuffle(items)
        with ThreadPoolExecutor(2) as ex:
            for k, _ in enumerate(ex.map(job, items)):
                print(
                    k + 1,
                    "/",
                    len(items),
                    round(METER.total / 1e6),
                    "MB",
                    dict(count),
                    round(time.time() - t0),
                    "s",
                    flush=True,
                )
    finally:
        shutil.rmtree(lock, ignore_errors=True)
        with open(spent_file, "w") as f:
            f.write(str(spent + METER.total))
        print("lock released", dict(count), "spent MB", round((spent + METER.total) / 1e6), flush=True)
    return count["stopped"] == 0 and count["error"] == 0 and not over()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("deals", "out", "cache", "lock"):
        ap.add_argument("--" + a, required=True)
    ap.add_argument("--cap-mb", type=float, default=2500)
    k = ap.parse_args()
    d = pd.read_csv(k.deals, dtype=str).drop_duplicates("acc")
    raise SystemExit(0 if run(d, k.out, k.cache, k.cap_mb, k.lock) else 3)
