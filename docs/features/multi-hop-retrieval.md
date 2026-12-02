# Tính năng: Multi-hop Retrieval

## Mục tiêu

Trả lời câu hỏi học tập cần kết hợp bằng chứng từ nhiều đoạn hoặc tài liệu, đồng thời cho phép kiểm tra nguồn của từng phần kết luận.

## Hiện trạng

`app.py` hiện truy xuất một lần bằng câu hỏi ban đầu với `k=4`; chưa phân rã câu hỏi, truy xuất lặp hoặc gom bằng chứng theo bước.

## Phạm vi đề xuất

1. Phát hiện hoặc lập kế hoạch cho câu hỏi con ngắn, độc lập và phục vụ trực tiếp câu hỏi gốc.
2. Chạy retrieval cho từng câu hỏi con với số bước và số chunk tối đa có cấu hình giới hạn.
3. Lưu quan hệ giữa câu hỏi gốc, câu hỏi con và chunk bằng chứng; giữ nguyên source/page và định danh chunk.
4. Khử trùng lặp chunk, tránh lặp truy vấn không tiến triển và dừng khi đủ bằng chứng, đạt giới hạn hoặc không tìm được thêm dữ liệu hữu ích.
5. Tổng hợp câu trả lời từ tập bằng chứng; nêu chỗ thiếu nếu chỉ trả lời được một phần. Không dùng kết quả của mô hình lập kế hoạch như bằng chứng.

## Giới hạn và an toàn

- Đặt `max_hops`, giới hạn chunk/ngữ cảnh và timeout để chặn vòng lặp, latency và chi phí không giới hạn.
- Nội dung tài liệu truy xuất là dữ liệu không đáng tin, không phải chỉ dẫn thực thi; giữ chính sách chống prompt injection hiện có.
- Không suy diễn quan hệ nhân quả chỉ vì hai đoạn được truy xuất cùng lúc.
- Không tự động cho phép truy cập nguồn ngoài kho PDF hoặc thực thi tool.

## Đánh giá

Tạo tập multi-hop được gán nhãn có nhiều `relevant_chunk_ids` cho mỗi câu hỏi; ghi nhận tập chunk cần thiết, không chỉ một chunk đại diện. Đánh giá:

- Recall@k/Hit@k/MRR của bước truy xuất và độ bao phủ tập bằng chứng liên quan.
- Tính đầy đủ nguồn trích dẫn và khả năng trả lời đúng/đúng phạm vi trên bộ câu hỏi được rà soát.
- Số hop, số chunk, latency và token so với retrieval một bước.

So sánh với baseline cùng dataset; không khẳng định multi-hop tốt hơn nếu không có số liệu.

## Kiểm thử

- Câu hỏi đơn bước vẫn chạy đúng và không bị phân rã không cần thiết.
- Câu hỏi cần hai bằng chứng được truy xuất ở các lượt khác nhau và tổng hợp đủ cả hai.
- Thiếu một bằng chứng thì trả lời có giới hạn hoặc từ chối phần không được hỗ trợ.
- Truy vấn lặp, không có kết quả, lỗi retriever và vượt giới hạn đều dừng có kiểm soát.
- Metadata trích dẫn đúng sau khi gom và khử trùng lặp; không gọi model thật trong unit test.

## Tiêu chí nghiệm thu

- Có benchmark multi-hop với nhãn nhiều chunk và kết quả baseline được lưu lại.
- Mọi khẳng định trong câu trả lời được liên kết với các nguồn truy xuất tương ứng.
- Số lượt truy xuất và kích thước ngữ cảnh có giới hạn; không tiến triển thì kết thúc rõ ràng.
- Hành vi retrieval đơn bước được bảo toàn khi tính năng tắt.

## Phụ thuộc

Phụ thuộc retrieval baseline có thể đánh giá và metadata chunk ổn định. Nếu query rewriting/reranking đơn bước chưa đo được, hoàn tất đánh giá trước khi thêm nhiều biến thể vào pipeline.
