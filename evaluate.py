import csv
import warnings
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


if (PROJECT_ROOT / "rag.py").exists():
    from rag import answer
else:
    warnings.warn("rag.py not found; using dummy answer() implementation.")
    print("WARNING: rag.py not found; using dummy answer() implementation.")

    def answer(question):
        return {"answer": "", "sources": []}


if (PROJECT_ROOT / "retriever.py").exists():
    from retriever import search
else:
    warnings.warn("retriever.py not found; using dummy search() implementation.")
    print("WARNING: retriever.py not found; using dummy search() implementation.")

    def search(question, k=4):
        return []


def get_value(item, key, default=None):
    if isinstance(item, dict):
        if key in item:
            return item[key]
        metadata = item.get("metadata")
        if isinstance(metadata, dict) and key in metadata:
            return metadata[key]
    return getattr(item, key, default)


def normalized_source(value):
    if value is None:
        return ""
    return str(value).replace("\\", "/").rstrip("/").lower().rsplit("/", 1)[-1]


def matches_source_and_page(item, expected_source, expected_page):
    item_source = normalized_source(
        get_value(item, "source") or get_value(item, "file")
    )
    item_page = get_value(item, "page")
    return (
        item_source == normalized_source(expected_source)
        and str(item_page).strip() == str(expected_page).strip()
    )


questions_path = PROJECT_ROOT / "questions.csv"
results_path = PROJECT_ROOT / "results.csv"

if not questions_path.exists():
    raise FileNotFoundError(f"Missing required file: {questions_path}")

with questions_path.open("r", newline="", encoding="utf-8-sig") as questions_file:
    reader = csv.DictReader(questions_file)
    required_columns = {"question", "expected", "source", "page"}
    fieldnames_in_input = reader.fieldnames

    if fieldnames_in_input is None:
        rows = []
    else:
        missing_columns = required_columns - set(fieldnames_in_input)
        if missing_columns:
            raise ValueError(
                "questions.csv is missing columns: "
                + ", ".join(sorted(missing_columns))
            )
        rows = list(reader)

output_rows = []
source_hits = 0
page_hits = 0
both_hits = 0

for row in rows:
    question = (row.get("question") or "").strip()
    answer_text = ""
    top_four = []

    if not question:
        answer_text = "ERROR: Empty question."
    else:
        try:
            result = answer(question)
            answer_text = (
                result.get("answer", "")
                if isinstance(result, dict)
                else ""
            )
        except Exception as exc:
            answer_text = f"ERROR: answer() failed: {exc}"

        try:
            top_four = list(search(question, k=4)[:4])
        except Exception as exc:
            answer_text = (
                f"{answer_text}\nERROR: search() failed: {exc}".strip()
            )
            top_four = []

    output_rows.append(
        {
            "question": row["question"],
            "expected": row["expected"],
            "source": row["source"],
            "page": row["page"],
            "answer": answer_text,
            "top4": str(top_four),
            "correct": "",
        }
    )

    source_match = any(
        normalized_source(
            get_value(item, "source") or get_value(item, "file")
        )
        == normalized_source(row["source"].strip())
        for item in top_four
    )
    page_match = any(
        str(get_value(item, "page")).strip() == row["page"].strip()
        for item in top_four
    )
    both_match = any(
        matches_source_and_page(item, row["source"], row["page"])
        for item in top_four
    )

    source_hits += int(source_match)
    page_hits += int(page_match)
    both_hits += int(both_match)

fieldnames = [
    "question",
    "expected",
    "source",
    "page",
    "answer",
    "top4",
    "correct",
]

with results_path.open("w", newline="", encoding="utf-8-sig") as results_file:
    writer = csv.DictWriter(results_file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(output_rows)

total = len(rows)
source_percent = 100 * source_hits / total if total else 0
page_percent = 100 * page_hits / total if total else 0
both_percent = 100 * both_hits / total if total else 0

print(f"Correct source in top 4: {source_hits}/{total} ({source_percent:.1f}%)")
print(f"Correct page in top 4: {page_hits}/{total} ({page_percent:.1f}%)")
print(
    f"Correct source and page in top 4: "
    f"{both_hits}/{total} ({both_percent:.1f}%)"
)
print(f"Saved results to {results_path}")
