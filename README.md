# RAG-Based Domain Q&A System

A Python RAG project that answers questions from your own PDF documents and shows the file and page each answer came from. A web UI is planned; it is not included yet. Example domain: college regulations.

## Problem Statement

Finding a specific answer in long documents such as college regulations is slow, and a language model on its own does not reliably know what those documents say. This project lets users upload PDFs and ask questions about them. Answers are based on the retrieved text and include their source. If the documents do not contain the answer, the system is designed to say "I don't know".

## How It Works

We use Retrieval-Augmented Generation (RAG). No model is trained.

**Indexing** (when documents change)

`Upload PDFs → Extract and chunk text → Create embeddings → Store in Chroma DB`

**Answering** (for every question)

`Question → Search top 4 chunks → Prompt + LLM → Answer with sources`

- PDFs are read page by page and split into 800-character chunks with 100 characters of overlap.
- Chunks and questions are converted to embeddings, and the closest matches are retrieved.
- A local LLM answers using only the retrieved context.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python |
| PDF reading | pypdf |
| Vector store | ChromaDB (default embedding model) |
| LLM | llama3.2 via Ollama (runs locally, no API key) |
| UI | Streamlit |
| Tools | VS Code, Git, GitHub |

## Planned Features

- Support for TXT, CSV and Excel (.xlsx) files, in addition to PDF.
- Keyword (BM25) search and reranking.

## Team and Responsibilities

| Member | Area | Files | Responsibility |
|---|---|---|---|
| Jishnu | Data ingestion | `ingest.py` | Read PDFs, clean and chunk text |
| Varun | Vector database | `retriever.py` | Index chunks and search them |
| Snehal | LLM | `rag.py` | Generate answers with sources |
| Vaishnavi | UI and testing | `app.py`, `evaluate.py` | Web app, PDF upload, evaluation |
