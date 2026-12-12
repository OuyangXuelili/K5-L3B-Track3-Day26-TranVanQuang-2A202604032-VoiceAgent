# Kiến trúc Bạn đồng hành Git

Trần Văn Quang · 2A202604032 · L3B · 12/12/2026.

## 1. System overview

Agent hỗ trợ người mới dùng Git kiểm tra repo trước khi nộp bài. Phạm vi gồm trạng thái file, diff, stage, commit, remote, đồng bộ, xung đột, bảo vệ khóa và bàn giao. Agent chỉ giải thích; không chạy lệnh, không biết hạn nộp hoặc quy định riêng của từng môn.

```mermaid
flowchart LR
    A[Micro hoặc âm thanh kiểm thử] --> B[WebSocket PCM input / mono 16 kHz]
    B --> C[STT buffer / Google Web Speech]
    C <--> D[User aggregator: Silero VAD + SpeechTimeout]
    D --> E[LLM]
    E <--> K[search_knowledge / 20 mục FAQ]
    E --> T[Google TTS / PCM mono 24 kHz]
    T --> O[WebSocket PCM output]
    O --> S[Loa / client nhận âm thanh]
    O --> H[Assistant aggregator / lịch sử]
    D -.-> L[Transcript JSONL]
    H -.-> L
    O -.-> M[Latency observer]
    M -.-> L
```

Trong code, STT đứng trước user aggregator nhưng nhận ranh giới VAD truyền ngược để cắt đoạn âm thanh. Vì vậy đây vẫn là nhận dạng theo phát ngôn, không phải STT chạy liên tục trên mọi khoảng im lặng. RTVI truyền trạng thái và transcript tới trình duyệt. Mỗi kết nối có context, transcript và bộ xử lý riêng.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Google Web Speech qua SpeechRecognition, HTTPS | tiếng Việt `vi-VN`, timeout request 15 s, segment PCM 16 kHz | Giảm tải CPU/RAM so với Whisper; vẫn nghe sai thuật ngữ Git |
| LLM | OpenAI-compatible qua 9Router, ID `cx/gpt-6.1-sol` | temperature 0.1, max tokens 120 | Tận dụng endpoint đang có và function calling; đề nghị một câu khoảng 30 từ |
| TTS | Google Translate TTS qua gTTS, tiếng Việt `vi` | tốc độ chuẩn 1.0; PCM s16 mono 24 kHz | Phương án Edge có lượt đóng kết nối trước khi phát audio; gTTS chạy được trong cấu hình chốt |
| VAD / turn-taking | Silero + SpeechTimeout | stop 1.2 s, confidence 0.5, min volume 0.3, speech timeout 0.1 s, ngắt lời bật | Giảm chia nhỏ câu và kết thúc lượt sau transcript cuối |
| Knowledge base | 20 FAQ, nguồn Git/GitHub chính thức | top k 2, min score 0.22 | Đủ nội dung cho bài toán hẹp; không cần dịch vụ embedding |

Google STT nhận PCM được VAD phân đoạn, gọi recognizer trong thread rồi đưa `TranscriptionFrame` cuối vào pipeline. Turn timeout là 30 giây; VAD audio-idle timeout 5 giây tránh kết thúc quá sớm khi luồng âm thanh bị gián đoạn ngắn. Logger chạy INFO qua hàng đợi để giảm chặn vòng lặp. Tham số `ttfs_p99_latency=15` là ngân sách vận hành, chưa phải P99 đo được. Google Web Speech và gTTS là các dịch vụ thử nghiệm qua thư viện, không phải Google Cloud Speech API có SLA. Cần thay provider có hợp đồng rõ ràng khi triển khai thực tế.

Whisper local và Edge vẫn là tùy chọn so sánh. `STT_BEAM_SIZE`, `STT_NO_SPEECH_PROB`, `STT_INITIAL_PROMPT` chỉ áp dụng khi `STT_PROVIDER=whisper`; Google STT không dùng glossary này. Whisper tải model trong thread, dùng CPU int8, beam 1, nhiệt độ 0 và không nối ngữ cảnh giải mã giữa các đoạn.

Giọng đọc gTTS không cung cấp lựa chọn giọng neural như Edge. Cấu hình gTTS chỉ nhận `TTS_SPEED=1.0`; giá trị khác bị báo lỗi thay vì bị bỏ qua. Edge và các provider gốc của template vẫn có trong factory để thử lại khi cần.

## 3. Grounding và an toàn

Prompt yêu cầu gọi `search_knowledge` cho câu hỏi kiến thức, chỉ dùng thông tin được trả về, nói ngắn và không đọc bảng/Markdown. Nếu ý chính vẫn rõ sau lỗi STT nhẹ, agent tra tool trước; chỉ hỏi lại khi thiếu nội dung cốt lõi. Đây là hướng dẫn cho LLM, không phải bảo đảm toán học rằng LLM luôn tuân thủ.

Retriever chuẩn hóa chữ và dấu tiếng Việt, so khớp unigram/bigram có trọng số IDF. Heading và từ khóa có trọng số 1.0, nội dung trả lời 0.6. Dòng `> Từ khóa:` được đưa vào chỉ mục, không đưa vào nội dung tool trả về. Không có hit vượt ngưỡng thì `found=false`; agent phải nói chưa có thông tin và gợi ý hỏi về Git. Tài liệu nêu rõ agent không biết thời hạn môn học.

FAQ ban đầu chưa nhận được nhiều cách hỏi ngắn. Sau khi xem lỗi, bổ sung cách diễn đạt tương đương cho từng mục; riêng câu về giữ file env tiếp tục được bổ sung sau tuning F. Bộ 20 câu đã tham gia quá trình sửa, nên mức retrieval 100% là kết quả hồi quy trên tập đã biết, không chứng minh chất lượng với mọi câu hỏi mới.

Key chỉ đọc từ `.env`, không gửi xuống bảng demo. Log không ghi giá trị key; audio, video và transcript thô nằm trong vùng bị Git bỏ qua. Âm thanh gửi tới Google STT, câu hỏi gửi tới endpoint LLM, văn bản trả lời gửi tới dịch vụ TTS. Bài kiểm thử chỉ dùng nội dung Git công khai, không có thông tin khách hàng. Bảng demo chỉ bind localhost, chưa có xác thực để triển khai public.

## 4. Thí nghiệm tuning

Sáu cấu hình hoàn tất, mỗi cấu hình chạy **cùng năm âm thanh đầu vào** từ `eval/development.json`: trạng thái repo, diff cached, file env, SHA của HEAD và truy cập repo qua cửa sổ ẩn danh. Âm thanh được tạo một lần bằng Edge giọng `vi-VN-NamMinhNeural` rồi dùng lại qua WebRTC thật. Phần này dùng VAD và Smart Turn mặc định của thời điểm thử; cấu hình cuối đã chuyển sang SpeechTimeout như mục 2. STT, LLM và TTS đều chạy thật.

Latency trong bảng là từ mẫu âm thanh đầu vào cuối cùng đến mẫu PCM bot đầu tiên vượt ngưỡng biên độ tại client WebRTC. Chưa gồm độ trễ phần cứng loa. Mỗi cấu hình chỉ có năm lượt, chạy một lần theo thứ tự trên máy đang sử dụng; mạng và tải nền chưa được kiểm soát. Các thay đổi gồm nhiều yếu tố nên không tách được tác động riêng của từng tham số.

| Cấu hình | Thay đổi chính | Latency TB / p90 (s) | Lượt có số đo / 5 | Bot bị ngắt | Đúng / 5 |
| --- | --- | --- | --- | --- | --- |
| A | `base`, chưa glossary, VAD 0.6, Edge, max tokens 180 | 13.9087 / 19.9498 | 4 | 0 | 1 |
| B | `small` + glossary, VAD 0.6; tăng thời gian chờ STT | 27.4932 / 37.8326 | 4 | 0 | 4 |
| C | `base` + glossary, VAD 0.3, Edge | 18.8587 / 35.6591 | 5 | 0 | 2 |
| D | `small` + glossary, VAD 0.3, Edge | 25.2316 / 30.5235 | 5 | 0 | 3 |
| E | `small`, VAD 0.3, gTTS, prompt ngắn và max tokens 120; giải mã mặc định | 39.6134 / 74.9723 | 3 | 0 | 3 |
| F | `small`, beam 1, nhiệt độ 0, ngưỡng lọc 0.6, VAD 0.6, gTTS, prompt ngắn | 10.0455 / 16.4605 | 5 | 0 | 4 |

Lượt không trả lời vẫn nằm trong mẫu chất lượng nhưng không bị gán latency bằng 0. A có một lượt không có transcript, B có một lỗi TTS, E có hai lượt không có transcript. Vì vậy không so trực tiếp mean của các mẫu bị thiếu như thể tất cả đều trả lời. p90 dùng nearest rank; với năm lượt thì chính là giá trị lớn nhất.

“Đúng” được đối chiếu nội dung với FAQ bằng trợ lý, không có người chấm độc lập. Câu rõ ý nhưng bot hỏi xác nhận lại, từ chối sai hoặc không phát câu trả lời đều tính chưa đạt. “Bot bị ngắt” dựa trên cờ `interrupted` ở lượt trả lời; không dùng chỉ số này để khẳng định VAD chưa từng bỏ mất một phần âm tiết.

F tốt nhất trong nhóm A–F về cân bằng số lượt trả lời và latency. Tuy nhiên các lần đánh giá dài sau đó có lỗi nhận âm thanh WebRTC và quá tải CPU. Vì vậy chuyển sang Google STT và WebSocket PCM cho bản chạy, rồi đo thêm G và H; không gọi F là cấu hình chốt. Câu env vẫn có thể bị từ chối hoặc hỏi lại sai.

Có một lần thử trung gian Edge + prompt ngắn chưa hoàn tất năm câu: TTS không có audio ở câu đầu và WebRTC ngắt ở câu thứ hai (`8516b101`). Giữ log local và ghi nhận lỗi này; không đưa lần chạy dở vào sáu cấu hình hoàn tất. Lần probe đầu tiên vô tình chen vào lời chào cũng không dùng trong bảng.

Các session A–F lần lượt là `cdc8fee1`, `2c38cf21`, `61e8c51c`, `aa559056`, `c3588be6`, `97e924d5`. Mẫu số đo và nhãn đối chiếu được lưu tại [latency_samples.csv](docs/latency_samples.csv); transcript đầy đủ giữ local theo quy định.

### Thử thêm Google STT và WebSocket PCM

G và H dùng lại năm câu, cùng giọng Edge nam như A–F, nhưng đổi cơ chế truyền. G gửi PCM từ client; H phát lại PCM tại đầu vào transport trên server để tách vấn đề truyền âm thanh của client. H không đo đường micro/thu âm hoặc truyền âm thanh đầu vào qua mạng. Vì khác phương pháp, không xem mức giảm này là tác động riêng của provider hay VAD.

| Cấu hình | Thiết lập | Latency TB / p90 (s) | Có phản hồi / 5 | Đúng / 5 |
| --- | --- | --- | --- | --- |
| G | Google STT + gTTS, PCM client, VAD 0.6 / 0.7 / 0.6 | 21.3306 / 28.8372 | 4 | 4 |
| H | Google STT + gTTS, PCM phát tại server, VAD 1.2 / 0.5 / 0.3 | 9.1588 / 11.3285 | 5 | 3 |

Ba giá trị VAD trong bảng lần lượt là stop_secs, confidence, min_volume. Chọn cấu hình speech/VAD của H vì cả năm lượt có phản hồi và tải nhẹ hơn trên máy RAM 8 GB. Hai câu sai vẫn tính thất bại. Bản chạy sau H tăng audio-idle timeout từ 1 lên 5 giây và chuyển log sang hàng đợi INFO để giảm ngắt đoạn do máy chậm. Đây là thay đổi vận hành sau tuning, không coi H là phép đo trước/sau riêng cho hai sửa đổi đó. Bộ đánh giá 20 câu chạy riêng với cấu hình cuối.

Các phiên G: `63c66df7`, `4024464b`, `de37bea9`, `a7994115`, `732f6d4b`. Các phiên H: `7653c011`, `3ec389bf`, `e63a5111`, `45e5dfb7`, `720b8a7c`. Giữ mẫu số đo tại CSV; transcript thô chỉ giữ local.

## 5. Failure policy

| Tình huống | Hành vi hiện tại | Bằng chứng / giới hạn |
| --- | --- | --- |
| Ngoài tài liệu | Tool không tìm thấy thì từ chối, gợi ý hỏi về Git | Bốn câu ngoài phạm vi được đưa vào bộ đánh giá cuối |
| STT sai nhẹ | Tra theo ý chính nếu đủ rõ; thiếu ý thì hỏi lại | Câu env và SHA trong tuning cho thấy vẫn có thể hỏi lại/từ chối sai |
| Không nhận dạng được âm thanh | Gửi ErrorFrame yêu cầu nói lại | Google STT bắt UnknownValueError; lỗi được hiện trên UI, chưa có cơ chế tự tổng hợp câu nhắc bằng giọng nói |
| Người dùng chen ngang | VAD bắt đầu lượt mới, aggregator phát interruption, hủy câu đang phát | Demo thực tế và phân tích sự kiện trong báo cáo đánh giá |
| TTS đóng kết nối | Edge thử lại trước khi phát byte đầu; lỗi được chuyển thành ErrorFrame | Có lỗi thật ở cấu hình B và lần chạy dở; cấu hình chốt dùng gTTS |
| Provider 401/429/timeout | Hiện lỗi qua pipeline; người dùng kiểm tra key/quota rồi kết nối lại | Chưa chủ động gây 401/429 trên provider thật; unit test kiểm thông báo lỗi không lộ chi tiết |
| Im lặng | Tiếp tục chờ, không tự đoán câu hỏi | Chưa làm nhắc nhở hoặc kết thúc hội thoại tự động; đây là bonus D, không được chọn |

## 6. Reproducibility và bonus C

Máy đo: Windows 11, Intel Core i7-1165G7 (4 nhân / 8 luồng), RAM khoảng 8 GB, chạy CPU; không dùng GPU. Python 3.13.14, Pipecat 1.18.0, Faster Whisper 1.2.1, CTranslate2 4.9.2, PyAV 16.1.0, Edge TTS 7.4.2, gTTS 2.5.4, SpeechRecognition 3.18.0. PyAV được hạ từ 19.1.0 xuống 16.1.0 sau lỗi tương thích decoder; các lần A–F dùng môi trường trước thay đổi này. Phiên bản chi tiết nằm trong `docs/runtime-versions.txt`. Internet dùng kết nối của máy local, chưa đo riêng băng thông hoặc RTT.

Cài `pip install -e ".[dev,local]"`, sao chép `.env.example` thành `.env`, điền endpoint/key LLM rồi chạy `voice-agent run`. Các lệnh kiểm tra và chạy lại có trong README. CI cài cả extra `local`; test STT dùng model giả nên không tải trọng số trên CI.

Bonus chọn **C — đo latency tự động**: `LatencyObserver` ghi `latency_s` trong JSONL; `voice-agent latency` tính count, mean, p90. Observer lấy thời điểm `VADUserStoppedSpeakingFrame` trừ cửa sổ im lặng để ước lượng cuối giọng nói, tới `BotStartedSpeakingFrame` tại output transport. Không lấy cuối lượt LLM vì như vậy sẽ bỏ sót thời gian chờ STT. Metric này chưa gồm jitter và phần cứng của trình duyệt; client benchmark là phép đo thứ hai để đối chiếu. Một lượt quá chậm ở E mất ranh giới observer nhưng vẫn có số đo client, vì vậy hai mẫu có thể không cùng số lượng.

Test kiểm tra lời chào không sinh latency, cộng đúng cửa sổ VAD, không ghi lặp bot start, lượt người dùng mới không bị gắn với ranh giới cũ và p90 nearest rank. Số liệu trước/sau tối ưu cùng chênh lệch giữa hai phép đo được trình bày trong báo cáo đánh giá.
