# Đặc tả: Từ điển chính tả tiếng Việt — bộ dữ liệu khởi đầu

Trạng thái: catalog 0.1.0 và kiểm tra chỉ đọc. Chủ sở hữu nội dung: Khánh Trần. Fixer không đổi chữ vì chính tả.

Ngày dữ liệu: 2026-12-07. Kiểm tra chỉ đọc: 2026-12-08. Nhánh so với `main`.

## Mục tiêu

vanban-checker sau này cần một nguồn chính tả của chính dự án để soi văn bản hành chính. Bộ khởi đầu này chỉ làm ba việc:

1. Chốt dữ liệu nằm trong repo, do dự án sở hữu, không gọi từ điển bên ngoài và không gửi chữ của người dùng cho AI bên thứ ba.
2. Ghi ba nhóm quy tắc đã giao: viết hoa địa danh, viết hoa sau dấu câu, vị trí dấu câu. Mỗi mục có câu đã đọc, vị trí điều khoản, mức chắc, và vài ví dụ.
3. Để chỗ chưa chắc ở trạng thái chưa chắc, thay vì bịa một dạng đúng.

Thành công của bộ dữ liệu: một người đọc catalog biết mục nào trích từ Công báo và mục nào chưa được phép thành lỗi. Kiểm tra chỉ đọc nằm ở `POST /api/spelling`. Không có nút, không có câu giao diện. `POST /api/analyze`, `POST /api/fix` và `POST /api/normalize` không đọc catalog.

## Đã chốt ở spec thể thức, không mở lại

`docs/specs/2026-12-07-the-thuc-mo-rong.md` đã ghi, ngày 2026-12-07:

- Chính tả dùng từ điển của dự án, nằm trong repo, làm sau P1. Không phụ thuộc từ điển bên ngoài.
- Fixer không đổi câu, trừ khi sau này được phép sửa chính tả và người dùng duyệt từng chỗ.
- Không gửi chữ văn bản cho AI bên thứ ba, trừ khi Khánh yêu cầu sau.
- Không chép từ điển của phần mềm khác.

Spec đó ví dụ file `backend/app/standards/spelling_words.py` cho lúc làm checker. PR này không tạo file đó. Tạo file Python trong `standards/` mà analyzer chưa import sẽ giống như đã mở đường kiểm tra. Ba nhóm dưới đây cũng không phải danh sách cặp từ sai/đúng.

Thông số thể thức (lề, cỡ chữ, khổ giấy) vẫn ở `backend/app/standards/`. Catalog chính tả không mang số milimét hay point.

## Ngoài phạm vi

- Không sửa `backend/app/engine/analyzer.py`, `fixer.py`, hay giao diện. `POST /api/analyze`, `POST /api/fix` và `POST /api/normalize` giữ nguyên. Kiểm tra chính tả là route mới `POST /api/spelling`.
- Không thêm thư viện.
- Không cào từ điển, không nhập danh sách tỉnh huyện, không chép Mục II, IV, V của Phụ lục II (tên người, cơ quan, huân chương, ngày lễ).
- Không quy tắc riêng cho dòng địa danh của văn bản quân sự. Phụ lục I Nghị định 30 giao phần đó cho Bộ Công an và Bộ Quốc phòng. Bộ chính tả này không lấy thông tư của Bộ Quốc phòng làm nguồn.
- Không câu chữ màn hình.

## Cách làm

Đã xét bốn cách:

1. Gọi từ điển hoặc API bên ngoài khi kiểm tra. Trái chốt "không từ điển ngoài" và trái lệnh không gửi chữ đi. Bỏ.
2. Một danh sách từ sai → đúng trong `spelling_words.py`. Đủ cho sau này với cặp như i/y, nếu có nguồn. Không diễn tả được "viết hoa sau dấu chấm" hay "dấu phẩy sau địa danh" nếu không nhét cả câu vào danh sách. Bỏ cho ba nhóm này.
3. Viết luật Python vào analyzer hoặc fixer ngay. Ngoài phạm vi, và fixer đang không được đổi chữ vì chính tả. Bỏ.
4. Catalog JSON trong repo: mỗi mục là một quy tắc, có nguồn, định vị, mức chắc, tối đa ba ví dụ. `disposition` luôn là `reference`. Engine không đọc file. Chọn cách này.

Cách 4 là đề xuất của PR này. Khánh sửa được khi duyệt. Khi làm checker, module Python có thể đọc catalog; lúc đó mới có test. Không đổi đường thông số thể thức sang JSON.

## Nguồn đã đọc

Chỉ hai văn bản sau được trích vào dữ liệu. Đọc ngày 2026-12-07.

### Nghị định số 30/2020/NĐ-CP

Chính phủ, ký ngày 05 tháng 3 năm 2020. Bản đã đọc: PDF Công báo số 283 + 284, ngày 17 tháng 3 năm 2020.

https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2020/3/30858/30246-1-2020283-28430-2020-nd-cp.pdf

Điều 9: kỹ thuật trình bày theo Phụ lục I; viết hoa trong văn bản hành chính theo Phụ lục II.

Đã dùng Phụ lục II Mục I (viết hoa vì phép đặt câu) và Mục III (địa danh). Đã dùng Phụ lục I cho vị trí dấu ở dòng ban hành, số ký hiệu, căn cứ và nơi nhận, kể cả bảng minh họa.

Hai chỗ in lệch, nhìn trên trang Công báo, không đưa thành quy tắc:

- Trang Công báo 25, điểm căn cứ, in "dấu chẩm phẩy" nhưng ký hiệu trong ngoặc là `(;)`. Dấu được nói là dấu chấm phẩy. Không nhận "chẩm" làm chính tả đúng.
- Trang Công báo 43, điểm vùng miền, chữ "Cấu tạo" viết hoa giữa câu, câu sau viết thường "cấu tạo". Không phải quy tắc viết hoa từ đó.

### Quyết định số 240/QĐ ngày 05 tháng 3 năm 1984

Bộ trưởng Bộ Giáo dục ban hành "Quy định về chính tả tiếng Việt và về thuật ngữ tiếng Việt". Điều 1: áp dụng cho sách giáo khoa, báo và văn bản của ngành giáo dục.

Đã đọc lời văn trên Thư viện Pháp luật và đối chiếu cùng câu ở luatvietnam.vn. Chưa có PDF Công báo của quyết định này, nên câu trích dừng ở đoạn tên riêng tiếng Việt đã thấy trên cả hai trang:

"Đối với tên người và tên nơi chốn, viết hoa chữ cái đầu tất cả các âm tiết, không dùng gạch nối. Thí dụ: Trần Quốc Toản, Quang Trung, Hà Nội, Bình Trị Thiên, Vũng Tàu."

Quyết định này không thay Phụ lục II khi văn bản là văn bản hành chính. Phần tên riêng nước ngoài của quyết định (giữ dạng Latinh, ví dụ Moskva) không được dùng để sửa ví dụ "Mát-xcơ-va" của Nghị định 30.

Không dùng bài soạn thảo trên web làm nguồn, dù các bài đó nói về khoảng trắng quanh dấu câu. Hai văn bản trên không có quy tắc khoảng trắng cho phần lời.

## Ba nhóm quy tắc

Catalog: `data/spelling/vi-admin/catalog.json`. Schema: `data/spelling/vi-admin/schema.json`.

Mức `established`: câu hoặc ví dụ có trong nguồn đã đọc, đúng phạm vi của mục. Mức `uncertain`: nguồn im, mơ hồ, hoặc hai nguồn khác nhau. Mục `uncertain` có `open_questions` và không có ví dụ dạng đúng/sai tự đặt. Mọi mục có `disposition` là `reference`: dữ liệu chưa cho phép báo lỗi hay sửa chữ.

### Viết hoa địa danh

Phụ lục II Mục III, cho văn bản hành chính:

- Danh từ chung của đơn vị hành chính viết thường; tên riêng viết hoa từng âm tiết, không gạch nối. Ví dụ trích: "thành phố Thái Nguyên", "tỉnh Nam Định".
- Danh từ chung viết hoa khi đi với chữ số, tên người hoặc sự kiện lịch sử. Ví dụ trích: "Quận 1", "Phường Điện Biên Phủ".
- Hai dạng đặc biệt, đúng chữ nghị định: "Thủ đô Hà Nội", "Thành phố Hồ Chí Minh".
- Địa hình nhập vào tên riêng thì viết hoa cả cụm ("Cửa Lò"). Danh từ chung đứng ngoài thì viết thường ("biển Cửa Lò", "vịnh Hạ Long").
- Vùng miền: "Tây Bắc", "Đông Bắc", "Bắc Bộ".
- Địa danh nước ngoài trong nghị định: "Bắc Kinh" theo lối Hán-Việt; "Mát-xcơ-va" có gạch nối theo ví dụ phiên âm.

Quyết định 240/QĐ, chỉ trong phạm vi ngành giáo dục đã nêu: tên nơi chốn viết hoa mọi âm tiết, không gạch nối. Ví dụ trích: "Hà Nội", "Vũng Tàu", "Bình Trị Thiên". "Bình Trị Thiên" là thí dụ năm 1984, không phải danh mục đơn vị hành chính hiện nay.

Chưa chốt, nên không có trong cột ví dụ dạng chuẩn:

- "thành phố Hà Nội" hay "Thành phố Hà Nội". Điểm 1.c không ghi dạng thứ hai. Điểm 1.a không lấy Hà Nội làm ví dụ.
- Địa danh không có trong ví dụ, như sông Hồng hay Đèo Hải Vân.
- Gán từng tên vùng cho từng vế của điểm 1.đ. Nghị định không gán.

Dòng ban hành in sẵn "Hà Nội, ngày 05 tháng 01 năm 2020" và "Thành phố Hồ Chí Minh, ngày 29 tháng 6 năm 2019". Đó là mẫu dấu phẩy và mẫu chữ, không phải lệnh thay "Thủ đô Hà Nội" bằng "Hà Nội" ở mọi chỗ.

### Viết hoa sau dấu câu

Phụ lục II Mục I, một câu:

"Viết hoa chữ cái đầu âm tiết thứ nhất của một câu hoàn chỉnh: Sau dấu chấm câu (.); sau dấu chấm hỏi (?); sau dấu chấm than (!) và khi xuống dòng."

Đã chốt phần dấu chấm, dấu chấm hỏi, dấu chấm than cho câu hoàn chỉnh. Mục không có câu ví dụ, nên catalog không thêm câu minh họa.

Chưa chốt:

- "Khi xuống dòng" nghĩa là đoạn mới, dòng liệt kê, hay mỗi lần hết khổ giấy. Phụ lục I trình bày phần lời bằng chữ in thường, nên không coi ngắt dòng tự động là chỗ viết hoa.
- Dấu phẩy, dấu chấm phẩy, dấu hai chấm không có trong danh sách. Nghị định không viết câu "không viết hoa sau dấu chấm phẩy". Tên riêng sau các dấu đó vẫn theo mục khác. Không bịa quy tắc phủ định.

### Vị trí dấu câu

Đã chốt, đúng chỗ Phụ lục I nói, không kéo sang cả phần lời:

- Sau địa danh trên dòng ban hành có dấu phẩy. Hai mẫu ở trên.
- Số và ký hiệu: dấu hai chấm sau từ "Số"; số nhỏ hơn 10 có số 0 phía trước; gạch chéo giữa số và ký hiệu, gạch nối giữa các nhóm viết tắt, không cách chữ. Mẫu trích: "Số: 15/QĐ-BNV", "Số: 05/BNV-VP", "Số: 12/UBND-VX". Câu "không cách chữ" không nói về dấu hai chấm sau từ "Số".
- Tiêu ngữ: chữ cái đầu mỗi cụm từ viết hoa, giữa các cụm từ có gạch nối và có cách chữ. Mẫu trích: "Độc lập - Tự do - Hạnh phúc". Quy tắc này không kéo sang khoảng trắng của phần lời.
- Nơi nhận: dấu hai chấm sau "Kính gửi" và sau "Nơi nhận"; gạch đầu dòng; dấu chấm phẩy cuối dòng liệt kê; dấu chấm ở dòng cuối. Mẫu trích gồm "Kính gửi: Bộ Nội vụ", "- Bộ Nội vụ;" và "- Lưu: VT, TCCB."
- Căn cứ: mỗi căn cứ một dòng, cuối dòng là dấu chấm phẩy, dòng cuối là dấu chấm. Ký hiệu `(;)` và `(.)` trong Công báo. Chữ "chẩm" không được nhận.

Chưa chốt: khoảng trắng trước hoặc sau dấu câu trong phần lời. Đã tìm trong Điều 9, Phụ lục I, Phụ lục II và trong phần chính tả đã đọc của Quyết định 240/QĐ. Không thấy quy tắc đó. Những chỗ nghị định nói "không cách chữ" hoặc in sẵn một mẫu chỉ thuộc mục của chỗ đó.

Số 0 phía trước ngày nhỏ hơn 10 và tháng 1, tháng 2 là điểm 4.b Phụ lục I, đã có trong engine theo spec thể thức. Bộ chính tả không mở nhóm quy tắc ngày tháng.

## Bố cục dữ liệu

```
data/spelling/vi-admin/schema.json    hợp đồng catalog 0.1.0
data/spelling/vi-admin/catalog.json   nguồn, ba nhóm, các mục mẫu
```

Một catalog, một phiên bản schema. Thêm mục sau này là thêm phần tử, không tạo catalog thứ hai cho cùng phạm vi văn bản hành chính.

Mỗi mục có `id` ổn định, `group`, `certainty`, `applies_when`, `statement`, `source_ids`, `source_locator`. `source_quote` là câu ngắn đã đọc, không phải cả phụ lục. `examples` tối đa mười hai, đủ chỗ cho mọi ví dụ trong câu trích của một điểm, `role` là `quoted` (có trong nguồn) hoặc `illustration` (bộ mẫu này chưa dùng illustration). Không có cột "sai → đúng" và không có danh sách từ.

`schema_version` hiện là `0.1.0`. Thêm trường tùy chọn thì tăng số giữa. Đổi nghĩa trường cũ hoặc bỏ trường thì tăng số đầu và viết spec mới. Id mục đã phát hành không được đổi nghĩa: muốn sửa quy tắc thì thêm mục mới và ghi mục cũ không còn dùng.

Catalog có trần: tối đa 40 mục, mỗi mục tối đa 12 ví dụ, mỗi ví dụ tối đa 180 ký tự. Trần này chặn việc nhét từ điển vào file mẫu.

## Kiểm tra chỉ đọc

`backend/app/engine/spelling_check.py` đọc catalog. `POST /api/spelling` nhận một file `.docx` và trả cảnh báo kèm vị trí đoạn. Module không ghi lại file và không có trường văn bản đã sửa.

Mục `certainty` là `established` được phép cảnh báo. Mục `uncertain` không thành lỗi; nếu có một chỗ chạm câu chưa chốt thì câu trả về chỉ là `cần kiểm tra thủ công`. `disposition` vẫn là `reference`: chưa được sửa chữ. Quyết định 240/QĐ không áp vào văn bản hành chính khi khác Phụ lục II. `Pháp` và `Anh` là ví dụ một âm tiết trong nghị định; module không soi hai chữ đó trong câu thường vì chúng cũng là từ thông dụng.

Năm chỗ Công báo không nói đã được Khánh Trần chốt ngày 08/12/2026. Đó là quyết định của chủ dự án, không phải câu Công báo: `thành phố Hà Nội`; `sông Hồng` và `đèo Hải Vân`; viết hoa chữ cái đầu sau dấu hai chấm; xuống dòng là đoạn mới; viết thường chữ cái sau dấu phẩy và dấu chấm phẩy. Khoảng trắng quanh dấu câu trong phần lời vẫn chưa chốt.

File gợi ý `spelling_words.py` trong spec thể thức vẫn là chỗ có thể chứa cặp từ sau này, nếu có nguồn cho từng cặp. Nó không thay catalog cho ba nhóm quy tắc này.

## Kiểm tra bộ mẫu

Pytest ở `backend/tests/test_spelling_catalog.py`, `test_spelling_check.py` và `test_spelling_api.py`. Catalog phải khớp schema, id không trùng, mỗi mục trích đúng điều hoặc phụ lục của Nghị định 30 hoặc Quyết định 240, và ví dụ trích phải khớp quy tắc. API chính tả không đổi kết quả của analyze, fix và normalize.

## Ranh giới

Luôn làm: trích đúng chỗ đã đọc; để `uncertain` khi nguồn không nói; giữ `disposition` là `reference`.

Hỏi trước: bật checker, cho fixer đổi chữ, thêm từ không có điều khoản, đổi `schema_version` số đầu.

Không làm: từ điển ngoài, gửi chữ cho AI bên thứ ba, cào danh sách từ, sửa analyzer hoặc fixer trong cùng việc với catalog này, nhận lỗi in "chẩm" hoặc "Cấu tạo" làm quy tắc.
