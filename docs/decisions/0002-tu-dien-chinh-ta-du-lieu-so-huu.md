# ADR-002: Từ điển chính tả là dữ liệu sở hữu trong repo

## Status
Proposed

## Date
2026-12-07

## Context
Khánh Trần đã chốt trong spec thể thức: chính tả dùng từ điển của dự án, nằm trong repo, làm sau P1, không dùng từ điển bên ngoài, và fixer không đổi chữ nếu người dùng chưa duyệt từng chỗ.

Cần một bố cục cho ba nhóm chưa phải danh sách từ: viết hoa địa danh, viết hoa sau dấu câu, và vị trí dấu câu. Thông số thể thức vẫn nằm trong `backend/app/standards/`. Checker và fixer chưa được sửa.

## Decision
Bộ khởi đầu là catalog JSON ở `data/spelling/vi-admin/`, schema `0.1.0`, chủ sở hữu nội dung Khánh Trần. Mỗi mục có nguồn, định vị, mức chắc và tối đa ba ví dụ. `disposition` là `reference`. Engine không đọc catalog ở quyết định này.

Mục không có câu hoặc ví dụ trong nguồn đã đọc thì `certainty` là `uncertain` và không thành quy tắc sửa. Không gọi dịch vụ chính tả bên ngoài và không gửi chữ người dùng đi.

## Alternatives Considered

### Từ điển hoặc API bên ngoài
- Có sẵn dữ liệu lớn.
- Bác bỏ: trái chốt không phụ thuộc từ điển ngoài, và không gửi chữ văn bản ra ngoài.

### Danh sách từ sai sang đúng trong `spelling_words.py`
- Đúng hướng "danh sách từ trong repo" cho các cặp chính tả sau này.
- Bác bỏ cho ba nhóm này: viết hoa sau dấu chấm và vị trí dấu câu không phải một cặp từ. File Python đó cũng thuộc lúc làm checker, vốn ngoài phạm vi bộ dữ liệu.

### Luật viết thẳng trong analyzer
- Chạy được ngay.
- Bác bỏ: trộn quy tắc vào engine, và sửa fixer khi chưa được phép đổi chữ.

## Consequences
- Dịch vụ kiểm tra sau này phải có spec riêng trước khi đọc catalog hoặc báo lỗi.
- Cặp từ chính tả, nếu làm sau, có thể ở file Python đã được spec thể thức nhắc. Catalog này không bị thay bằng danh sách đó.
- Thêm mục là việc dữ liệu có trích dẫn. Đổi nghĩa một id đã có thì tăng phiên bản schema.

## Update
2026-12-08. Module `backend/app/engine/spelling_check.py` và `POST /api/spelling` đọc catalog để cảnh báo. `disposition` vẫn là `reference`. Mục đã chốt được phép cảnh báo. Mục chưa chốt chỉ trả `cần kiểm tra thủ công`. Module không sửa chữ. Analyze, fix và normalize không đọc catalog.
