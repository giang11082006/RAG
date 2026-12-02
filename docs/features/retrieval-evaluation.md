# Tính năng: Đánh giá Retrieval

## Mục tiêu

Đo khả năng tìm được các chunk liên quan trước khi thay đổi thuật toán retrieval. Kết quả phải tái lập được trên cùng corpus, index, dataset và cấu hình.

## Hiện trạng

- `src/evaluation/export_corpus.py` xuất chunk với `chunk_id`, source, page và content.
- `src/evaluation/generate_eval_dataset.py` tạo câu hỏi, `ground_truth` và `relevant_chunk_ids`.
- `evaluation/eval_dataset.json` hiện có định dạng JSONL.
- Chưa có chương trình chạy truy vấn trên dataset hoặc tính metric.

## Phạm vi MVP

1. Đọc JSONL theo từng dòng; kiểm tra trường bắt buộc, kiểu dữ liệu và `question_id` duy nhất.
2. Xác nhận các `relevant_chunk_ids` có tồn tại trong corpus. Dừng với thông báo chỉ rõ dòng/câu hỏi lỗi thay vì lặng lẽ bỏ qua.
3. Với từng câu hỏi, chạy retriever ở các mức k cấu hình được và lưu danh sách chunk trả về cùng rank, score nếu có.
4. Tính theo từng k:
   - **Hit@k:** có ít nhất một chunk liên quan trong top-k.
   - **Recall@k:** số chunk liên quan trong top-k chia tổng số chunk liên quan đã gán nhãn.
   - **MRR:** nghịch đảo rank của chunk liên quan đầu tiên; bằng 0 nếu không tìm thấy.
5. Báo kết quả tổng thể và breakdown theo `question_type`/source; ghi cấu hình, số câu hợp lệ, thời gian chạy và lỗi.

Với một nhãn liên quan, Hit@k và Recall@k cùng kết quả; vẫn báo riêng để schema hỗ trợ câu hỏi có nhiều bằng chứng.

## Ngoài phạm vi MVP

- Chấm điểm câu trả lời sinh bởi LLM hoặc dùng LLM judge làm tiêu chí duy nhất.
- Tự sửa nhãn, tự sinh thêm dữ liệu hoặc ghi đè dataset nguồn.
- Đưa metric generation (faithfulness/answer relevance) vào chung với metric retrieval.

## Giao diện dự kiến

Tạo runner trong `src/evaluation/` nhận đường dẫn dataset, corpus/index, danh sách k và cấu hình retrieval qua CLI hoặc tham số hàm. Tên lệnh/module cuối cùng được chốt theo cấu trúc package khi triển khai; không thay đổi định dạng JSONL hiện có nếu không có migration.

## Kiểm thử

- Tính tay Hit@k, Recall@k và MRR cho kết quả xếp hạng giả lập, gồm nhiều nhãn liên quan và không có kết quả liên quan.
- Dataset rỗng, JSONL sai, trường thiếu, id câu hỏi trùng và chunk id không tồn tại phải báo lỗi có ngữ cảnh.
- Mock retriever để kiểm thử runner offline; không yêu cầu Gemini hoặc tải model embedding.
- Cùng dữ liệu/cấu hình cho kết quả metric giống nhau; thứ tự input không làm sai aggregation.

## Tiêu chí nghiệm thu

- Tất cả metric khớp ví dụ tính tay.
- Baseline có thể chạy lặp lại và cho kết quả cùng thứ tự/cấu hình.
- Báo rõ số lượng mẫu được tính; không biến lỗi thành điểm 0 hoặc bỏ qua im lặng.
- Dataset gốc không bị sửa; kết quả lưu riêng và đủ metadata để so sánh.
- README chỉ dẫn cách chạy sau khi runner được triển khai.

## Phụ thuộc và rủi ro

- Phụ thuộc chunk id ổn định giữa corpus và index. Nếu corpus/index thay đổi, cần phát hiện stale/missing id.
- Dataset hiện được sinh tự động; cần kiểm tra thủ công một mẫu trước khi tin vào kết luận chất lượng.
- Metric retrieval không chứng minh câu trả lời cuối cùng trung thực hoặc đúng.
