"""Create a clearly FICTIONAL demo PDF and CSV in samples/ (standard library only)."""

import csv
import textwrap
from pathlib import Path


def write_pdf(path, pages):
    """Write a minimal text PDF; each item of `pages` is one page ('' = blank)."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None,
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        lines = textwrap.wrap(text, 80)
        body = "".join(
            "({}) Tj T* ".format(line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)"))
            for line in lines
        )
        stream = f"BT /F1 11 Tf 14 TL 50 780 Td {body}ET"
        kids.append(f"{len(objects) + 1} 0 R")
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                       f"/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects) + 2} 0 R >>")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(out)


def main():
    folder = Path(__file__).resolve().parent.parent / "samples"
    folder.mkdir(exist_ok=True)
    notice = "FICTIONAL DEMO COLLEGE. Not a real policy. "
    write_pdf(folder / "FICTIONAL_demo_college_rules.pdf", [
        notice + "Students need at least 75 percent attendance to sit for the semester exam.",
        "",
        notice + "The library fine for a late book is 2 rupees per day. "
        + "This sentence pads the page so that it is longer than one chunk. " * 14,
    ])
    with (folder / "FICTIONAL_demo_fees.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["notice", "item", "amount_rupees"])
        writer.writerow(["FICTIONAL", "Revaluation fee per subject", "300"])
        writer.writerow(["FICTIONAL", "Duplicate ID card", "150"])
    print(f"Demo files written to {folder}")


if __name__ == "__main__":
    main()
