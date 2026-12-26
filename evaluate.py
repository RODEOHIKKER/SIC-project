import csv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
QUESTIONS_PATH = PROJECT_ROOT / "questions.csv"
RESULTS_PATH = PROJECT_ROOT / "results.csv"
FIELDNAMES = [
    "question",
    "expected",
    "source",
    "page",
    "answer",
    "top4",
    "correct",
]

if (PROJECT_ROOT / "rag.py").is_file():
    from rag import answer
else:
    print("ERROR: rag.py was not found.")
    answer = None


if (PROJECT_ROOT / "retriever.py").is_file():
    from retriever import search
else:
    print("ERROR: retriever.py was not found.")
    search = None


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


def write_results(rows):
    with RESULTS_PATH.open("w", newline="", encoding="utf-8-sig") as results_file:
        writer = csv.DictWriter(results_file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if answer is None or search is None:
        write_results([])
        print(f"Saved an empty results file to {RESULTS_PATH}")
        return 1

    if not QUESTIONS_PATH.is_file():
        write_results([])
        print(f"ERROR: Missing required file: {QUESTIONS_PATH}")
        print(f"Saved an empty results file to {RESULTS_PATH}")
        return 1

    try:
        with QUESTIONS_PATH.open("r", newline="", encoding="utf-8-sig") as questions_file:
            reader = csv.DictReader(questions_file)
            if reader.fieldnames is None:
                write_results([])
                print("ERROR: questions.csv is empty.")
                print(f"Saved an empty results file to {RESULTS_PATH}")
                return 0

            required_columns = {"question", "expected", "source", "page"}
            missing_columns = required_columns - set(reader.fieldnames)
            if missing_columns:
                write_results([])
                print(
                    "ERROR: questions.csv is missing columns: "
                    + ", ".join(sorted(missing_columns))
                )
                print(f"Saved an empty results file to {RESULTS_PATH}")
                return 1

            rows = list(reader)
    except (OSError, csv.Error) as exc:
        write_results([])
        print(f"ERROR: Could not read questions.csv: {exc}")
        print(f"Saved an empty results file to {RESULTS_PATH}")
        return 1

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
                search_results = search(question, k=4)
                top_four = list(search_results[:4]) if search_results else []
            except Exception as exc:
                answer_text = (
                    f"{answer_text}\nERROR: search() failed: {exc}".strip()
                )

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

        expected_source = (row["source"] or "").strip()
        expected_page = (row["page"] or "").strip()

        source_match = bool(expected_source) and any(
            normalized_source(
                get_value(item, "source") or get_value(item, "file")
            )
            == normalized_source(expected_source)
            for item in top_four
        )
        page_match = bool(expected_page) and any(
            str(get_value(item, "page")).strip() == expected_page
            for item in top_four
        )
        both_match = bool(expected_source) and bool(expected_page) and any(
            matches_source_and_page(item, expected_source, expected_page)
            for item in top_four
        )

        source_hits += int(source_match)
        page_hits += int(page_match)
        both_hits += int(both_match)

    write_results(output_rows)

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
    print(f"Saved results to {RESULTS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
