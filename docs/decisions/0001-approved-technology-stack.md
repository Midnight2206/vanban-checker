# ADR-001: Stack kỹ thuật đã duyệt

## Status
Accepted

## Date
2026-12-04

## Context
vanban-checker kiểm tra và sửa thể thức văn bản hành chính (.docx). Frontend hiện là Next.js 15 viết bằng TypeScript và Tailwind; backend là FastAPI với Pydantic và python-docx. Chưa có PostgreSQL, SQLAlchemy, Alembic, Prisma, Docker, shadcn/ui, Zustand hay TanStack Query.

Cần một stack cố định để mọi agent viết code mới theo cùng một hướng, và để dữ liệu nghiệp vụ không bị ghi từ nhiều nơi bằng nhiều công cụ.

## Decision
- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui, Zustand, TanStack Query. Frontend chỉ gọi FastAPI. Frontend không nối PostgreSQL và không dùng Prisma.
- Backend chính: Python, FastAPI, Pydantic, module theo domain. Business logic của app này nằm ở FastAPI. Ghi dữ liệu nghiệp vụ của app này vào PostgreSQL chỉ qua FastAPI, bằng SQLAlchemy 2.0. Migration schema đó do Alembic.
- Service Node (process server riêng, khi được thêm): TypeScript, và Prisma là ORM của riêng service đó. Prisma không được cài trong FastAPI và không được dùng trong app Next.js.
- Hạ tầng: Docker và Docker Compose.
- Schema, migration và API contract của một thay đổi phải được review cùng nhau. Alembic và Prisma không được sửa cùng một bảng.

TypeScript là ngôn ngữ đã được duyệt cho frontend và cho service Node (2026-12-04).

## Alternatives Considered

### JavaScript thay cho TypeScript
- Đã được nêu trong bản stack đầu.
- Bác bỏ: frontend hiện đã là TypeScript, và người dùng yêu cầu dùng TypeScript.

### Cấm Prisma trên toàn bộ hệ thống
- Giữ một đường ghi duy nhất qua SQLAlchemy.
- Bác bỏ với service Node: service chạy trên Node dùng Prisma cho dữ liệu của chính nó. FastAPI vẫn dùng SQLAlchemy.

### Prisma trong app Next.js
- Next.js chạy trên Node nên có thể coi là nơi đặt Prisma.
- Bác bỏ trong quyết định này: Next.js là frontend, gọi FastAPI. Prisma chỉ thuộc service Node riêng. Nếu sau này Next.js được giao vai trò service đó, cần một ADR mới.

## Consequences
- Code mới trên frontend viết TypeScript và gọi FastAPI.
- Khi có dữ liệu nghiệp vụ cần lưu cho app này, thêm SQLAlchemy 2.0, Alembic, PostgreSQL và Docker Compose ở backend FastAPI.
- Khi có service Node riêng, service đó dùng Prisma và sở hữu bảng của nó. Không trỏ Prisma vào bảng mà Alembic đang quản lý.
- Thư viện mới phải có lý do và được ghim version trong `requirements.txt` hoặc `package.json`.
