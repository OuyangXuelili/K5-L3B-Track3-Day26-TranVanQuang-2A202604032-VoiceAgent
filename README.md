# Bạn đồng hành Git — Day 26 Voice Agent

Trần Văn Quang · **2A202604032** · **L3B** · Bài cá nhân.

Trợ lý hỏi đáp bằng tiếng Việt cho người mới dùng Git trước khi nộp bài. Tài liệu gồm 20 mục về kiểm tra thay đổi, stage, commit, push, xử lý khóa bị lộ và bàn giao repo. Agent hướng dẫn bằng giọng nói, không thực thi lệnh Git và không biết thời hạn riêng của khóa học.

- [Kiến trúc và các cấu hình đã đo](ARCHITECTURE.md)
- [Đánh giá giọng nói và phân tích lỗi](docs/EVALUATION.md)
- [Báo cáo nộp bài, video và khai báo sử dụng công cụ](report/README.md)
- [Knowledge base](knowledge/faq.md) · [20 câu đánh giá](eval/questions.json)
- [Yêu cầu gốc](SUBMISSION.md) · [Rubric](RUBRIC.md) · [Quy định](RULES.md)

## 1. Cài đặt và chạy

Dùng Python 3.11–3.14; môi trường đã đo là Python 3.13.14 trên Windows. Không cần Docker.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev,local]"
Copy-Item .env.example .env
```

Điền `OPENAI_API_KEY` của endpoint LLM vào `.env`. Cấu hình mẫu dùng endpoint tương thích OpenAI của 9Router tại `http://127.0.0.1:20128/v1`, model `cx/gpt-6.1-sol`. Khởi động 9Router trước; nếu dùng endpoint khác, đổi đồng thời URL, model và key. Đây là key của endpoint LLM, không dùng nó gọi dịch vụ speech OpenAI.

Bản chạy dùng Google Web Speech để nhận dạng qua HTTPS và gTTS để đọc tiếng Việt (`vi`). Các tùy chọn Whisper local và Edge TTS được giữ trong factory để so sánh. Hai dịch vụ speech thử nghiệm không cần key riêng; âm thanh được gửi tới Google, văn bản được gửi tới TTS và endpoint LLM. Đây không phải Google Cloud Speech API có SLA hay quota cam kết. Dùng cho lab với dữ liệu Git công khai; khi triển khai thực tế nên chọn provider có tài khoản, điều khoản và giới hạn rõ ràng. Máy đo có RAM 8 GB; tùy chọn Whisper local phải tải trọng số ở lần đầu.

```powershell
.venv\Scripts\voice-agent.exe check --online
.venv\Scripts\voice-agent.exe run
```

Mở **http://localhost:7861**, bấm **Kết nối kiểm thử**, sau đó chọn **Dùng micro thật** và cho phép trình duyệt dùng micro. Có thể bấm đúp `RunVoiceAgent.cmd` sau khi cài và điền cấu hình. Bản bàn giao truyền PCM mono qua WebSocket tới pipeline Pipecat; VAD chia lượt, STT nhận dạng, LLM tra tài liệu, TTS trả PCM để trình duyệt phát. Phần WebRTC gốc còn chạy bằng `voice-agent run --transport webrtc --port 7860`, nhưng chưa ổn định ở môi trường kiểm thử này.

## 2. Kiểm tra bài

```powershell
.venv\Scripts\ruff.exe check .
.venv\Scripts\pytest.exe -q
.venv\Scripts\voice-agent.exe eval
.venv\Scripts\voice-agent.exe submission-check
.venv\Scripts\voice-agent.exe latency "logs/transcript-*.jsonl"
```

`eval` đo truy xuất văn bản; nó không đo việc nhận dạng hoặc phát âm. `submission-check` kiểm tra cấu trúc, không xác nhận quyền xem video, CI hay thao tác nộp LMS. Bộ câu hỏi đã được dùng để cải tiến từ khóa nên kết quả là kiểm tra hồi quy, không phải tập giữ kín độc lập.

## 3. Chạy lại kiểm thử giọng nói

Giữ agent ở cổng 7861 rồi chạy:

```powershell
.venv\Scripts\python.exe -X utf8 scripts/pcm_benchmark.py --server-input --isolated --output tuning-repeat
.venv\Scripts\python.exe -X utf8 scripts/pcm_benchmark.py --questions eval/questions.json --limit 20 --input-provider gtts --server-input --timeout 60 --output evaluation-repeat
```

Script tạo giọng đọc tiếng Việt làm đầu vào (mặc định Edge giọng nam; lệnh đánh giá phía trên dùng gTTS), phát PCM tại đầu vào transport phía server khi dùng `--server-input`, nhận phản hồi qua **WebSocket thật** và thu STT, câu trả lời cùng latency từ phiên Pipecat. Không có bước đưa trực tiếp câu hỏi chữ vào LLM; âm thanh phải qua VAD và STT. Bỏ cờ `--server-input` để đo thêm đường truyền PCM từ client. Không thay STT, LLM hay TTS bằng mock. Đây là phép thử với âm thanh tổng hợp; chưa đo phần thu micro hoặc đường truyền âm thanh đầu vào của trình duyệt và chưa đại diện cho mọi giọng người hay môi trường ồn. Transcript, audio đầu vào và kết quả thô nằm trong `logs/`, được Git bỏ qua.

Có thể chạy trực tiếp server của bảng demo bằng lệnh dưới; không chạy cùng lúc với `voice-agent run` trên cùng cổng:

```powershell
.venv\Scripts\python.exe -X utf8 scripts/demo_server.py
```

Mở **http://127.0.0.1:7861**, chọn **Kết nối kiểm thử**, chờ lời chào rồi chọn **Ghi demo 3 tình huống**. Nút **Dùng micro thật** kết nối micro trình duyệt vào cùng pipeline. Chỉ mở các server này trên localhost; bảng demo phục vụ kiểm thử local, chưa có xác thực để triển khai công khai.

## 4. Dữ liệu và phạm vi

FAQ biên soạn từ tài liệu Git/GitHub chính thức, nguồn đặt ở đầu `knowledge/faq.md`. Các dòng `> Từ khóa:` chỉ dùng truy xuất, không đưa vào câu trả lời của tool. Khi không có mục phù hợp, agent từ chối và gợi ý hỏi về Git. Ngưỡng tìm kiếm không bảo đảm hiểu mọi cách diễn đạt; các lỗi quan sát được giữ trong báo cáo đánh giá.

Không đưa `.env`, API key, bản ghi âm, video hay log thô lên Git. File `.env.example` chỉ chứa giá trị mẫu. Người nộp cần đưa link repo đúng tên lên LMS trước **23:59 ngày 12/12/2026, giờ Việt Nam**; push GitHub chưa thay cho nộp LMS.
