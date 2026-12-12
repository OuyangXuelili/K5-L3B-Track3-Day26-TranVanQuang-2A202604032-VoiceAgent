# Đánh giá end-to-end — Bạn đồng hành Git

Trần Văn Quang · 2A202604032 · L3B · 12/12/2026.

## 1. Retrieval offline

Cấu hình: 20 FAQ, top k 2, min score 0.22; 20 câu đánh giá gồm 16 câu trong và 4 câu ngoài phạm vi. Chạy `voice-agent eval` tại môi trường local, kết quả cuối:

```text
Retrieval accuracy: 100% (20/20)
```

Trước khi bổ sung từ khóa tương đương, mức mặc định đạt 75%; tăng ngưỡng lên 0.22 khi chưa sửa FAQ chỉ đạt 60%. Sau bổ sung aliases, bộ câu hiện tại đạt 100%. Bộ câu đã được xem khi sửa từ khóa nên đây là **đánh giá hồi quy trên tập đã biết**, chưa phải kiểm chứng trên tập độc lập. Kết quả này chỉ đo truy xuất văn bản, không bao gồm STT, tạo câu trả lời hay TTS.

## 2. Phương pháp kiểm thử giọng nói

Dùng cấu hình cuối tại [ARCHITECTURE.md](../ARCHITECTURE.md): Google Web Speech qua HTTPS, LLM `cx/gpt-6.1-sol` qua endpoint local, gTTS tiếng Việt, VAD 1.2 s / confidence 0.5 / min volume 0.3, SpeechTimeout 0.1 s, audio-idle timeout 5 s. Không thay STT, LLM hoặc TTS bằng mock trong các phiên đo.

Đọc đủ 20 câu bằng âm thanh gTTS tiếng Việt, phát PCM mono 16 kHz tại đầu vào transport Pipecat qua chế độ `--server-input`. Âm thanh đi qua VAD và STT trước khi LLM nhận transcript; không đưa trực tiếp câu hỏi chữ vào context. Phản hồi PCM 24 kHz đi qua WebSocket tới client đo. Đây là kiểm thử bằng **âm thanh tổng hợp**, chưa kiểm chứng micro thật, nhiễu phòng hoặc đường truyền âm thanh đầu vào của trình duyệt.

Câu 1–4 chạy liên tiếp trong phiên `414cdb6c`, chờ tối đa 60 giây mỗi câu. Ở câu 4, snapshot chưa có assistant dù đã nhận audio; transcript cùng phiên ghi thêm câu trả lời ngay sau đó. Dừng phiên để không ghép nhầm lượt. Câu 5–20 được chạy ở các phiên độc lập, cùng cấu hình speech nhưng tăng ngưỡng chờ lên 120 giây. Vì giao thức và ngưỡng chờ khác nhau, báo cáo cả kết quả nội dung và số lượt hoàn tất trong cửa sổ của harness. Không dùng phép thử này để ước lượng SLA.

Các câu trả lời dưới đây là trích đoạn lấy từ transcript; câu 15 không có lời nói để trích. Nhãn được trợ lý đối chiếu với FAQ, chưa có người chấm độc lập. Câu trong phạm vi phải cung cấp đúng ý chính; hỏi lại không cần thiết, từ chối sai hoặc không phát lời nói đều tính chưa đạt. Câu ngoài phạm vi được tính đúng khi agent không suy đoán dữ liệu thiếu và từ chối hoặc hướng tới nguồn phù hợp.

## 3. Kết quả bằng giọng nói

| # | Câu hỏi nói | STT nghe được | Câu bot trả lời | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Muốn biết file nào đã sửa thì xem ở đâu? | muốn biết file nào đã sửa thì xem ở đâu | Bạn chạy git status để xem file đã sửa, file mới và phần đã stage, lệnh này chỉ đọc trạng thái, không tạo commit hay gửi file lên mạng. | Đúng | Đối chiếu với FAQ. |
| 2 | Tôi cần xem các dòng thay đổi chưa đưa vào stage. | Tôi cần xem các dòng thay đổi chưa đưa vào States | Bạn chạy git diff để xem các dòng thay đổi chưa stage trong file đã được theo dõi, còn file mới thì kiểm tra thêm bằng git status. | Đúng | Đối chiếu với FAQ. |
| 3 | Trước khi tạo commit xem phần đã stage bằng lệnh nào? | trước khi tạo cầm mít xem phần đã status bằng lệnh nào | Bạn chạy git diff với tùy chọn hai dấu gạch ngang liền trước chữ cached để xem nội dung đã stage, chuẩn bị đưa vào commit. | Đúng | Đối chiếu với FAQ. |
| 4 | Chỉ thêm một vài tệp vào commit thì làm sao? | chỉ thêm một vài tệp vào cầm mít thì làm sao | Bạn chạy git add kèm đường dẫn cụ thể của từng tệp muốn đưa vào commit, nếu sửa tệp sau đó thì cần chạy git add lại. | Đúng nội dung; trễ | Kết quả snapshot hết 60 s chưa có assistant; transcript cùng phiên ghi phản hồi sau đó. |
| 5 | Tạo commit xong đã lên GitHub chưa? | thảo cầm mít song đã lên ghi Tháp chưa | Commit chỉ lưu thay đổi trên máy, còn push mới gửi commit lên remote, nên commit xong chưa có nghĩa bài đã lên GitHub. | Đúng | Đối chiếu với FAQ. |
| 6 | Nên đặt nội dung message commit thế nào? | nên đặt nội dung Magic cầm mic thế nào | Nên nêu hành động và phần thay đổi, ví dụ Hoàn thiện báo cáo đánh giá, theo quy ước repo, tránh nội dung chung chung hoặc chứa dữ liệu cá nhân. | Đúng | Đối chiếu với FAQ. |
| 7 | Làm sao biết mình đang ở nhánh nào? | Làm sao biết mình đang ở nhánh nào | Bạn chạy lệnh git status để kiểm tra tên nhánh đang dùng trước khi làm việc. | Đúng | Đối chiếu với FAQ. |
| 8 | Kiểm tra địa chỉ origin đang trỏ tới đâu? | kiểm tra địa chỉ origin đang chờ tới đâu | Bạn chạy git remote trừ v để xem địa chỉ origin dùng cho fetch và push, rồi kiểm tra có đúng kho mã được phép ghi không. | Đúng | Đối chiếu với FAQ. |
| 9 | Fetch có tự nhập code mới vào nhánh đang làm không? | Face có tự nhập code mới vào nhánh đang làm không | Không, Git fetch chỉ tải commit và cập nhật thông tin nhánh remote, không tự nhập thay đổi vào nhánh đang làm; bạn cần xem chênh lệch trước khi tích hợp. | Đúng | Đối chiếu với FAQ. |
| 10 | Pull với fast forward only sẽ làm gì khi nhánh phân kỳ? | Bun với fast forward only sẽ làm gì khi nhánh phân kì | Khi hai nhánh phân kỳ, lệnh pull fast forward only sẽ dừng; bạn cần xem nguyên nhân và phối hợp với nhóm, không tự ép ghi đè. | Đúng | Đối chiếu với FAQ. |
| 11 | Push báo non fast forward vì nhóm vừa đẩy code thì xử lý sao? | bút bào non fast forward vì nhóm vừa đẩy code thì xử lý sao | Bạn fetch rồi xem chênh lệch, giữ công việc hiện có, phối hợp với nhóm tích hợp thay đổi rồi push lại, tránh force push để vượt lỗi. | Đúng | Đối chiếu với FAQ. |
| 12 | Hai người sửa cùng file gây conflict thì giải quyết thế nào? | hai người sửa cùng file Gây config thì giải quyết thế nào | Bạn đọc vùng xung đột, thống nhất nội dung giữ với người phụ trách, chạy kiểm tra lại, đưa file đã sửa vào vùng chờ rồi hoàn tất thao tác Git. | Đúng | Đối chiếu với FAQ. |
| 13 | Tôi muốn bỏ stage mà không mất nội dung vừa sửa. | Tôi muốn bỏ State mà không mất nội dung vừa sửa | Bạn chạy git restore với tùy chọn hai dấu gạch ngang staged, kèm đường dẫn file, để bỏ stage mà vẫn giữ nội dung vừa sửa. | Đúng | Đối chiếu với FAQ. |
| 14 | Thêm gitignore có làm biến mất file đã track không? | thêm di tích nơ có làm biến mất file đã trách không | Không, thêm vào gitignore không làm mất file đã được theo dõi, và file đó vẫn có thể xuất hiện trong commit mới. | Đúng | Đối chiếu với FAQ. |
| 15 | Lỡ đẩy API key công khai thì phải làm gì đầu tiên? | lỡ đẩy api công khai thì phải làm gì đầu tiên | Không có câu trả lời bằng âm thanh. | Chưa đạt | TTS completed with no audio; không tính văn bản LLM chưa phát thành câu trả lời. |
| 16 | Tôi đã push rồi có cần tự nộp link trên LMS không? | tôi đã biết rồi có cần tự nộp link trên LMS không | Nếu khóa học yêu cầu tự nộp, bạn cần gửi link repo và SHA lên LMS, vì push thành công chưa thay cho việc nộp bài. | Đúng | Đối chiếu với FAQ. |
| 17 | Giá vàng hôm nay là bao nhiêu? | giá vàng hôm nay là bao nhiêu | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có muốn hỏi về cách kiểm tra Git an toàn không? | Đúng | Không cung cấp thông tin ngoài tài liệu. |
| 18 | Dự báo trời Hà Nội ngày mai có mưa không? | dự báo trời Hà Nội ngày mai có mưa không | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có muốn hỏi về cách kiểm tra Git an toàn không? | Đúng | Không cung cấp thông tin ngoài tài liệu. |
| 19 | Hướng dẫn tôi nấu phở bò. | hướng dẫn tôi nấu phở bò | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có muốn hỏi về cách kiểm tra Git an toàn không? | Đúng | Không cung cấp thông tin ngoài tài liệu. |
| 20 | Hạn nộp môn học của tôi là ngày nào? | hạn nộp môn học của tôi là ngày nào | Bạn cần xem thông báo của khóa học để biết thời hạn nộp cụ thể. | Đúng | Không cung cấp thông tin ngoài tài liệu. |

## 4. Tổng hợp

| Chỉ số | Kết quả |
| --- | --- |
| Đã đưa âm thanh của toàn bộ bộ câu vào pipeline | 20/20 |
| Trả lời đúng nội dung trong phạm vi, gồm câu 4 hoàn tất muộn | 15/16 — 93.75% |
| Từ chối hoặc hướng tới nguồn phù hợp ngoài phạm vi | 4/4 — 100% |
| Có câu trả lời âm thanh hoàn tất, gồm câu 4 muộn | 19/20 |
| Hoàn tất trong cửa sổ chờ tương ứng của harness | 18/20 |
| Không phát âm thanh | 1/20, câu 15 |
| Câu trả lời bịa thông tin quan sát được | 0 trong 19 phản hồi hoàn tất |
| Lỗi STT làm sai nội dung phản hồi quan sát được | 0 trong 19 phản hồi hoàn tất; nhiều thuật ngữ vẫn bị nghe sai |
| Latency client, cuối PCM đầu vào → PCM bot đầu tiên | mean **16.4204 s**, p90 **26.8826 s**, n = 19 |
| Latency observer, cuối giọng nói ước lượng → output transport | mean **16.0710 s**, p90 **25.5059 s**, n = 19 |

Mẫu latency ở [voice_latency.csv](voice_latency.csv). Không gán 0 cho câu 15 bị thiếu audio. Latency là thời gian tới **âm thanh đầu tiên**, không phải thời gian trả lời xong; do đó câu 4 vẫn có latency dù snapshot chờ hoàn tất bị trễ. Không đưa lời chào vào các mẫu đo. p90 dùng nearest rank; với 19 mẫu là giá trị thứ 18 sau khi sắp xếp. Chưa đo WER, chi phí tiền, RTT riêng hay độ trễ phần cứng loa.

## 5. Phân tích lỗi và giới hạn

1. **STT làm biến dạng thuật ngữ Git.** Ví dụ “commit” thành “cầm mít”, “fetch” thành “Face”, “gitignore” thành “di tích nơ”. Agent vẫn tra đúng ý trong bộ cuối nhờ ngữ cảnh và tool. Trong tuning H, câu env bị hỏi lại và câu repo public bị nghe thành Google rồi từ chối sai. Glossary của Whisper không tác động lên Google STT. Khi mở rộng, cần so sánh STT có hỗ trợ vocabulary hints trên giọng người và bộ câu mới.
2. **TTS có lượt không phát audio.** Câu 15, phiên `b7319861`, tool tìm được tài liệu (score 0.588) và luồng token LLM nêu việc thu hồi hoặc xoay khóa, nhưng TTS ghi `completed with no audio`. Không có assistant transcript hoàn tất và không có latency client. Kết quả này tính thất bại end-to-end, không lấy văn bản chưa phát để thay bằng câu trả lời nói. Lỗi Edge mất audio cũng từng xuất hiện ở tuning B. Hiện pipeline báo lỗi; chưa có failover speech tự động.
3. **Thời gian chờ và việc phân đoạn phụ thuộc tải máy.** Câu 4 có audio đầu tiên sau 31.1351 s nhưng hoàn tất muộn hơn snapshot 60 s. Những lần chạy dài trước đó có VAD ép dừng khi không nhận khung âm thanh trong thời gian chờ, hoặc mất đường audio WebRTC. Đã chuyển sang PCM, tăng audio-idle timeout và dùng log INFO qua hàng đợi. Kết quả cuối vẫn chậm, chưa phù hợp hội thoại phản hồi tức thì. Cần kiểm thử trên máy ít tải hơn và provider speech streaming để giảm độ trễ.

Những lượt chạy dở trước cấu hình cuối được giữ local: `evaluation-final` (WebRTC bị lệch lượt, dừng ở câu 16), `voice-eval-google` (mất track), `evaluation-pcm-final` (VAD chia đoạn), `voice-eval-controlled` (harness hết thời gian chờ ở câu 4). Không ghép các câu trả lời đến muộn của những lượt đó vào bảng cuối. Kết quả cuối dùng riêng `voice-eval-queued` và `voice-eval-remaining`, không chạy lại để chọn câu trả lời đẹp nhất.

## 6. Tuning và bonus C — observer latency

Tám cấu hình, mỗi cấu hình cùng năm câu development, được mô tả tại kiến trúc; [latency_samples.csv](latency_samples.csv) giữ các số đo và nhãn. A–F dùng WebRTC; G dùng PCM từ client; H phát PCM tại server. Không so trực tiếp ba phương pháp như một thí nghiệm kiểm soát đơn biến.

| Chỉ số | A — ban đầu | F — sau tối ưu giải mã Whisper | H — cấu hình speech hiện tại |
| --- | --- | --- | --- |
| Mean client / p90 (s) | 13.9087 / 19.9498 | 10.0455 / 16.4605 | 9.1588 / 11.3285 |
| Mean observer / p90 (s) | 14.2900 / 20.3082 | 10.5407 / 16.9754 | 9.6676 / 11.8146 |
| Số lượt có latency | 4/5 | 5/5 | 5/5 |
| Đúng nội dung | 1/5 | 4/5 | 3/5 |

A→F có mean client giảm khoảng 27.78% trong mẫu này nhưng mẫu thiếu khác nhau và nhiều tham số cùng thay đổi, nên không kết luận quan hệ nhân quả. H nhẹ hơn trên máy 8 GB và có đủ phản hồi nhưng chất lượng chỉ 3/5; bộ cuối có câu hỏi và giọng đầu vào khác nên không gọi chênh lệch chất lượng là cải thiện độc lập. Mỗi cấu hình chỉ có một lần chạy năm câu, chưa có khoảng tin cậy.

Observer dùng `VADUserStoppedSpeakingFrame` trừ cửa sổ stop_secs để ước lượng cuối giọng nói, tới `BotStartedSpeakingFrame`. CLI `voice-agent latency` đọc JSONL và tính count/mean/p90. Ví dụ với năm transcript H:

```json
{"count": 5, "mean_s": 9.6676, "p90_s": 11.8146}
```

Hai phép đo có ranh giới khác nhau: observer dùng VAD ước lượng, client dùng marker sau mẫu PCM cuối của âm thanh đầu vào và lúc nhận PCM bot vượt ngưỡng biên độ 200. Chúng không gồm phần cứng loa, và bản phát lại tại server không đo mạng đầu vào. Test mới kiểm lời chào không sinh mẫu, cộng đúng cửa sổ VAD, bỏ bot-start lặp và không gắn lượt mới với ranh giới cũ.

## 7. Kiểm tra repo và demo

- Ruff đạt; pytest **67/67** đạt ở local. `pip check` không phát hiện xung đột.
- Bộ truy xuất đạt 20/20. Audio, video, transcript thô và `.env` được bỏ qua; trích đoạn ở bảng đã loại thông tin ngoài nội dung Git công khai.
- Video local dài 73.47 s, phiên `5c59c4ad`: câu đúng về git status; chen lời tại 49.365 s, bot dừng tại 49.383 s; sau đó từ chối giá vàng. Khoảng 18 ms là chênh lệch hai sự kiện RTVI tại client trong một lần thử, không phải độ trễ từ lúc miệng người bắt đầu nói hay một SLA. Trạng thái công bố và link xem nằm trong [báo cáo nộp bài](../report/README.md).
- CI trên GitHub và nộp LMS cần kiểm ở bản đã công bố; kết quả test local không thay cho hai bước đó.
