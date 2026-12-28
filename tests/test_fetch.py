import io
import random

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from best_and_final import fetch


class Local:
    """Stands in for the remote file."""

    def __init__(self, raw):
        self.raw, self.size, self.read = raw, len(raw), 0
        n = int.from_bytes(raw[-8:-4], "little")
        self.foot = raw[-(n + 8) :]

    def get(self, a, b):
        self.read += b - a
        return self.raw[a:b]


@pytest.mark.parametrize("version", ["1.0", "2.0"])
def test_finds_filings_in_dictionary_and_plain_pages(version):

    rnd = random.Random(0)
    word = lambda: "".join(rnd.choice("abcdefghij") for _ in range(6))
    ids = [f"0000000001-22-{i:06d}" for i in range(600)]
    docs = [
        f"## Filing Summary\n**{a}.hdr.sgml**\n" + " ".join(word() for _ in range(rnd.randint(50, 6000)))
        for a in ids
    ]
    t = pa.table(
        dict(accession=["1"] * 600, file_stem=ids, parsed_md=docs, char_count=[len(d) for d in docs])
    )
    f = io.BytesIO()
    pq.write_table(
        t,
        f,
        compression="zstd",
        dictionary_pagesize_limit=3_000_000,
        write_batch_size=10,
        data_page_version=version,
    )
    rf = Local(f.getvalue())
    md = pq.read_metadata(io.BytesIO(rf.raw))
    small = fetch.read_small(rf, md, 0, ["file_stem", "char_count"])
    names, sizes = small["file_stem"].to_pylist(), small["char_count"].to_pylist()
    p = fetch.probe(rf, md, 0)
    assert 0 < p[3] < 600  # rows on both sides
    for r in (3, 120, p[3] - 1, p[3], 400, 599):
        assert fetch.one_text(rf, p, names, sizes, ids[r]).decode() == docs[r]
