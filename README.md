# AI Learning Assistant — LangChain RAG MVP

A local PDF knowledge base using LangChain loaders/splitters, local multilingual Hugging Face embeddings, FAISS, and Google's Gemini API.

## Setup (PowerShell on Windows)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set your Google API key. Keep `.env` secret. Add PDFs inside `data/` (for example `data/ISLR_First_Printing.pdf`).

```powershell
python app.py ingest
python app.py chat
```

To refresh the index after changing files, rerun `python app.py ingest`.

## Development roadmap

- [Overall project plan](docs/PROJECT_PLAN.md)
- [Retrieval evaluation](docs/features/retrieval-evaluation.md)
- [Multi-hop retrieval](docs/features/multi-hop-retrieval.md)
- [Conversation memory](docs/features/conversation-memory.md)
- [AI contribution instructions](AI_INSTRUCTIONS.md)

## Suggested checks

1. Ask a fact clearly stated in your PDF. Verify the answer and cited page.
2. Ask something not present in the PDF. The assistant should decline; prompt-only restrictions are not a guarantee.
3. Ask in Vietnamese about an English section. Inspect whether the retriever finds the right pages.

## Design notes

- `PyPDFLoader` gives per-page metadata, with `page` typically zero-indexed; printed page is `page + 1`.
- `chunk_size=1000` and `chunk_overlap=200` are **characters**, not tokens.
- The embedding model is multilingual and runs locally; first run downloads weights.
- FAISS uses a local persisted index. `allow_dangerous_deserialization=True` is safe **only for trusted indexes you generated yourself**. Never load untrusted FAISS pickle artifacts.
- Citation markers in the generated answer are **not verified**. The printed retrieval sources show what was retrieved, not proof of the answer's correctness.
- Answers are one-turn: no conversation-memory support yet. PDFs containing scanned images may require OCR.
- API quota, network and availability of a model depend on your Google account. Change `GEMINI_MODEL` if your key cannot access the default model.
- This is a basic RAG MVP, not production-grade authentication, authorization, document-level access control, or quality evaluation.
