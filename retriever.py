"""Vector database layer (Member 2): stores chunks in Chroma and searches them."""

from pathlib import Path

import chromadb

DB_PATH = "db"
COLLECTION_NAME = "documents"
BATCH_SIZE = 100
DUMMY_SOURCE = "dummy.pdf"


def _get_collection():
    """Open (or create) the collection, using Chroma's default embedding model."""
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(name=COLLECTION_NAME)


def index(chunks):
    """Store chunks: dicts with keys id, text, source, page.

    Old chunks of every source in the input are deleted first, so a
    re-uploaded file leaves nothing stale behind.
    """
    if not chunks:
        print("index(): no chunks to store.")
        return

    collection = _get_collection()

    for source in {chunk["source"] for chunk in chunks}:
        collection.delete(where={"source": source})

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        collection.upsert(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            metadatas=[{"source": c["source"], "page": c["page"]} for c in batch],
        )


def search(question, k=4):
    """Return up to k closest chunks as {text, source, page, distance} dicts.

    A smaller distance means a closer match. Returns [] if the question is
    blank, k <= 0, or nothing has been indexed.
    """
    if not question or not question.strip() or k <= 0:
        return []

    collection = _get_collection()
    count = collection.count()
    if count == 0:
        return []

    result = collection.query(query_texts=[question], n_results=min(k, count))

    # Chroma returns one list per query; we sent one query, so take index 0.
    return [
        {
            "text": text,
            "source": meta["source"],
            "page": meta["page"],
            "distance": distance,
        }
        for text, meta, distance in zip(
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        )
    ]


def _dummy_chunks():
    """Stand-in data, used only while ingest.py does not exist."""
    texts = [
        "Students need at least 75% attendance to sit for the semester exam.",
        "The library fine for a late book is 2 rupees per day.",
        "A student must score 40 marks out of 100 to pass a course.",
    ]
    return [
        {"id": f"{DUMMY_SOURCE}-p{n}-c0", "text": text, "source": DUMMY_SOURCE, "page": n}
        for n, text in enumerate(texts, start=1)
    ]


if __name__ == "__main__":
    if Path(__file__).with_name("ingest.py").exists():
        from ingest import load_chunks

        # Remove any dummy data left over from earlier test runs.
        _get_collection().delete(where={"source": DUMMY_SOURCE})
        chunks = load_chunks()
    else:
        print("WARNING: ingest.py not found. Using DUMMY chunks.")
        chunks = _dummy_chunks()

    index(chunks)
    print(f"Indexed {len(chunks)} chunks.")

    question = "What is the minimum attendance required?"
    print(f"\nSample search: {question}")
    results = search(question)
    if not results:
        print("No results. Is there a readable PDF in data/?")
    for r in results:
        print(f"  {r['distance']:.3f}  {r['source']}, page {r['page']}: {r['text'][:80]}")
