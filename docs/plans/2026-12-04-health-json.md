# Task T1 — health JSON assertion

## Tiêu chí chấp nhận
- `backend/tests/test_cors.py` kiểm tra body `GET /health` là `{"status": "ok"}`.
- `cd backend && python3 -m pytest -q` thoát 0, hoặc nếu máy không có pytest thì chạy pytest trong image `vanban-checker-backend` như lần trước.
- Không sửa file ngoài danh sách được phép.
- Không commit.

## Files được phép sửa
- `backend/tests/test_cors.py`
