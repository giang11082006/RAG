import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))
import json

from app import INDEX_DIR, get_embeddings
from langchain_community.vectorstores import FAISS
import hashlib

# ham tao chunk_id => because when reload FAISS , chunks_id change
def create_chunk_id(doc):
    raw = (
        str(doc.metadata["source"]) + " " + str(doc.metadata["page"]) + " " + doc.page_content
    )
    return hashlib.sha256(raw.encode("UTF-8")).hexdigest()[:16]

vectors_store = FAISS.load_local(
    str(INDEX_DIR),
    get_embeddings(),
    allow_dangerous_deserialization=True
)
doc_store = vectors_store.docstore

chunks = []
for doc_id,doc in list(doc_store._dict.items()):
    chunks.append({
        "docstore_id": doc_id,
        "chunk_id": create_chunk_id(doc),
        "source": Path(doc.metadata.get("source")).name,
        "page": doc.metadata.get("page"),
        "content": doc.page_content
    })

OUTPUT_PATH = Path(__file__).resolve().parents[2] / "evaluation"
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)
output_dir = OUTPUT_PATH  / "chunks.json"


with open(output_dir, "w", encoding="utf-8") as f:
    json.dump(
        chunks,
        f,
        ensure_ascii=False,
        indent=4
    )

print(f"Exported {len(chunks)} chunks")
print(f"Saved at: {output_dir}")