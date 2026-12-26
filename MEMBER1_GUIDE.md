# Member 1 guide: data ingestion (PDF and CSV)

## 1. Your job
RAG has two stages. Indexing: files -> **text chunks (you)** -> embeddings -> Chroma.
Answering: question -> closest chunks -> llama3.2 -> answer with sources.
**No model is trained.** "Adding CSV" means turning CSV rows into text that can be searched.

| Step | What | Why |
|---|---|---|
| Read | PDF page by page, CSV row by row | keeps the citation exact |
| Clean | collapse extra spaces and newlines | less noise, same wording |
| Chunk | 800 characters, 100 overlap | focused search; overlap keeps context at cuts |
| Label | id, text, source, page | ids stay stable; answers can cite |

A chunk may cut a word in half; the overlap means the next chunk has it whole.
A CSV row becomes `item: Duplicate ID card; amount_rupees: 150`, so the column names travel with the values.
For CSV, `page` holds the spreadsheet row number (header = row 1).
PDF `page` is the position in the file, which can differ from the number printed on the page.

## 2. Set up in VS Code (Windows)
1. Install Python 3.10 or newer (tick "Add Python to PATH"), Git and VS Code with the Python extension.
2. In a terminal:

       git clone https://github.com/RODEOHIKKER/SIC-project.git
       cd SIC-project
       git checkout Member-1
       git merge origin/main
       code .

3. Unzip member1.zip and copy its **contents** (including `.gitignore`) into the `SIC-project` folder.
4. In VS Code open Terminal > New Terminal:

       python -m venv venv
       venv\Scripts\activate
       pip install -r requirements-member1.txt

   If activation is blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
   Mac/Linux: `source venv/bin/activate`.
5. Press Ctrl+Shift+P > "Python: Select Interpreter" > the one inside `venv`.

## 3. Run your code

    python -m unittest discover -s tests
    python ingest.py --folder samples
    python ingest.py --folder samples --export chunks.json --report report.json

Expect 10 tests OK, then `Files: 2  Chunks: 5  Unique ids: 5`. Open the two JSON files to see your output.

## 4. Push to GitHub
You need to be a collaborator on the repository.

    git status
    git add ingest.py tests tools samples requirements-member1.txt .gitignore dataset_manifest.csv MEMBER1_GUIDE.md
    git commit -m "Add Member 1 ingestion for PDF and CSV"
    git push origin Member-1

On GitHub: Pull requests > New pull request > base `main`, compare `Member-1`. Ask one teammate to review.
If Git asks who you are: `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`.

## 5. Real data
- Use official, current documents you are allowed to use. PDFs need selectable text.
- CSV: one header row, one record per row, saved as "CSV UTF-8".
- The repository can be read without signing in, so never commit private files. `data/` is ignored by Git.
- Record each file in `dataset_manifest.csv`.
- Do not mix old and new regulations.

## 6. Integration (after all pull requests are merged)
    git checkout main
    git pull
    pip install -r requirements.txt
    ollama pull llama3.2
    mkdir data        (then copy your PDF and CSV files into it)
    python retriever.py
    streamlit run app.py

The first `retriever.py` run downloads the embedding model, so you need internet.
If you tried it with the sample files, delete `db/` and `data/` before indexing real ones.

### Changes to ask your teammates for
1. **Member 4, app.py:** allow CSV uploads: `type=["pdf", "csv"]`, and change the "PDF" wording.
2. **Member 4, app.py:** a file with no text shows no error if `data/` holds other files. Check with
   `if not any(c["source"] == uploaded_pdf.name for c in chunks):`
3. **Member 3, rag.py:** with Ollama stopped, ollama 0.6.5 raises `ConnectionError`, which is not caught.
   Use `except (ConnectionError, httpx.ConnectError, httpx.ConnectTimeout):`
4. **Member 3 (optional):** cite CSV files as "row N" instead of "page N".
5. **Member 4:** in `questions.csv`, the `page` column of a CSV question is the row number.

## 7. Limits
- Scanned PDFs give no text (no OCR). Tables in PDFs may come out jumbled.
- CSV search finds rows. It cannot reliably count, total or average across rows.
- A very long row is split, and later pieces may lose some column names.
- If a file is deleted or becomes empty, its old chunks stay in the database: delete `db/` and index again.

## 8. What was tested
In a Linux workspace with Python 3.13: the 10 tests and the command line, with pypdf 6.21.4 and 7.4.2.
With teammates' files: indexing and search calls worked using a **stand-in** embedding (the real model
could not be downloaded there). `rag.py` was run with Ollama unavailable. Not tested: Windows, search
quality, real answers, the Streamlit screen, or your real documents.

## 9. Report and viva
Your report section: data sources, extraction, cleaning, chunking, and counts from `report.json`.
Lifecycle: problem, data collection, cleaning, EDA (the report), features (chunks and embeddings),
pretrained model choice, no training, evaluation, deployment, monitoring.

| Question | Answer |
|---|---|
| Did you train a model? | No. Pretrained models; files are indexed, not learned. |
| Why 800 and 100? | The team's starting choice; it can be tuned using evaluation. |
| Why stable ids? | Indexing the same file again does not create duplicates. |
| How is CSV handled? | Each row becomes "column: value" text with its row number. |
| What if a file is corrupt? | It is skipped with a warning; other files still load. |
