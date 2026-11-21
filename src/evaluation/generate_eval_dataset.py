import json
import os
import random
import time
from collections import defaultdict
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()

# Cấu hình đường dẫn (tự động trỏ về gốc dự án)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORPUS_FILE = PROJECT_ROOT / "evaluation" / "chunks.json"
OUTPUT_EVAL_FILE = PROJECT_ROOT / "evaluation" / "eval_dataset.json"

# Khởi tạo Gemini client (tự động lấy GEMINI_API_KEY từ .env)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_NAME = "gemini-2.5-flash"  # Nhanh, thông minh và tiết kiệm quota nhất


# Định nghĩa cấu trúc đầu ra bắt buộc cho Gemini
class GeneratedQA(BaseModel):
    is_valid_chunk: bool = Field(
        description="False nếu đoạn văn chỉ là mục lục, danh mục tài liệu tham khảo, số trang, lời cảm ơn hoặc công thức bị lỗi không đủ ngữ cảnh."
    )
    question: str = Field(
        description="Câu hỏi tự nhiên của người học dựa trên đoạn văn. Không nhắc đến 'đoạn văn trên' hay 'theo tác giả'."
    )
    ground_truth: str = Field(
        description="Câu trả lời chuẩn xác, ngắn gọn và đầy đủ ý dựa trên thông tin trong đoạn văn."
    )
    question_type: str = Field(
        description="Phân loại: 'factoid' (tra cứu khái niệm/định nghĩa) hoặc 'conceptual' (giải thích cơ chế/so sánh)."
    )


def load_and_filter_corpus(corpus_path: Path) -> dict[str, list[dict]]:
    """Đọc corpus JSON/JSONL, lọc chunk quá ngắn và gom nhóm theo source."""
    grouped_chunks = defaultdict(list)

    with corpus_path.open("r", encoding="utf-8") as f:
        content = f.read()

    records = []
    try:
        parsed = json.loads(content)
        if isinstance(parsed, list):
            records = parsed
        elif isinstance(parsed, dict):
            records = [parsed]
        else:
            raise ValueError("Corpus phải là một JSON array hoặc JSON object.")
    except json.JSONDecodeError:
        # Hỗ trợ cả định dạng JSONL cũ để không làm gián đoạn corpus hiện có.
        for line in content.splitlines():
            if line.strip():
                records.append(json.loads(line))

    for record in records:
        if not isinstance(record, dict):
            continue
        content = record.get("content", "").strip()

        # Lọc sơ bộ: Bỏ qua các chunk quá ngắn (< 250 ký tự) hoặc toàn số/ký tự đặc biệt
        if len(content) < 250:
            continue
        alpha_ratio = sum(c.isalpha() for c in content) / max(len(content), 1)
        if alpha_ratio < 0.5:
            continue

        source = record.get("source", "unknown")
        grouped_chunks[source].append(record)

    return grouped_chunks


def stratified_sample(grouped_chunks: dict[str, list[dict]], total_samples: int = 120) -> list[dict]:
    """Lấy mẫu đều giữa các tài liệu để bộ test không bị thiên lệch về 1 cuốn sách dày."""
    sources = list(grouped_chunks.keys())
    if not sources:
        return []

    sampled = []
    remaining_samples = total_samples

    for source_index, source in enumerate(sources):
        chunks = grouped_chunks[source]
        # Bỏ qua 5% chunk đầu và 10% chunk cuối của mỗi sách (thường là bìa, mục lục, references)
        trim_start = int(len(chunks) * 0.05)
        trim_end = int(len(chunks) * 0.90)
        clean_pool = chunks[trim_start:trim_end] if trim_end > trim_start else chunks

        remaining_sources = len(sources) - source_index
        per_source = max(1, remaining_samples // remaining_sources)
        k = min(per_source, len(clean_pool))
        sampled.extend(random.sample(clean_pool, k))
        remaining_samples -= k

    random.shuffle(sampled)
    return sampled[:total_samples]


def generate_qa_for_chunk(chunk: dict) -> GeneratedQA | None:
    """Gọi Gemini API để sinh câu hỏi và đáp án chuẩn từ 1 chunk."""
    prompt = f"""Bạn là một giảng viên AI đang tạo bộ câu hỏi kiểm tra kiến thức từ giáo trình.
Hãy đọc đoạn trích sau từ tài liệu '{chunk["source"]}' (trang {chunk["page"]}):

---
{chunk["content"]}
---

Nhiệm vụ:
1. Kiểm tra xem đoạn trích này có chứa kiến thức học thuật có ý nghĩa không. Nếu chỉ là mục lục, tài liệu tham khảo (References), hoặc ký hiệu vỡ không hiểu được -> đặt is_valid_chunk = False.
2. Nếu hợp lệ, hãy đặt 1 câu hỏi rõ ràng, tự nhiên bằng tiếng Việt (hoặc tiếng Anh nếu thuật ngữ chuyên ngành không nên dịch) mà một sinh viên sẽ hỏi để tìm ra kiến thức này.
3. Tuyệt đối KHÔNG dùng các cụm từ như "Trong đoạn văn trên", "Theo hình 2.1", "Tác giả đã nói gì". Câu hỏi phải đứng độc lập được.
4. Viết câu trả lời chuẩn xác (ground_truth) bám sát nội dung đoạn trích."""

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeneratedQA,
                temperature=0.3,
            ),
        )
        # SDK tự động parse kết quả JSON trả về thành object GeneratedQA
        return response.parsed
    except Exception as e:
        print(f"Lỗi khi gọi Gemini API cho chunk {chunk['chunk_id']}: {e}")
        return None


def main():
    random.seed(42)

    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Thiếu GEMINI_API_KEY trong biến môi trường hoặc file .env.")
    if not CORPUS_FILE.exists():
        raise FileNotFoundError(f"Không tìm thấy corpus: {CORPUS_FILE}")

    print("1. Đang đọc và lọc corpus...")
    grouped_chunks = load_and_filter_corpus(CORPUS_FILE)
    for src, items in grouped_chunks.items():
        print(f"   - {src}: {len(items)} chunks đạt chuẩn độ dài")

    target_questions = 50
    candidates = stratified_sample(grouped_chunks, total_samples=140)
    print(f"\n2. Đã chọn {len(candidates)} chunks ứng viên. Bắt đầu sinh câu hỏi bằng Gemini...")

    OUTPUT_EVAL_FILE.parent.mkdir(parents=True, exist_ok=True)
    valid_count = 0

    with OUTPUT_EVAL_FILE.open("w", encoding="utf-8") as f:
        for i, chunk in enumerate(candidates, 1):
            if valid_count >= target_questions:
                break

            qa = generate_qa_for_chunk(chunk)
            if not qa or not qa.is_valid_chunk:
                print(f"[{i}/{len(candidates)}] Bỏ qua chunk rác: {chunk['chunk_id']}")
                continue

            eval_record = {
                "question_id": f"q_{valid_count + 1:03d}",
                "question": qa.question,
                "ground_truth": qa.ground_truth,
                "question_type": qa.question_type,
                "relevant_chunk_ids": [chunk["chunk_id"]],
                "source": chunk["source"],
                "page": chunk["page"],
            }

            f.write(json.dumps(eval_record, ensure_ascii=False) + "\n")
            valid_count += 1
            print(f"[{valid_count}/{target_questions}] Đã tạo: {qa.question[:70]}...")

            # Nghỉ 1.5s giữa các request để tránh dính giới hạn Free Tier (RPM) của Gemini
            time.sleep(1.5)

    print(f"\nHoàn tất! Đã lưu {valid_count} câu hỏi đánh giá tại: {OUTPUT_EVAL_FILE}")


if __name__ == "__main__":
    main()
