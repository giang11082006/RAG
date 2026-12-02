# Tính năng: Conversation Memory

## Mục tiêu

Cho phép người học đặt câu hỏi nối tiếp như “ý thứ hai là gì?” mà không phải lặp lại toàn bộ ngữ cảnh, nhưng vẫn giữ câu trả lời grounded trong tài liệu đã nạp.

## Hiện trạng

Ứng dụng hiện hỏi đáp một lượt trong vòng lặp CLI; mỗi câu hỏi được truy xuất riêng. Không có lịch sử hoặc trạng thái hội thoại được lưu.

## Mặc định và phạm vi MVP

- Memory chỉ có hiệu lực trong một tiến trình chat/session hiện tại; xóa khi thoát. Không lưu hội thoại bền vững.
- Giữ lịch sử gần nhất trong một cửa sổ giới hạn; không nối toàn bộ lịch sử vô hạn vào prompt.
- Dùng lịch sử để viết lại câu hỏi tiếp nối thành truy vấn độc lập. Sau đó vẫn truy xuất FAISS và trả lời dựa trên tài liệu.
- Tách rõ nội dung lịch sử với nội dung tài liệu; lịch sử không được xem là bằng chứng cho sự thật về kiến thức.
- Bổ sung lệnh reset để xóa trạng thái của session hiện tại.

## Ngoài phạm vi

- Lưu hội thoại qua lần chạy, đa thiết bị hoặc đồng bộ cloud.
- Tạo hồ sơ người dùng, lưu thông tin nhạy cảm hoặc suy luận thuộc tính cá nhân.
- Dùng memory dài hạn thay cho retrieval trên tài liệu.

## Kiểm thử

- Câu hỏi tiếp nối có tham chiếu (“còn ví dụ thứ hai?”) được chuyển thành truy vấn phù hợp với lịch sử.
- Câu hỏi độc lập không bị ảnh hưởng bởi câu trả lời cũ.
- Lệnh reset loại bỏ lịch sử; session mới không nhận nội dung session trước.
- Lịch sử dài được giới hạn theo chính sách đã chọn.
- Khi lịch sử mâu thuẫn với tài liệu, câu trả lời kiến thức ưu tiên bằng chứng tài liệu hoặc nói rõ không đủ bằng chứng.
- Unit test dùng retriever/LLM giả lập; không yêu cầu dịch vụ ngoài.

## Tiêu chí nghiệm thu

- Hỗ trợ hội thoại nhiều lượt trong cùng tiến trình mà không thay đổi ngữ nghĩa câu hỏi độc lập.
- Trạng thái chỉ tồn tại trong phạm vi đã công bố và được xóa khi reset/thoát.
- Bằng chứng và trích dẫn vẫn đến từ tài liệu; memory không tạo nguồn giả.
- Giới hạn lịch sử rõ ràng, lỗi được hiển thị và test được tự động hóa.

## Quyết định cần giữ khi mở rộng

Nếu cần lưu bền vững, trước khi triển khai phải xác định mục đích, nơi lưu, mã hóa/quyền truy cập, thời hạn retention, cách xóa và cách tách dữ liệu giữa người dùng. Không bật lưu bền vững theo mặc định.
