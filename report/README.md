# Báo cáo nộp bài — Bạn đồng hành Git

## Người nộp

- Họ tên: **Trần Văn Quang**.
- MSSV: **2A202604032**.
- Lớp: **L3B**.
- Hình thức: bài cá nhân.
- Repo: https://github.com/OuyangXuelili/K5-L3B-Track3-Day26-TranVanQuang-2A202604032-VoiceAgent
- Domain: **Git an toàn trước khi nộp bài**.

## Sản phẩm

Agent tiếng Việt chạy trên trình duyệt bằng Pipecat. Người dùng hỏi về kiểm tra thay đổi, stage, commit, push, bảo vệ khóa và bàn giao repo. Agent tra 20 mục FAQ từ tài liệu Git/GitHub trước khi trả lời; câu ngoài tài liệu được từ chối. Agent chỉ hướng dẫn, không tự thực thi lệnh Git.

- [Kiến trúc và 8 cấu hình tuning](../ARCHITECTURE.md).
- [Đánh giá truy xuất, giọng nói và lỗi](../docs/EVALUATION.md).
- [20 mục tài liệu](../knowledge/faq.md).
- [20 câu đánh giá, gồm 4 câu ngoài phạm vi](../eval/questions.json).
- [Mẫu latency đã đo](../docs/latency_samples.csv).

Bonus chọn **C — tự động đo latency**: observer Pipecat ghi ranh giới cuối giọng nói và đầu phản hồi vào JSONL; CLI tính trung bình và p90. Có test cho cách tính và ngăn gắn nhầm ranh giới giữa hai lượt nói.

## Video demo

Video local dài **73.47 giây**, có hình giao diện và âm thanh phiên thật `5c59c4ad`. Âm thanh đầu vào tổng hợp; STT, LLM và TTS đều chạy thật.

| Mốc video | Tình huống | Kết quả quan sát |
| --- | --- | --- |
| 0–27 s | Hỏi cách xem file đã sửa | Bot hướng dẫn dùng git status, đúng FAQ. |
| 27–50 s | Hỏi tiếp rồi chen lời lúc bot đang nói | Bot bắt đầu nói ở 47.885 s; có giọng mới ở 49.365 s và interruption/dừng bot ở 49.383 s. |
| 50–73 s | Hỏi giá vàng | STT nhận đúng, bot nói chưa có thông tin và gợi ý hỏi về Git. |

Video: https://drive.google.com/file/d/1a4S599LA2fy0TcPVLD4HMT1OgVZAXkTJ/view

Quyền xem: **Bất kỳ ai có đường liên kết — Người xem**. Video được giữ ngoài Git.

## Kiểm tra

- Ruff: đạt.
- Pytest local: **67 test đạt**.
- Kiểm thử giọng nói: 20 câu đã chạy, 19 có âm thanh; 15/16 câu trong phạm vi đúng nội dung và 4/4 câu ngoài phạm vi được xử lý phù hợp. Một lượt TTS mất audio, một snapshot chờ phản hồi bị trễ.
- Retrieval offline: **100% (20/20)**, kiểm tra hồi quy trên bộ câu đã dùng để cải tiến từ khóa.
- GitHub Actions: workflow `quality` tự chạy Ruff, pytest và retrieval trên mỗi lần push; kết quả theo đúng commit xem tại tab Actions.
- Khóa trong `.env`; audio, video và transcript thô được Git bỏ qua.

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| OpenAI Codex | Hỗ trợ biên soạn FAQ và câu hỏi, xây dựng các adapter âm thanh, observer, test, script thí nghiệm và tài liệu; đối chiếu nội dung câu trả lời với FAQ. |
| Mô hình `cx/gpt-6.1-sol` qua 9Router | Mô hình hội thoại thực tế trong pipeline, gọi tool tìm tài liệu rồi tạo câu trả lời tiếng Việt. |

Âm thanh đầu vào kiểm thử được tổng hợp bằng Edge/gTTS; STT, LLM và TTS phản hồi đều chạy thật. Nhãn đánh giá được đối chiếu bằng trợ lý, chưa có người chấm độc lập. Số đo và trích đoạn lấy từ các phiên thực thi.

Mỗi cá nhân nộp link repo trên LMS; commit hoặc push không thay bước nộp LMS.
