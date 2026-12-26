from pathlib import Path

import httpx
import ollama


MODEL = "llama3.2"
_RETRIEVER_FILE = Path(__file__).with_name("retriever.py")

if _RETRIEVER_FILE.is_file():
    from retriever import search
else:
    print(
        f"WARNING: {_RETRIEVER_FILE} was not found; using a dummy retriever "
        "that returns no documents."
    )

    def search(question, k):
        return []


def answer(question):
    """Answer a question using only retrieved context."""
    documents = search(question, 4)
    if not documents:
        return {"answer": "I don't know", "sources": []}

    context = "\n\n".join(
        f"[Source: {document['source']}, page {document['page']}]\n"
        f"{document['text']}"
        for document in documents
    )

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer the question using only the retrieved context. "
                        "If the context does not contain the answer, reply with "
                        'exactly "I don\'t know" and nothing else.'
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Retrieved context:\n{context}\n\n"
                        f"Question: {question}"
                    ),
                },
            ],
        )
    except (ConnectionError, httpx.ConnectError, httpx.ConnectTimeout):
        return {
            "answer": "Ollama is unavailable. Start Ollama and try again.",
            "sources": [],
        }

    answer_text = response.message.content.strip()
    if answer_text == "I don't know":
        return {"answer": answer_text, "sources": []}

    sources = list(
        dict.fromkeys(
            f"{document['source']}, page {document['page']}"
            for document in documents
        )
    )
    return {"answer": answer_text, "sources": sources}
