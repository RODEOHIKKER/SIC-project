from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"


try:
    from rag import answer
except ImportError as exc:
    answer = None
    rag_import_error = exc
else:
    rag_import_error = None

try:
    from ingest import load_chunks
except ImportError as exc:
    load_chunks = None
    ingest_import_error = exc
else:
    ingest_import_error = None

try:
    from retriever import index
except ImportError as exc:
    index = None
    retriever_import_error = exc
else:
    retriever_import_error = None


st.set_page_config(page_title="RAG System", page_icon=":books:")
st.title("RAG Question Answering")

question = st.text_area("Question", height=120)

if st.button("Ask"):
    if not question.strip():
        st.error("Please enter a question.")
    elif answer is None:
        st.error(f"Cannot answer questions: rag.py could not be loaded ({rag_import_error}).")
    else:
        with st.spinner("Finding an answer..."):
            try:
                result = answer(question)
            except Exception as exc:
                st.error(f"Failed to answer the question: {exc}")
            else:
                st.subheader("Answer")
                if not isinstance(result, dict):
                    st.error("The answer module returned an unexpected result.")
                else:
                    st.write(result.get("answer", ""))

                st.subheader("Sources")
                sources = result.get("sources", []) if isinstance(result, dict) else []
                if not sources:
                    st.info("No sources returned.")
                else:
                    for source in sources:
                        if isinstance(source, dict):
                            source_name = source.get("source") or "Unknown source"
                            page = source.get("page")
                            label = f"{source_name}, page {page}" if page is not None else str(source_name)
                            st.markdown(f"- **{label}**")
                        else:
                            st.markdown(f"- {source}")


st.divider()
st.subheader("Upload PDF")

uploaded_pdf = st.file_uploader("Choose a PDF", type=["pdf"])

if uploaded_pdf is not None:
    if st.button("Index PDF"):
        if load_chunks is None or index is None:
            missing_modules = []
            if load_chunks is None:
                missing_modules.append(f"ingest.py ({ingest_import_error})")
            if index is None:
                missing_modules.append(f"retriever.py ({retriever_import_error})")
            st.error("Cannot index PDF: " + ", ".join(missing_modules))
            st.stop()

        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            pdf_path = DATA_DIR / uploaded_pdf.name
            pdf_path.write_bytes(uploaded_pdf.getvalue())

            with st.spinner("Loading and indexing PDF..."):
                chunks = load_chunks(folder="data")
                if not isinstance(chunks, list):
                    st.error("The ingestion module returned an invalid chunk format.")
                    st.stop()

                uploaded_chunks = [
                    chunk
                    for chunk in chunks
                    if isinstance(chunk, dict)
                    and chunk.get("source") == uploaded_pdf.name
                ]

                if not uploaded_chunks:
                    st.error("The uploaded PDF yielded no text.")
                else:
                    index(uploaded_chunks)
                    st.success(
                        f"Indexed {len(uploaded_chunks)} chunks from {uploaded_pdf.name}."
                    )
        except Exception as exc:
            st.error(f"Failed to process PDF: {exc}")
