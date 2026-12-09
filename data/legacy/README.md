# Bảng mã legacy

`tcvn3.json` và `vni.json` chỉ chứa cặp ánh xạ. Không có mã chương trình UniKey trong thư mục này.

## Nguồn

- Dự án: UniKey, thư viện vnconv
- Tác giả: Phạm Kim Long (Pham Kim Long), 1998–2002
- File: `ukengine/data.cpp`
- Bản: [libunikey `d9d5205684266a669fdb493893ded4ff39b1afbf`](https://github.com/vn-input/libunikey/blob/d9d5205684266a669fdb493893ded4ff39b1afbf/ukengine/data.cpp)
- TCVN3: mảng `SingleByteTables` (bảng đầu tiên) khớp cột `UnicodeTable`
- VNI: mảng `DoubleByteTables`, bảng `VNI-WIN` (bảng đầu tiên). Byte thấp là ký tự gốc, byte cao là dấu. Chuỗi trong JSON là Unicode sau cp1252, gốc rồi đến dấu.

## Giấy phép

Phần đầu `data.cpp` ghi thư viện được phát hành theo GNU General Public License, phiên bản 2 hoặc mới hơn (GPL-2.0-or-later). Bản quyền Phạm Kim Long, 1998–2002.

Toàn văn GPL-2.0 nằm ở `COPYING` trong thư mục này. Không chép mã nguồn chương trình chuyển đổi.

## Phạm vi

134 chữ cái tiếng Việt có dấu, cả hoa và thường. Chữ ASCII không có trong bảng: byte dưới 0x80 giữ nguyên.

Ô không đối chiếu được thì không ghi. Mảng `omitted` phải rỗng. `scripts/verify_tables.py` kiểm tra đủ 134 chữ, khóa không trùng, và vòng khứ hồi.

Quy tắc font `.VnTimeH` (tên kết thúc bằng H thì viết hoa sau khi ánh xạ) là quyết định của sản phẩm, không phải một ô của UniKey. Bảng VNI-WIN đã tách hoa và thường bằng chuỗi khác nhau; bảng không ghi một họ font viết hoa riêng.

`config.json` là cấu hình của công cụ này (font đích, ngưỡng, Collabora, trần kích thước, thời gian), không phải dữ liệu UniKey.
