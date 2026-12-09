# Văn bản Checker

Kiểm tra và sửa thể thức văn bản hành chính (`.doc`, `.docx`) theo Nghị định 30/2020/NĐ-CP và Thông tư 68/2023/TT-BQP. Soạn chữ trong ứng dụng bằng Collabora Online CODE chạy trên máy mình. Chữ không gửi ra dịch vụ bên ngoài.

## Chạy trên máy Khánh

Cổng host nằm trong 4100–4109. Không xuất 3000, 8000, 8080 hay 9980 (các cổng đó thuộc quanluong-app).

```bash
cp .env.example .env
docker compose up --build
```

- Giao diện: http://localhost:4100
- API: http://localhost:4101
- Collabora: cùng origin, đường dẫn `/browser`, `/hosting`, `/cool` trên cổng 4100. Không mở cổng 9980.

Đổi cổng thì sửa cùng lúc `FRONTEND_PORT`, `BACKEND_PORT`, `NEXT_PUBLIC_API_BASE`, `EDITOR_PUBLIC_ORIGIN`, `COLLABORA_SERVER_NAME` trong `.env`, rồi `docker compose up --build`. Mở đúng host ghi trong `EDITOR_PUBLIC_ORIGIN` (mặc định `http://localhost:4100`).

`WOPI_SECRET` và `COLLABORA_PASSWORD` mặc định `local-dev-only` chỉ để chạy máy riêng. Máy thật phải đổi cả hai.

Lần đầu Collabora có thể tải từ điển tiếng Việt (`vi_VN`) nên cần mạng.

## Collabora CODE

- Image: `collabora/code:26.04.6.2.1`. Bản nén trên Docker Hub khoảng 476 MB (linux/amd64). Image giải nén lớn hơn.
- RAM: Compose giới hạn container ở 2 GB, `shm` 512 MB. Máy nên còn trống hơn mức đó.
- CODE (bản cộng đồng) khoảng 20 kết nối đồng thời và 10 tài liệu. Có banner của Collabora; bản CODE không tắt banner.
- Cần `MKNOD` và seccomp không siết, vì tiến trình soạn chạy trong jail.

## Máy thật

Cần một reverse proxy (Nginx hoặc Caddy) với tên miền và HTTPS. Proxy đó:

- kết thúc TLS ở proxy và đặt `COLLABORA_SSL_TERMINATION=true` (Collabora vẫn chỉ nói HTTP ở cổng 9980 nội bộ). Máy Khánh để `false`: edge là HTTP, `true` khiến trang soạn gắn `wss://` và nginx trả 400 trước khi nâng cấp `/cool/ws`;
- chuyển `/` tới giao diện, `/api` có thể vẫn là cổng API hoặc cũng đi qua proxy;
- chuyển `/browser`, `/hosting`, `/cool` tới Collabora, kể cả WebSocket (`/cool/ws`), và giữ `Host` cùng `X-Forwarded-Proto: https`;
- không xuất 9980 ra internet.

Đặt `COLLABORA_SERVER_NAME` bằng host công khai, `EDITOR_PUBLIC_ORIGIN` bằng origin HTTPS của trang, `COLLABORA_ALIASGROUP` và `WOPI_SRC_BASE` bằng URL mà container Collabora gọi được tới FastAPI (thường là URL nội bộ, không phải URL trình duyệt). `aliasgroup` phải trùng host trong `WOPISrc`.

Pytest không kéo image. Workflow `collabora-image` chỉ chạy khi bấm tay trên GitHub.

## Kiểm tra

```bash
cd backend && python3 -m pytest -q
cd frontend && npx tsc --noEmit && npm test && npm run build
```

## Chưa làm

Chuyển TCVN3 sang Unicode chưa có. Xem câu hỏi mở trong `docs/plans/2026-12-08-collabora-editor.md`.
