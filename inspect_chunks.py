import json
from pathlib import Path

from app import INDEX_DIR, get_embeddings
from langchain_community.vectorstores import FAISS


# 1. Load FAISS index
db = FAISS.load_local(
    str(INDEX_DIR),
    get_embeddings(),
    allow_dangerous_deserialization=True
)

# 2. Đọc tất cả Documents được lưu trong Docstore
chunks = []

for vector_position, docstore_id in sorted(
    db.index_to_docstore_id.items()
):
    doc = db.docstore.search(docstore_id)

    if isinstance(doc, str):
        continue

    chunks.append({
        "vector_position": vector_position,
        "docstore_id": docstore_id,
        "chunk_id": doc.metadata.get("chunk_id"),
        "source": doc.metadata.get("source"),
        "page": doc.metadata.get("page"),
        "content": doc.page_content
    })


# 3. Xuất ra JSON
output_dir = Path(__file__).resolve().parent / "evaluation"
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "chunks.json"

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(
        chunks,
        f,
        ensure_ascii=False,
        indent=4
    )

print(f"Exported {len(chunks)} chunks")
print(f"Saved at: {output_file}")