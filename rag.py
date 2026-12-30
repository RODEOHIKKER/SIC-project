from pathlib import Path

import groq
import streamlit as st


MODEL = "openai/gpt-oss-120b"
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
        api_key = st.secrets["GROQ_API_KEY"]
    except Exception:
        return {
            "answer": "Groq API key is missing. Configure GROQ_API_KEY in Streamlit Secrets.",
            "sources": [],
        }

    if not isinstance(api_key, str) or not api_key.strip():
        return {
            "answer": "Groq API key is missing. Configure GROQ_API_KEY in Streamlit Secrets.",
            "sources": [],
        }

    try:
        client = groq.Groq(api_key=api_key)
        response = client.chat.completions.create(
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
    except groq.AuthenticationError:
        return {
            "answer": "Groq authentication failed. Check GROQ_API_KEY.",
            "sources": [],
        }
    except groq.RateLimitError:
        return {
            "answer": "Groq rate limit exceeded. Try again later.",
            "sources": [],
        }
    except (groq.APITimeoutError, groq.APIConnectionError):
        return {
            "answer": "Groq is unreachable or the request timed out. Try again.",
            "sources": [],
        }
    except groq.APIStatusError as exc:
        return {
            "answer": f"Groq API request failed (HTTP {exc.status_code}).",
            "sources": [],
        }
    except groq.APIError as exc:
        return {
            "answer": f"Groq API error: {exc}",
            "sources": [],
        }
    except Exception as exc:
        return {
            "answer": f"Groq request failed: {exc}",
            "sources": [],
        }

    answer_text = response.choices[0].message.content.strip()
    if answer_text == "I don't know":
        return {"answer": answer_text, "sources": []}

    sources = list(
        dict.fromkeys(
            f"{document['source']}, page {document['page']}"
            for document in documents
        )
    )
    return {"answer": answer_text, "sources": sources}
