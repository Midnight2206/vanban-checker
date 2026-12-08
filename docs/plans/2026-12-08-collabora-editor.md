# Soạn thảo trong ứng dụng bằng Collabora — kế hoạch triển khai

Khánh đã chọn hướng C: Collabora Online CODE. Hướng A (sửa từng đoạn bằng python-docx) và hướng B (TipTap / ProseMirror) không được xây. Không so sánh lại ba hướng.

Mục này là kế hoạch của PR triển khai. Không merge khi Khánh chưa đồng ý.

## Việc làm

1. Compose thêm service `collabora`, image `collabora/code:26.04.6.2.1`. `aliasgroup1` trỏ backend (`http://backend:8000`). `ssl.enable=false`, `ssl.termination=true` để đứng sau proxy. Giao diện tiếng Việt (`lang=vi`, từ điển `vi_VN`). Giới hạn RAM 2 GB. Không xuất cổng 9980, 3000, 8000, 8080. Trình duyệt tải Collabora cùng origin qua proxy `edge` (`/browser`, `/hosting`, `/cool`) ở cổng 4100. API ở cổng 4101.

2. Thay converter LibreOffice đã tạm dừng (task 6–7 của kế hoạch PR #19) bằng Collabora `convert-to`: `.doc` → `.docx` (cho phép tải `.doc`) và `.docx` → PDF cho `pdf_check` của `POST /api/normalize`. Trần 15 MiB. Nối 2 giây, đọc 45 giây. Collabora tắt hoặc lỗi: `pdf_check` là `skipped` kèm cảnh báo, `docx_base64` vẫn có. `dry_run` và lúc không đặt `COLLABORA_URL` thì `pdf_check` vẫn `skipped` không cảnh báo. `/api/analyze` và `/api/fix` với file `.docx` giữ nguyên.

3. WOPI tối thiểu: CheckFileInfo, GetFile, PutFile. `access_token` ký HMAC, hết hạn sau 30 phút, gắn một file. File tạm trong thư mục riêng, xóa theo tuổi. Không gửi chữ ra dịch vụ bên ngoài.

4. Khung xem có nút «Sửa chữ», iframe Collabora, postMessage ẩn lệnh thừa (in, lưu thành, chia sẻ, xuất, chú thích, giới thiệu) và thêm nút «Phân tích lại» (lưu rồi `POST /api/analyze` trên file đã sửa). Nút «Tải bản sửa» tải `.docx`. Ba khung của PR #18 giữ nguyên.

5. Pytest mock Collabora. Job CI thường không kéo image. Job nặng `collabora-image` chỉ chạy khi bấm tay (`workflow_dispatch`).

## Không làm

- Không sửa `roles.py`. Không dùng nhãn Thông tư 183.
- Không đổi chữ bằng fixer. Collabora sửa khi người dùng gõ; fixer vẫn chỉ đổi định dạng.
- Không ghi nội dung văn bản vào log. Query có `access_token` bị xóa khỏi access log.

## Câu hỏi còn mở

TCVN3 → Unicode chưa làm. Chưa có bước chuyển mã trước khi mở Collabora hay trước khi phân tích. Khánh cần chọn có làm không, và làm ở đâu.

## Đã chốt

- Giới hạn CODE (khoảng 20 kết nối, 10 tài liệu, banner) là đủ. Giữ nguyên.
- Phiên soạn thảo 30 phút. Giữ nguyên.
- Collabora tắt thì vẫn nhận file `.doc` và báo «Chưa chuyển được file .doc.». Không từ chối tệp. File `.docx` vẫn phân tích và sửa thể thức.
- `WOPI_SECRET` là biến môi trường trên máy chủ, không ghi secret vào repo.

## Còn chờ

- Hostname HTTPS của máy thật, và URL nội bộ mà container Collabora dùng để gọi WOPI. `aliasgroup1` phải trùng URL đó.
- Mật khẩu admin Collabora trên máy thật. Không commit secret.
