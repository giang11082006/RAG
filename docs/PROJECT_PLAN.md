# Kế hoạch phát triển AI Learning Assistant

## 1. Mục tiêu

Phát triển ứng dụng hỏi đáp trên tài liệu học tập theo hướng dễ kiểm chứng: câu trả lời dựa trên nội dung đã nạp, nguồn trích dẫn truy ngược được, và chất lượng truy xuất có thể đo lường. Từng tính năng phải giữ được cách chạy CLI hiện tại cho đến khi có kế hoạch thay đổi giao diện riêng.

## 2. Trạng thái hiện tại

Repo hiện là MVP RAG cục bộ:

- `app.py ingest` đọc PDF trong `data/`, chia trang và chunk, tạo embedding Hugging Face rồi lưu FAISS vào `faiss_index/`.
- `app.py chat` tải index, truy xuất 4 chunk, gửi ngữ cảnh cùng câu hỏi tới Gemini và in nguồn/trang.
- `src/evaluation/export_corpus.py` xuất chunk từ FAISS thành `evaluation/chunks.json`.
- `src/evaluation/generate_eval_dataset.py` sinh bộ câu hỏi có đáp án chuẩn và `relevant_chunk_ids`; `evaluation/eval_dataset.json` hiện lưu JSONL.
- Chưa có runner đánh giá truy xuất, truy xuất nhiều bước hoặc bộ nhớ hội thoại.
- Đây là ứng dụng cục bộ một người dùng; chưa có đăng nhập, phân quyền hay lưu session hội thoại.

## 3. Nguyên tắc phát triển

1. Ưu tiên độ đúng, khả năng truy vết và trải nghiệm tiếng Việt.
2. Tách logic có thể kiểm thử khỏi tương tác CLI và gọi API bên ngoài.
3. Dùng bộ dữ liệu đánh giá cố định để so sánh trước/sau; không xem câu trả lời do LLM tự chấm là bằng chứng duy nhất.
4. Không làm mất metadata nguồn/trang khi chunk đi qua các bước retrieval và generation.
5. Mặc định không lưu dữ liệu hội thoại lâu dài. Mọi thay đổi về retention hoặc quyền riêng tư phải được nêu rõ trước khi triển khai.
6. Giữ thay đổi nhỏ, tương thích cấu hình hiện có; báo lỗi rõ ràng thay vì âm thầm bỏ qua.

## 4. Roadmap và ưu tiên

| Thứ tự | Hạng mục | Ưu tiên | Phụ thuộc | Kết quả chính |
|---|---|---|---|---|
| 0 | Ổn định cấu hình, metadata và kiểm thử nền | P0 | Không | Kiểm thử được ingest, retrieval và trích dẫn mà không gọi dịch vụ thật |
| 1 | Đánh giá chất lượng retrieval | P0 | 0 | Tính Recall@k, Hit@k, MRR và so sánh cấu hình |
| 2 | Cải thiện retrieval đơn câu hỏi | P1 | 1 | Đo được hiệu quả của filter, hybrid search, query rewriting hoặc reranking trước khi chọn |
| 3 | Multi-hop retrieval | P1 | 1, 2 | Trả lời câu hỏi cần tổng hợp nhiều nguồn với bằng chứng cho từng bước |
| 4 | Conversation memory | P2 | 0, 1 | Hỗ trợ câu hỏi tiếp nối trong phạm vi một session |
| 5 | Tối ưu vận hành | P2 | 1–4 | Logging có cấu trúc, đo latency/cost, xử lý lỗi và cache có giới hạn |

P0/P1/P2 lần lượt là bắt buộc cho nền tảng, ưu tiên tiếp theo và chỉ làm sau khi nhu cầu được xác nhận. Không triển khai đồng thời các biến thể retrieval chỉ vì chúng có trong danh sách; dùng đánh giá để chọn.

## 5. Kế hoạch theo giai đoạn

### Giai đoạn 0 — Nền tảng kiểm thử và hợp đồng dữ liệu

- Tổ chức logic retrieval thành hàm/module có thể gọi độc lập với vòng lặp CLI.
- Chốt schema tài liệu: nội dung, source, page và định danh chunk ổn định.
- Thêm kiểm thử đơn vị cho định dạng dữ liệu, metadata, prompt/context assembly và lỗi index thiếu.
- Tạo thư mục `tests/` khi bắt đầu đưa kiểm thử vào repo.

**Hoàn tất khi:** kiểm thử không cần Gemini/API key; thay đổi schema có xử lý tương thích hoặc lỗi chỉ dẫn nâng cấp rõ ràng.

### Giai đoạn 1 — Retrieval evaluation

- Xác thực JSONL và liên kết `relevant_chunk_ids` với corpus/index hiện tại.
- Viết runner tái lập được cho các câu hỏi và các mức k.
- Tính Recall@k, Hit@k, MRR; báo số mẫu hợp lệ, lỗi và nhóm kết quả theo loại câu hỏi/tài liệu.
- Lưu cấu hình và kết quả baseline để so sánh; không ghi đè dataset gốc.

**Hoàn tất khi:** metric được kiểm tra bằng ví dụ nhỏ có kết quả tính tay; chạy offline sau khi index/corpus đã có; cấu hình baseline và kết quả có thể đối chiếu.

### Giai đoạn 2 — Retrieval đơn câu hỏi

- Dùng baseline để chọn thử nghiệm có giá trị: metadata filtering, MMR, hybrid search, query rewriting hoặc reranking.
- Mỗi thử nghiệm có cấu hình bật/tắt, so sánh trên cùng dataset và báo latency.
- Chỉ giữ phương án cải thiện chất lượng mà không làm suy giảm nghiêm trọng độ trễ hoặc tính ổn định.

**Hoàn tất khi:** có kết quả so sánh tái lập được và quyết định giữ/bỏ được ghi lại.

### Giai đoạn 3 — Multi-hop retrieval

- Nhận diện câu hỏi cần nhiều mảnh bằng chứng; phân rã thành câu hỏi con có giới hạn.
- Truy xuất theo từng câu hỏi con, khử trùng lặp, giữ nguồn/trang và giới hạn số vòng cùng tổng ngữ cảnh.
- Tổng hợp câu trả lời chỉ từ bằng chứng thu được; từ chối hoặc nêu rõ phần thiếu nếu không đủ bằng chứng.
- Đánh giá riêng trên tập câu hỏi nhiều bước với các chunk liên quan cho từng câu hỏi.

**Hoàn tất khi:** kiểm thử chứng minh hệ thống nối được bằng chứng từ nhiều nguồn, dừng khi đủ/không tiến triển và không đưa ra khẳng định không được hỗ trợ.

### Giai đoạn 4 — Conversation memory

- Dùng lịch sử gần nhất để giải quyết tham chiếu trong câu hỏi tiếp nối; không đưa toàn bộ hội thoại vào prompt vô hạn.
- Mặc định bộ nhớ chỉ sống trong tiến trình/session hiện tại; chưa lưu bền vững qua lần chạy.
- Tách lịch sử hội thoại khỏi tài liệu truy xuất; câu trả lời về kiến thức vẫn cần bằng chứng từ tài liệu.
- Xác định giới hạn cửa sổ, lệnh xóa/reset và hành vi khi session kết thúc trước khi phát triển.

**Hoàn tất khi:** các câu hỏi nối tiếp được hiểu đúng, session không lẫn dữ liệu, lệnh reset xóa trạng thái và kiểm thử xác nhận tài liệu không bị thay thế bởi memory.

## 6. Phụ thuộc và thứ tự triển khai

```text
Hợp đồng dữ liệu + kiểm thử nền
             |
             v
Retrieval evaluation ---> Retrieval đơn câu hỏi ---> Multi-hop retrieval
             |
             +-----------> Conversation memory
```

Đánh giá cần đi trước tối ưu retrieval để có baseline. Multi-hop phụ thuộc retrieval đơn bước đủ quan sát/đo lường. Memory có thể phát triển độc lập sau khi có kiểm thử nền, nhưng không được dùng thay cho bằng chứng RAG.

## 7. Definition of Done

- Có kiểm thử cho hành vi mới và các trường hợp lỗi quan trọng; không phụ thuộc mạng/API thật ở unit test.
- Đạt tiêu chí nghiệm thu trong tài liệu tính năng tương ứng.
- Metadata nguồn/trang và khả năng từ chối khi thiếu bằng chứng được giữ nguyên.
- Cấu hình, cách chạy, giới hạn và thay đổi hành vi được cập nhật trong README/tài liệu tính năng.
- Có số liệu so sánh khi thay đổi retrieval; nêu rõ metric, dataset và cấu hình.
- Không lưu secrets, không thêm dependency hoặc thay đổi ngoài phạm vi nếu không cần thiết.

## 8. Rủi ro và giới hạn

- Bộ đánh giá hiện được sinh tự động và có thể chứa nhãn/câu trả lời chưa chính xác; cần rà soát và mở rộng câu hỏi có nhiều chunk liên quan.
- Một bộ câu hỏi nhỏ có thể không đại diện cho toàn bộ tài liệu hoặc ngôn ngữ truy vấn.
- Retrieval đúng không đảm bảo câu trả lời sinh ra đúng; chất lượng generation cần đánh giá riêng.
- Multi-hop và memory tăng latency, token và nguy cơ suy diễn; đặt giới hạn rõ ràng và có đường lui.
- FAISS hiện tải pickle nội bộ bằng chế độ deserialization nguy hiểm; chỉ nạp index do dự án tạo và tin cậy, không nhận index không rõ nguồn.

## 9. Tài liệu tính năng

- [Đánh giá retrieval](./features/retrieval-evaluation.md)
- [Multi-hop retrieval](./features/multi-hop-retrieval.md)
- [Conversation memory](./features/conversation-memory.md)
- [Hướng dẫn AI trong repo](../AI_INSTRUCTIONS.md)
