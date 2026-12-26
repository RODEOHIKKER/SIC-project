"""Data ingestion (Member 1): turn the PDF and CSV files in a folder into chunks.

Team contract: load_chunks(folder="data") -> [{"id", "text", "source", "page"}]
For a CSV file, "page" is the row number as a spreadsheet shows it (header = row 1).
"""

import argparse
import csv
import hashlib
import json
import logging
from pathlib import Path

from pypdf import PdfReader

CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
SUPPORTED = (".pdf", ".csv")

log = logging.getLogger("ingest")


def clean_text(text):
    """Collapse all runs of whitespace; wording and punctuation are unchanged."""
    text = text.encode("utf-8", "replace").decode("utf-8")  # drop broken characters
    return " ".join(text.replace("\x00", " ").split())


def split_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Cut text into windows of `size` characters that share `overlap` characters."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            break
        start += size - overlap
    return chunks


def make_id(source, page, number):
    """Same file name, page/row and chunk number always give the same id."""
    key = json.dumps([source, page, number])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def read_pdf(path):
    """Yield (physical page number, text) for every readable page."""
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError("file is password-protected")
    for number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as error:  # one bad page must not lose the whole file
            log.warning("%s page %d: could not extract text (%s)", path.name, number, error)
            continue
        yield number, text


def _read_rows(path, encoding):
    with path.open(newline="", encoding=encoding) as handle:
        return list(csv.reader(handle, strict=True))


def read_csv(path):
    """Yield (row number, "column: value; ...") for every non-empty data row."""
    if b"\x00" in path.read_bytes():
        raise ValueError("not a plain text CSV (save it as 'CSV UTF-8')")
    try:
        rows = _read_rows(path, "utf-8-sig")
    except UnicodeDecodeError:
        log.warning("%s: not UTF-8, reading as Windows-1252; check the sample text", path.name)
        rows = _read_rows(path, "cp1252")
    if not rows:
        return
    header = [clean_text(name) for name in rows[0]]
    for number, row in enumerate(rows[1:], start=2):
        fields = []
        for position, value in enumerate(row):
            value = clean_text(value)
            if not value:
                continue
            name = header[position] if position < len(header) else ""
            fields.append(f"{name or f'column{position + 1}'}: {value}")
        if fields:
            yield number, "; ".join(fields)


def _ingest(folder):
    """Return (chunks, per-file summary). One bad file never stops the others."""
    folder = Path(folder)
    chunks, files = [], {}
    if not folder.is_dir():
        log.warning("folder not found: %s", folder)
        return chunks, files
    paths = sorted(
        (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED),
        key=lambda p: p.name,
    )
    if not paths:
        log.warning("no PDF or CSV files in %s", folder)

    for path in paths:
        is_pdf = path.suffix.lower() == ".pdf"
        file_chunks, used = [], []
        try:
            for page, text in (read_pdf if is_pdf else read_csv)(path):
                pieces = split_text(clean_text(text))
                if pieces:
                    used.append(page)
                for number, piece in enumerate(pieces):
                    file_chunks.append(
                        {"id": make_id(path.name, page, number), "text": piece,
                         "source": path.name, "page": page}
                    )
        except Exception as error:
            log.warning("skipped %s: %s", path.name, error)
            files[path.name] = {"status": "failed", "error": str(error), "chunks": 0}
            continue
        if not file_chunks:
            log.warning("%s: no text found (scanned PDF or empty file?)", path.name)
        chunks.extend(file_chunks)
        files[path.name] = {
            "status": "ok" if file_chunks else "no_text",
            "unit": "page" if is_pdf else "row",
            "usable": used,
            "chunks": len(file_chunks),
        }
    return chunks, files


def load_chunks(folder="data"):
    """Return chunks for every PDF and CSV file directly inside `folder`."""
    return _ingest(folder)[0]


def make_report(chunks, files):
    lengths = [len(c["text"]) for c in chunks]
    return {
        "settings": {"chunk_size": CHUNK_SIZE, "overlap": CHUNK_OVERLAP},
        "files": files,
        "chunk_count": len(chunks),
        "unique_ids": len({c["id"] for c in chunks}),
        "length_min": min(lengths, default=0),
        "length_max": max(lengths, default=0),
        "length_mean": round(sum(lengths) / len(lengths), 1) if lengths else 0,
    }


def _write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chunk the PDF and CSV files in a folder.")
    parser.add_argument("--folder", default="data")
    parser.add_argument("--export", help="write all chunks to this JSON file")
    parser.add_argument("--report", help="write a summary to this JSON file")
    args = parser.parse_args(argv)
    logging.basicConfig(format="%(levelname)s: %(message)s")

    chunks, files = _ingest(args.folder)
    report = make_report(chunks, files)
    print(f"Files: {len(files)}  Chunks: {len(chunks)}  Unique ids: {report['unique_ids']}")
    for chunk in chunks[:2]:
        print(f"\n{chunk['source']}, page/row {chunk['page']}, id {chunk['id'][:12]}...")
        print(f"  {ascii(chunk['text'][:200])}")  # ascii() is safe on any Windows console
    if args.export:
        _write_json(args.export, chunks)
    if args.report:
        _write_json(args.report, report)


if __name__ == "__main__":
    main()
