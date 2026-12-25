from pathlib import Path
import warnings

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"


if (PROJECT_ROOT / "rag.py").exists():
    from rag import answer
else:
    warnings.warn("rag.py not found; using dummy answer() implementation.")
    print("WARNING: rag.py not found; using dummy answer() implementation.")

    def answer(question):
        return {
            "answer": "RAG is unavailable because rag.py was not found.",
            "sources": [],
        }


if (PROJECT_ROOT / "ingest.py").exists():
    from ingest import load_chunks
else:
    warnings.warn("ingest.py not found; using dummy load_chunks() implementation.")
    print("WARNING: ingest.py not found; using dummy load_chunks() implementation.")

    def load_chunks(folder="data"):
        return []


if (PROJECT_ROOT / "retriever.py").exists():
    from retriever import index
else:
    warnings.warn("retriever.py not found; using dummy index() implementation.")
    print("WARNING: retriever.py not found; using dummy index() implementation.")

    def index(chunks):
        return None


st.set_page_config(page_title="RAG System", page_icon=":books:")
st.title("RAG Question Answering")

question = st.text_area("Question", height=120)

if st.button("Ask"):
    if not question.strip():
        st.error("Please enter a question.")
    else:
        with st.spinner("Finding an answer..."):
            try:
                result = answer(question)
            except Exception as exc:
                st.error(f"Failed to answer the question: {exc}")
            else:
                st.subheader("Answer")
                st.write(result.get("answer", "") if isinstance(result, dict) else "")

                st.subheader("Sources")
                sources = result.get("sources", []) if isinstance(result, dict) else []
                if not sources:
                    st.info("No sources returned.")
                else:
                    for source in sources:
                        if isinstance(source, dict):
                            source_name = (
                                source.get("source")
                                or source.get("file")
                                or source.get("filename")
                                or "Unknown source"
                            )
                            page = source.get("page")
                            text = source.get("text") or source.get("content") or ""
                            label = str(source_name)
                            if page is not None:
                                label += f", page {page}"
                            st.markdown(f"**{label}**")
                            if text:
                                st.write(text)
                        else:
                            st.write(source)


st.divider()
st.subheader("Upload PDF")

uploaded_pdf = st.file_uploader("Choose a PDF", type=["pdf"])

if uploaded_pdf is not None:
    if st.button("Index PDF"):
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            pdf_path = DATA_DIR / uploaded_pdf.name
            pdf_path.write_bytes(uploaded_pdf.getvalue())

            with st.spinner("Loading and indexing PDF..."):
                chunks = load_chunks(folder="data")
                if not chunks:
                    st.error("The uploaded PDF yielded no text.")
                else:
                    index(chunks)
                    st.success(
                        f"Indexed {len(chunks)} chunks from {uploaded_pdf.name}."
                    )
        except Exception as exc:
            st.error(f"Failed to process PDF: {exc}")
