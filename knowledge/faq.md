# Git an toàn trước khi nộp bài

Phạm vi: giải thích cách kiểm tra và bàn giao một repo Git. Trợ lý chỉ hướng dẫn,
không tự thực hiện lệnh, không biết quy định riêng hay thời hạn của từng khóa học.
Biên soạn: Trần Văn Quang, 2A202604032, L3B. Cập nhật ngày 12/12/2026.

Nguồn chính thức: https://git-scm.com/docs/git-status,
https://git-scm.com/docs/git-diff, https://git-scm.com/docs/git-add,
https://git-scm.com/docs/git-commit, https://git-scm.com/docs/git-push,
https://git-scm.com/docs/git-fetch, https://git-scm.com/docs/git-pull,
https://git-scm.com/docs/gitignore, https://git-scm.com/docs/git-restore,
https://git-scm.com/docs/git-log và https://docs.github.com/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository.

## Xem trạng thái repo và file đã thay đổi bằng git status
> Từ khóa: File nào đã sửa; liệt kê tệp thay đổi; trạng thái working tree; xem danh sách file sửa đổi.
Chạy git status để xem nhánh hiện tại, file đã sửa, file mới chưa được theo dõi và phần đã stage. Lệnh này chỉ đọc trạng thái, không tự tạo commit hay gửi file lên mạng.

## Xem nội dung thay đổi chưa stage bằng git diff
> Từ khóa: Xem dòng thay đổi chưa stage; so sánh nội dung đang sửa với index.
Chạy git diff để xem các dòng thay đổi trong file đã được theo dõi nhưng chưa stage. File mới chưa được theo dõi thường không xuất hiện trong bản diff này; hãy kiểm tra thêm git status.

## Kiểm tra phần đã stage bằng git diff cached trước commit
> Từ khóa: Diff staged; xem nội dung chuẩn bị commit; kiểm phần đã thêm vào index.
Chạy git diff --cached để xem chính nội dung chuẩn bị đưa vào commit. Chạy git diff --cached --name-only nếu chỉ cần danh sách tên file đã stage.

## Stage chọn từng file bằng git add
> Từ khóa: Thêm một vài tệp vào commit; chỉ chọn file cần nộp; thêm file riêng lẻ vào stage.
Chạy git add với đường dẫn cụ thể của những file cần đưa vào commit. Stage tạo một bản chụp nội dung tại thời điểm thêm; nếu sửa file tiếp, cần git add lại để cập nhật phần đã stage.

## Commit khác push như thế nào
> Từ khóa: Tạo commit xong đã lên GitHub chưa; commit trên máy; gửi lên remote bằng push.
Commit lưu một mốc thay đổi vào lịch sử Git trên máy. Push gửi các commit lên remote; tạo commit không đồng nghĩa bài đã xuất hiện trên GitHub.

## Viết commit message ngắn và rõ
> Từ khóa: Đặt nội dung message commit; viết thông điệp commit; tên commit nên ghi gì.
Message nên nêu hành động và phần thay đổi, ví dụ Hoàn thiện báo cáo đánh giá. Dùng ngôn ngữ và quy ước của repo; tránh message chung chung và không đưa khóa hoặc dữ liệu cá nhân vào message.

## Xác định nhánh hiện tại trước khi làm việc
> Từ khóa: Đang ở nhánh nào; tên branch hiện tại; nhánh đang dùng.
Chạy git branch --show-current hoặc git status để kiểm tra nhánh đang dùng. Nếu kết quả tên nhánh trống, có thể đang ở detached HEAD; cần kiểm tra lại trước khi commit hoặc push.

## Kiểm tra remote và địa chỉ origin
> Từ khóa: Origin trỏ tới đâu; địa chỉ kho từ xa; URL remote fetch push.
Chạy git remote -v để xem tên và địa chỉ remote cho fetch và push. Xác nhận origin trỏ tới đúng repo được phép ghi, đặc biệt khi làm trên fork hoặc repo nhóm.

## Fetch cập nhật thông tin remote
> Từ khóa: Fetch có tự nhập code mới không; tải lịch sử remote; cập nhật nhánh theo dõi.
Git fetch tải commit và cập nhật thông tin nhánh remote về máy, không tự nhập thay đổi vào nhánh làm việc hiện tại. Sau fetch vẫn cần xem chênh lệch trước khi tích hợp.

## Pull fast forward only để cập nhật an toàn
> Từ khóa: Pull fast forward only; pull khi lịch sử phân kỳ; cập nhật không tạo merge commit.
Git pull --ff-only chỉ cập nhật khi có thể tiến thẳng tới lịch sử mới. Nếu hai nhánh đã phân kỳ, lệnh dừng; cần xem nguyên nhân và phối hợp với nhóm, không tự ép ghi đè.

## Push bị từ chối vì remote có commit mới
> Từ khóa: Push báo non fast forward; nhóm vừa đẩy code; remote đi trước local; bị từ chối push.
Lỗi non-fast-forward thường nghĩa là remote có thay đổi mà nhánh local chưa tích hợp. Fetch và xem chênh lệch trước; giữ công việc đang có, phối hợp tích hợp rồi push lại, tránh force push để vượt lỗi.

## Xử lý merge conflict khi hai người sửa cùng file
> Từ khóa: Hai người sửa cùng file; xung đột khi gộp nhánh; dấu conflict.
Khi conflict, đọc các vùng đánh dấu và quyết định nội dung cần giữ với người phụ trách. Chạy kiểm tra lại, stage file đã giải quyết và hoàn tất thao tác Git; với log hash chain, không tự nối hai nhánh bằng cách gộp dòng.

## Bỏ stage một file mà vẫn giữ nội dung đã sửa
> Từ khóa: Bỏ stage nhưng giữ thay đổi; unstage; đưa file khỏi index không xóa nội dung.
Chạy git restore --staged kèm đường dẫn file để bỏ file khỏi phần chuẩn bị commit. Nội dung đang sửa trong working tree vẫn được giữ; không thêm tùy chọn khôi phục working tree nếu muốn giữ thay đổi.

## Gitignore có bỏ theo dõi file đã commit không
> Từ khóa: Gitignore với file đã track; file đã theo dõi vẫn bị commit.
Gitignore giúp Git bỏ qua file chưa được theo dõi. File đã track vẫn có thể xuất hiện trong commit mới dù được thêm vào gitignore; cần xử lý trạng thái theo dõi riêng sau khi kiểm tra ảnh hưởng.

## Vì sao không commit env và API key
> Từ khóa: Không commit env; API key trong biến môi trường; mẫu env example không chứa token; giữ file env trên máy local; lý do giữ cấu hình môi trường ở local.
File env có thể chứa API key, token hoặc cấu hình riêng; nên giữ local và đưa mẫu không có khóa vào env example. Kiểm tra danh sách và nội dung đã stage trước commit, không chỉ dựa vào gitignore.

## Xử lý khóa bí mật lỡ push lên GitHub
> Từ khóa: Lỡ đẩy API key công khai; khóa bị lộ; xoay thu hồi token trước; bí mật đã lên remote.
Thu hồi hoặc xoay khóa tại nhà cung cấp trước, vì xóa ở commit mới không làm khóa cũ mất khỏi lịch sử. Sau đó phối hợp làm sạch lịch sử và kiểm tra nơi khác có dùng khóa; không tự force push repo nhóm khi chưa được thống nhất.

## Xem mã commit SHA và lịch sử bàn giao
> Từ khóa: Mã commit SHA; hash bàn giao; lịch sử commit; rev parse HEAD.
Git log --oneline hiển thị các commit gần đây với mã rút gọn và message. Git rev-parse HEAD trả SHA đầy đủ của commit hiện tại để ghi nhận chính xác bản bàn giao.

## Kiểm tra repo public và người khác xem được
> Từ khóa: Kiểm repo public; mở link ẩn danh; quyền xem không cần đăng nhập.
Mở link repo bằng cửa sổ ẩn danh để kiểm tra truy cập không cần đăng nhập. Chỉ nhìn thấy repo trong tài khoản của mình chưa chứng minh người khác được phép xem.

## Kiểm thử và CI trước khi nộp
> Từ khóa: Test và CI; kiểm tra trên commit đã push; Actions màu xanh.
Chạy các lệnh kiểm tra được dự án quy định, rồi xem CI trên đúng commit đã push. Test xanh là bằng chứng cho những kiểm tra đã chạy, không chứng minh mọi yêu cầu nội dung, video hoặc nộp LMS đều hoàn tất.

## Nộp link repo trên LMS và ghi đúng SHA
> Từ khóa: Push rồi có cần nộp link LMS; gửi link repo và SHA lên hệ thống nộp bài.
Nếu khóa học yêu cầu mỗi người tự nộp, từng thành viên phải gửi link repo và SHA của bản được chọn lên LMS. Push repo thành công chưa thay cho thao tác nộp; thời hạn cụ thể phải xem thông báo của khóa học.
