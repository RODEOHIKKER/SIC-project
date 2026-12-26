import contextlib
import io
import json
import logging
import sys
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import ingest
from make_demo_data import write_pdf


class Split(unittest.TestCase):
    def test_lengths(self):
        for length, count in [(0, 0), (5, 1), (800, 1), (801, 2), (1500, 2), (1501, 3)]:
            self.assertEqual(len(ingest.split_text("a" * length)), count, length)

    def test_overlap_and_no_loss(self):
        text = "".join(chr(65 + i % 26) for i in range(3000))
        parts = ingest.split_text(text)
        for left, right in zip(parts, parts[1:]):
            self.assertEqual(left[-100:], right[:100])
        self.assertEqual(parts[0] + "".join(p[100:] for p in parts[1:]), text)

    def test_bad_settings(self):
        for size, overlap in [(0, 0), (10, 10), (10, -1)]:
            with self.assertRaises(ValueError):
                ingest.split_text("abc", size, overlap)

    def test_clean(self):
        self.assertEqual(ingest.clean_text(" 75%\n\t fee \u20b9300.  "), "75% fee \u20b9300.")


class Folder(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)

    def test_contract_pages_and_stable_ids(self):
        write_pdf(self.dir / "b.PDF", ["first page", "", "third page " * 100])
        first = ingest.load_chunks(self.dir)
        self.assertEqual(first, ingest.load_chunks(self.dir))
        self.assertEqual([c["page"] for c in first], [1, 3, 3])
        self.assertEqual(len({c["id"] for c in first}), 3)
        for chunk in first:
            self.assertEqual(list(chunk), ["id", "text", "source", "page"])
            self.assertEqual(chunk["source"], "b.PDF")
            self.assertIs(type(chunk["page"]), int)

    def test_csv_rows(self):
        (self.dir / "f.csv").write_text(
            'item,fee\nID card,150\n,\n"Re, check",300,extra\n', encoding="utf-8-sig")
        chunks = ingest.load_chunks(self.dir)
        self.assertEqual([(c["page"], c["text"]) for c in chunks], [
            (2, "item: ID card; fee: 150"),
            (4, "item: Re, check; fee: 300; column3: extra"),
        ])

    def test_cp1252_csv(self):
        (self.dir / "w.csv").write_bytes("name\ncaf\u00e9\n".encode("cp1252"))
        self.assertEqual(ingest.load_chunks(self.dir)[0]["text"], "name: caf\u00e9")

    def test_bad_files_do_not_stop_good_ones(self):
        (self.dir / "broken.pdf").write_bytes(b"not a pdf")
        (self.dir / "broken.csv").write_bytes(b'a,b\n"unclosed,1\n')
        writer = PdfWriter()
        writer.add_blank_page(200, 200)
        writer.encrypt("secret")
        writer.write(str(self.dir / "locked.pdf"))
        write_pdf(self.dir / "blank.pdf", [""])
        write_pdf(self.dir / "good.pdf", ["hello"])
        chunks, files = ingest._ingest(self.dir)
        self.assertEqual([c["source"] for c in chunks], ["good.pdf"])
        self.assertEqual(files["blank.pdf"]["status"], "no_text")
        for name in ("broken.pdf", "broken.csv", "locked.pdf"):
            self.assertEqual(files[name]["status"], "failed", name)

    def test_empty_missing_and_ignored(self):
        self.assertEqual(ingest.load_chunks(self.dir / "nope"), [])
        (self.dir / "notes.txt").write_text("x")
        (self.dir / "sub").mkdir()
        write_pdf(self.dir / "sub" / "inner.pdf", ["x"])
        self.assertEqual(ingest.load_chunks(self.dir), [])

    def test_cli_export_and_report(self):
        write_pdf(self.dir / "a.pdf", ["hello"])
        out, report = self.dir / "c.json", self.dir / "r.json"
        with contextlib.redirect_stdout(io.StringIO()):
            ingest.main(["--folder", str(self.dir), "--export", str(out), "--report", str(report)])
        self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))), 1)
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["unique_ids"], 1)


if __name__ == "__main__":
    unittest.main()
