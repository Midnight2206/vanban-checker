# Spec: Mở rộng kiểm tra thể thức — V1

Trạng thái: đề xuất, chờ Khánh Trần duyệt. Tài liệu này không triển khai tính năng.

Ngày: 2026-12-07. Nhánh tài liệu so với `feat/docker-compose` (đã gồm PR #1 và #2).

## Objective

Người soạn văn bản hành chính trên máy tính tải một tệp `.docx`, thấy từng chỗ lệch thể thức trên trang A4, và tải bản đã sửa định dạng. V1 mở việc kiểm tra từ khổ giấy và đoạn thân sang từng thành phần thể thức của Nghị định 30/2020/NĐ-CP, rồi tới các bộ quy chuẩn khác dưới dạng dữ liệu kế thừa.

Thành công của V1: một công văn mẫu do chính dự án soạn ra báo đúng quốc hiệu, số ký hiệu, nơi nhận, chữ ký, số trang và giãn dòng; bản sửa không đổi câu nội dung; hai trang A4 (gốc và đã sửa) đứng cạnh danh sách lỗi.

## Giới hạn đối chiếu

Chỉ màn Settings của Văn bản Pro 0.9.6 (Trương Văn Diện) được xem. Những gì phần mềm đó làm ngoài màn hình ấy, trong tài liệu này, là ghi chú cạnh tranh do điều phối đưa, chưa quan sát luồng bấm. Tài liệu không chép mã, JSON quy tắc, từ điển, hay câu chữ của phần mềm đó.

Khoảng trống dùng để xếp hạng việc của vanban-checker. Cách làm là của dự án này: web Next.js và FastAPI, quy chuẩn trong `backend/app/standards/`, có trích dẫn và test.

## Hiện trạng trên `feat/docker-compose`

Đã đọc mã, không suy từ ghi chú cạnh tranh.

Ứng dụng đã có:

- Docker Compose, Next.js ở cổng 3000, FastAPI ở cổng 8000. CORS theo `CORS_ORIGINS`.
- Tải `.docx` tối đa 15 MB. `POST /api/analyze` và `POST /api/fix`. Không có PDF, không có dán chữ thuần. Trình duyệt chỉ nhận tệp từ clipboard khi clipboard chứa file (`frontend/src/app/page.tsx`).
- Hai bộ quy chuẩn trong `STANDARDS_REGISTRY`: `nd30_2020` và `bqp_183_2020`. BQP trong mã là Thông tư 183/2020/TT-BQP. Khác NĐ 30 chủ yếu ở cỡ chữ thân cố định 14pt và câu trích dẫn. Cùng lề, cùng quốc hiệu, cùng khoảng giãn dòng khai báo sẵn.
- Analyzer (`backend/app/engine/analyzer.py`) kiểm tra: khổ A4, bốn lề, tên phông mọi đoạn có chữ, và với đoạn bị coi là thân (ít nhất 40 ký tự, không viết hoa toàn bộ): cỡ chữ, căn đều, khoảng sau đoạn, thụt dòng đầu. Thêm: ngày thiếu số 0, khoảng trắng thừa, quốc hiệu và tiêu ngữ khi đoạn đã chứa các cụm đó.
- `line_spacing_min`, `line_spacing_max`, `line_spacing_default` có trong `DocumentStandard` (1.0, 1.5, 1.15) và không được analyzer hay fixer đọc.
- Không có vai đoạn. Số ký hiệu, nơi nhận, chữ ký, số trang không được kiểm tra. Thiếu hẳn quốc hiệu thì không báo, vì luật quốc hiệu chỉ chạy khi đoạn đã giống câu đó.
- `Document.paragraphs` và ô xem trước chỉ đếm đoạn con trực tiếp của `w:body`. Bảng, hộp chữ, đầu trang và chân trang không vào chỉ số đoạn. Ô xem trước vẽ bảng thành chữ, không tô lỗi trong ô.
- Issue có `paragraph_index`, `section_index`, `start`, `end`. Offset null thì tô cả đoạn. Lỗi khổ và lề gắn section, `paragraph_index` null. Tô vàng cảnh báo (`--mark-warning`) và đỏ lỗi (`mark-error`). Trang có lỗi section mức error thì viền `paper-error`.
- Ngắt trang lấy `w:lastRenderedPageBreak` và `w:br w:type="page"`. Không dùng LibreOffice để chia trang. Không có `lastRenderedPageBreak` thì `pagination` là `explicit`.
- Fixer đổi định dạng trang, phông, cỡ, căn, khoảng sau, thụt. Ba luật còn sửa ký tự khi người dùng chọn: `date_format`, `extra_whitespace`, `national_motto`. Test `test_fixer_keeps_body_wording_while_fixing_page` giữ nguyên câu thân không dính ba luật đó. Nút tải về chọn theo `rule_id`, mọi lỗi `auto_fixable` được bật sẵn.
- Một cột trang A4 và một cột lỗi từ `lg` (1024px). Dưới mốc đó hai cột xếp dọc, cột văn bản cao tối đa 70vh. Chưa có cột bản đã sửa. Sửa xong thì tải file, không xem lại trên trang.
- Màu bàn làm việc đã duyệt, sáng và tối, trong `frontend/src/theme/theme.ts`.
- Chưa có hồ sơ cơ quan, văn bản mẫu, chú thích Word, từ điển, cảnh báo hiệu lực, tài khoản, cơ sở dữ liệu.

## Đã chốt

Giữ nguyên, không mở lại trong tài liệu này:

- Desktop trước. Hai vùng làm việc. Trang A4 khớp ngắt trang Word đã lưu (`w:lastRenderedPageBreak` và ngắt tường minh). Không chia trang bằng LibreOffice.
- Tô vàng cho cảnh báo, đỏ cho lỗi, đúng offset. Cả đoạn khi `start` hoặc `end` null.
- Giao diện Việt Nam, màu bàn và tờ đã duyệt, sáng và tối. Ít chữ: chỉ lỗi, trạng thái rỗng, cảnh báo quan trọng.
- Fixer không đổi câu, trừ khi Khánh sau này cho phép sửa chính tả và người dùng duyệt từng chỗ. Ba luật đã có (`date_format`, `extra_whitespace`, `national_motto`) vẫn là ngoại lệ đang chạy, chỉ khi người dùng chọn luật đó. Việc mới không thêm ngoại lệ âm thầm.
- Xử lý trên server của mình. Không gửi chữ văn bản cho AI bên thứ ba, trừ khi Khánh yêu cầu sau.
- Next.js gọi FastAPI. Không Prisma trong Next. Dữ liệu nghiệp vụ chỉ qua FastAPI. Thông số thể thức nằm trong `backend/app/standards/`, mỗi số có điều khoản, kèm test trích đúng giá trị pháp luật.
- Không ghi log nội dung tệp, không lưu tệp lâu dài.

## Approaches

Ba cách đã xét:

1. Thêm nhánh `if` trong `analyzer.py` cho từng thành phần và từng bộ quy chuẩn. Số và câu chữ dễ nằm trong engine. Mỗi bộ mới sửa cùng một file lớn. Bỏ.
2. Vai của từng đoạn nằm trong engine. Ngưỡng, câu mốc và thông số nằm trong module quy chuẩn. Bộ mới là module Python gọi kế thừa NĐ 30 rồi ghi đè trường có trích dẫn. Engine không chứa số mm hay pt. Chọn cách này vì đúng quy tắc nghiệp vụ hiện có và vì các bộ P1 chỉ khác nhau ở dữ liệu.
3. File JSON quy tắc nạp lúc chạy. Tách khỏi test trích luật, và sát cách đóng gói của phần mềm kia. Bỏ.

Cách 2 là lựa chọn của planner. Khánh sửa được khi duyệt spec này.

## Capability map

| Module id | Việc | Phụ thuộc |
|---|---|---|
| `component-roles` | Gán vai đoạn; kiểm tra quốc hiệu, số ký hiệu, nơi nhận, chữ ký | — |
| `line-spacing` | Giãn dòng đoạn thân | `component-roles` |
| `page-numbers` | Số trang ở đầu trang | `component-roles` |
| `bqp-circular` | Chọn 183 hay 68 | Quyết định của Khánh. Không có mã trong PR tài liệu |
| `side-by-side` | Trang gốc cạnh trang đã sửa | API `/api/fix` và `/api/analyze` hiện có |
| `rule-packs` | HD 05, QĐ 207, HD 29 kế thừa NĐ 30 | `component-roles`, và Khánh xác nhận đúng văn bản |
| `legal-warnings` | Cảnh báo dẫn chiếu hết hiệu lực, tên cơ quan cũ | — |
| `spelling` | Từ điển, người dùng duyệt từng chỗ | Quyết định nguồn từ điển |
| `pdf-paste` | PDF và dán chữ | Duyệt thư viện PDF trước khi thêm |
| `word-comments` | Xuất lỗi thành chú thích Word | Offset hiện có |
| `agency-profile` | Tên cơ quan, tên viết tắt, địa danh | `component-roles` |
| `samples-tips` | Vài tệp mẫu và một dòng trạng thái rỗng | — |

Thứ tự P0: `component-roles` → `line-spacing` → `page-numbers`. Ba task này sửa `analyzer.py` và `fixer.py`, làm tuần tự. `side-by-side` làm sau spec ngắn của designer; phần khung hai tờ có thể song song với giãn dòng vì không cần luật mới để vẽ hai tờ. Nhãn nhóm "Thành phần" trên giao diện chờ field category mới.

P1 làm sau khi P0 được duyệt và `component-roles` đã vào mã. `rule-packs` chờ Khánh xác nhận ba văn bản. `spelling` chờ nguồn từ điển. Trong P1, `legal-warnings`, `word-comments`, `samples-tips` không chung file với nhau thì làm song song. `agency-profile` sau `component-roles`. `pdf-paste` sau khi security-auditor chấp nhận thư viện PDF; dán chữ không cần thư viện đó.

## P0

### `component-roles`

Owner đề xuất: implementer. Review test: test-engineer. Review diff: code-reviewer.

Việc: mỗi đoạn thân (`Document.paragraphs`, chỉ số từ 1, cùng cách đếm với ô xem trước) nhận một vai: `national_name`, `national_motto`, `issuing_agency`, `document_symbol`, `place_and_date`, `document_title`, `body`, `signature`, `recipients`, `unknown`.

Mốc chữ (tiền tố số ký hiệu, nhãn nơi nhận, câu quốc hiệu) là trường của `DocumentStandard`, có trích dẫn Phụ lục I Nghị định 30/2020/NĐ-CP. Engine chỉ so với trường đó.

Cách gán, ở mức hành vi: đoạn trước thân là khối đầu; đoạn sau thân cuối là khối cuối. Khớp câu quốc hiệu thì gắn `national_name` hoặc `national_motto`. Khớp mốc số thì `document_symbol`. Khớp ngày ở khối đầu thì `place_and_date`. Đoạn giữa còn lại, không phải thành phần, là `body`. Khớp nhãn nơi nhận thì `recipients`. Đoạn ngắn căn phải trong khối cuối, sau ít nhất một đoạn thân, là `signature`. Không khớp thì `unknown`.

Luật cỡ chữ, căn đều, khoảng sau, thụt đầu dòng chỉ chạy trên vai `body`. Bỏ cửa `len >= 40` và `isupper()` làm điều kiện thân. Tên phông vẫn kiểm tra mọi đoạn có chữ, vì cả văn bản dùng một phông.

P0 báo thiếu khi không có vai `national_name`, `national_motto`, `document_symbol`, `recipients`, `signature`. Thiếu tên cơ quan hoặc trích yếu thì chỉ xếp vai, chưa báo thiếu. Đoạn `unknown` không bị kéo thành thân và không tự thành lỗi.

Sai căn, sai cỡ, sai đậm/nghiêng của một thành phần đã tìm thấy là lỗi hoặc cảnh báo theo mức trong chuẩn, `auto_fixable` chỉ khi sửa được bằng định dạng. Thiếu thành phần thì `auto_fixable` false: fixer không bịa số ký hiệu, tên người ký, hay câu nơi nhận.

Quốc hiệu viết sai câu chuẩn vẫn dùng luật `national_motto` hiện có, kèm offset cả đoạn. Thêm kiểm tra vị trí và cỡ khi đoạn đã là quốc hiệu.

Bảng, hộp chữ, đầu trang không gán vai ở task này. Tệp chỉ có bảng, không có đoạn thân, thêm một cảnh báo `unparsed_region`, không tô trong bảng, không sửa chữ trong bảng.

Category mới: `component`. Field mới trên issue: `component` (id vai, hoặc null). Frontend hiện bỏ qua field lạ; nhãn nhóm làm ở task giao diện.

Xong khi:

- Test dựng công văn giả (câu do dự án viết) gán đúng vai quốc hiệu, số, nơi nhận, chữ ký, thân.
- Công văn thiếu số ký hiệu có một lỗi `document_symbol`, không tự điền số khi fix.
- Đoạn thân dưới 40 ký tự vẫn là `body` nếu nằm giữa văn bản, và vẫn chịu luật căn đều.
- Quốc hiệu viết hoa toàn bộ không bị luật cỡ chữ thân.
- Một bảng nằm giữa hai đoạn không làm lệch `paragraph_index` so với ô xem trước.
- Câu thân không đổi sau fix của các luật định dạng mới.
- `cd backend && python3 -m pytest -q` đạt.

File có thể đụng:

- Tạo `backend/app/engine/roles.py`
- Sửa `backend/app/engine/analyzer.py`, `backend/app/engine/models.py`, `backend/app/engine/fixer.py`
- Sửa `backend/app/standards/base.py`, `backend/app/standards/nd30_2020.py`
- Tạo hoặc sửa test trong `backend/tests/test_engine.py` và `backend/tests/test_roles.py`

`bqp.py` không sửa trong task này.

### `line-spacing`

Owner: implementer. Phụ thuộc `component-roles`.

Đọc `paragraph_format.line_spacing` và `line_spacing_rule`. Chỉ trên vai `body`. So với `line_spacing_min` và `line_spacing_max` đã khai trong chuẩn khi luật là bội số hoặc single (1.0). Giá trị ngoài khoảng là cảnh báo `line_spacing`. Giãn exact hoặc at-least thì cảnh báo, không quy đổi phỏng đoán sang bội số. Fixer đặt bội số `line_spacing_default` và không đổi `run.text`.

Người triển khai ghi số mục Phụ lục I vào module chuẩn nếu chỉ ra được đoạn luật. Số 1.0, 1.5, 1.15 đang nằm trong `nd30_2020.py` giữ nguyên. Nếu đoạn luật khác các số đó thì dừng và hỏi, không sửa số trong im lặng.

Xong khi: test 1.0 và 1.5 không lỗi; 2.0 lỗi; sau fix còn 1.15 và câu thân y nguyên; đoạn quốc hiệu giãn 2.0 không ăn luật thân.

File: `backend/app/engine/analyzer.py`, `backend/app/engine/fixer.py`, `backend/app/standards/nd30_2020.py` (chỉ thêm câu trích dẫn), `backend/tests/test_engine.py`.

### `page-numbers`

Owner: implementer. Phụ thuộc `component-roles`.

Đọc đầu trang và chân trang của section qua python-docx. Thông số (trang bắt đầu, vị trí, căn, cỡ) là trường mới của `DocumentStandard`, ghi kèm mục luật. Test khẳng định hằng số đó. Không chép mẫu số trang từ phần mềm khác.

Hành vi cần có, chi tiết vị trí lấy từ mục luật lúc làm: văn bản từ hai trang (theo `page_count` đã có) mà đầu trang không có trường số trang thì lỗi, `paragraph_index` null, `section_index` đúng, location dạng `Đầu trang, phần {n}`. Số trang ở chân trang khi chuẩn đòi đầu trang thì lỗi. Văn bản một trang không có số thì không lỗi. Fixer thêm trường số trang và đặt phông, cỡ, căn; không đổi chữ các đoạn thân.

Ô xem trước chưa vẽ đầu trang. Lỗi mức error để tờ A4 dùng `paper-error` như lỗi lề. Chưa vẽ dòng số trang lên giấy ở P0.

Xong khi: fixture hai trang thiếu trường PAGE thì một lỗi; fixture đúng chuẩn thì không lỗi số trang; sau fix chữ thân không đổi; một trang không bị ép số trang.

File: `backend/app/standards/base.py`, `backend/app/standards/nd30_2020.py`, `backend/app/engine/analyzer.py`, `backend/app/engine/fixer.py`, `backend/tests/test_pagination.py` hoặc `backend/tests/test_page_numbers.py`.

### `bqp-circular`

Owner: planner đã ghi câu hỏi. Người quyết định: Khánh. Không có implementer cho đến khi có câu trả lời.

Không sửa `backend/app/standards/bqp.py`, không đổi id `bqp_183_2020`, không thêm bộ 68 trong PR tài liệu và không thêm trong các task P0 khác.

Xong khi: Khánh chọn một trong ba phương án ở mục Quyết định. Việc đối chiếu số liệu với thông tư được chọn là task sau, có test trích điều khoản, không gộp vào PR này.

### `side-by-side`

Owner: designer viết spec ngắn trước, rồi frontend-engineer. ui-ux-agent review. Backend không bắt buộc đổi: bản sửa là blob từ `POST /api/fix`, xem lại bằng `readDocxPreview`, lỗi còn lại bằng `POST /api/analyze` cùng `standard_id` và cùng tệp blob.

Đề xuất bố cục, designer được chỉnh mốc px:

```
[ Quy chuẩn          ] [ Tệp .docx                         ]
[ n lỗi · n cảnh báo ] [ Xem bản sửa ] [ Sửa và tải về    ]
+------------------+------------------+-------------------+
| Trang gốc        | Trang đã sửa     | Danh sách lỗi     |
| A4, tô vàng/đỏ   | A4 sau fixer     |                   |
+------------------+------------------+-------------------+
```

Từ 1024px đến khi chưa đủ chỗ cho hai tờ A4 và cột lỗi, hai tờ xếp trong cột văn bản, cột lỗi giữ bên phải. Dưới 1024px giữ xếp dọc như hiện tại, hai tờ chồng nhau, không tràn ngang.

"Xem bản sửa" gọi fix với các `rule_id` đang chọn, rồi analyze bản đó. Không gọi lại mỗi lần tích một ô. "Sửa và tải về" giữ như hiện tại. Blob và object URL chỉ ở bộ nhớ, thu hồi khi đổi tệp. Không đưa chữ vào localStorage.

Tô trên tờ gốc là kết quả analyze đầu. Tô trên tờ đã sửa là lỗi còn lại. Vàng và đỏ, offset, cả đoạn khi null: giữ nguyên.

Xong khi: spec designer nằm ở `docs/specs/` và được frontend làm theo; người dùng thấy hai tờ sau một lần bấm; đổi quy chuẩn thì tờ đã sửa xóa cho đến lần xem lại; dán tệp từ clipboard vẫn chạy; `cd frontend && npx tsc --noEmit` đạt. Verifier mở trang desktop và bề rộng dưới 1024px.

File: `docs/specs/2026-12-07-xem-song-song.md` (designer), `frontend/src/app/page.tsx`, `frontend/src/components/document-preview.tsx`, `frontend/src/app/globals.css`. Có thể thêm `frontend/src/components/document-compare.tsx` nếu `page.tsx` quá dày. Không thêm Zustand hay TanStack Query cho task này: state trang hiện đủ chỗ. Không thêm shadcn.

## P1

Mỗi mục dưới đây là một vòng plan → implement sau khi P0 xong. Chưa viết test và chưa thêm thư viện trong PR tài liệu.

### `rule-packs`

Owner: planner chốt tên văn bản với Khánh, implementer viết module và test, test-engineer soi test có trích đúng số.

Ba bộ là module trong `backend/app/standards/`, gọi hàm kế thừa từ `ND30_2020`, chỉ ghi đè trường mà văn bản đó quy định khác. Registry và `GET /api/standards` tự liệt kê. `FALLBACK_STANDARDS` trong `frontend/src/app/page.tsx` cập nhật cho khớp, việc của frontend-engineer, chỉ lớp chữ trên select.

Tên để Khánh xác nhận, lấy từ văn bản gốc đã tìm được, chưa lấy từ ứng dụng khác:

- Đảng: Hướng dẫn 05-HD/VPTW ngày 27/5/2026 của Văn phòng Trung ương Đảng, thể thức văn bản của Đảng. Phần đầu là tiêu đề của Đảng, không ép quốc hiệu NĐ 30.
- Mặt trận: Quyết định 207/QĐ-MTTW-BTT ngày 29/8/2025, thể thức văn bản của Ủy ban Mặt trận Tổ quốc Việt Nam các cấp.
- Đoàn: Hướng dẫn 29-HD/TWĐTN-VP về thể thức văn bản của Đoàn TNCS Hồ Chí Minh. Nguồn công khai lệch ngày ban hành (29/10/2013 và 22/04/2018). Người triển khai chốt đúng bản trước khi ghi số. Phần đầu là tiêu đề của Đoàn.

Xong khi: mỗi bộ có id ổn định, mọi số ghi đè có dòng trích điều khoản, test so đúng số đó với hằng số, số không ghi đè bằng NĐ 30, analyzer chạy vai đoạn trên bộ đó, thiếu quốc hiệu nhà nước không bị báo với bộ Đảng và bộ Đoàn.

File: `backend/app/standards/base.py` (hàm kế thừa), `backend/app/standards/dang_hd05.py`, `mat_tran_qd207.py`, `doan_hd29.py`, `backend/app/standards/__init__.py`, `backend/tests/test_standards_packs.py`, `frontend/src/app/page.tsx` (chỉ danh sách fallback).

### `legal-warnings`

Owner: implementer. Security-auditor không bắt buộc trừ khi dữ liệu người dùng bị ghi. Test-engineer review phủ.

Bảng nhỏ do dự án lập: mã trích dẫn đã bị thay, tên cơ quan cũ. Mỗi dòng có văn bản nguồn. Không nhập danh sách từ phần mềm khác. Không có dòng nào thì không cảnh báo. Trích dẫn lạ thì im lặng, tránh báo oan.

Mức cảnh báo, `auto_fixable` false. Fixer không đổi tên cơ quan và không đổi câu trích dẫn. Đó là đổi chữ.

Một dòng sản phẩm chỉ được thêm khi người triển khai đã đối chiếu điều khoản thay thế trên bản gốc. Ví dụ cần đối chiếu trước khi dùng: nguồn thứ cấp nói Quyết định 207/QĐ-MTTW-BTT thay Quyết định 2260/QĐ-MTTW-BTT ngày 05/11/2018. Chưa ghi dòng này trong spec.

Xong khi: test với một dòng fixture tạo một cảnh báo đúng offset câu trích; fix không đổi câu đó; trích dẫn không có trong bảng thì không có issue.

File: `backend/app/standards/legal_effect.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_legal_effect.py`.

### `spelling`

Owner: implementer cho cơ chế duyệt; danh sách từ chờ Khánh chỉ nguồn. Test-engineer. Security-auditor xem có ghi chữ người dùng hay không.

Cơ chế: issue `spelling`, severity warning, `auto_fixable` false, có offset. Ô chọn theo từng issue, không theo `rule_id`. `POST /api/fix` nhận danh sách thay thế đã duyệt (`paragraph_index`, `start`, `end`, `text`). Không gửi trường này thì không sửa chính tả. Nút "Sửa và tải về" của luật định dạng không nuốt các ô chính tả, vì `page.tsx` đang bật mọi `auto_fixable`.

Từ điển sản phẩm để trống cho đến khi có nguồn. Test dùng một cặp từ nằm trong fixture, không đưa cặp đó vào từ điển phát hành nếu nguồn chưa được duyệt.

Xong khi: hai chỗ sai trong fixture, duyệt một chỗ, chỗ kia và mọi câu khác giữ nguyên; không duyệt thì file tải về không đổi các chỗ đó.

File: `backend/app/engine/fixer.py`, `backend/app/engine/analyzer.py`, `backend/app/main.py`, `backend/app/standards/spelling.py`, `backend/tests/test_spelling.py`, `frontend/src/app/page.tsx`.

### `pdf-paste`

Owner: implementer. Thư viện PDF: devops không thêm hộp; security-auditor duyệt trước khi ghi vào `requirements.txt`. Frontend-engineer chỉ nút và ô dán.

Dán chữ: nếu clipboard có file thì giữ hành vi hiện tại. Nếu chỉ có chữ, `POST /api/analyze` nhận `pasted_text` (không kèm file; cả hai thì 400). Giới hạn độ dài, không log. Kết quả ghi `input_kind=paste`. Chỉ chạy luật trên chữ (quốc hiệu nếu có chuỗi, ngày, khoảng trắng, sau này chính tả). Không kết luận đạt thể thức trang. Không bọc chữ vào trang giả rồi báo lề đúng.

PDF: chuyển hoặc đọc chữ trên server của mình. Không dùng LibreOffice để chia trang. Không dùng LibreOffice để chuyển PDF trừ khi Khánh chấp nhận riêng. Layout PDF không được tuyên bố khớp Word. Kết quả cùng kiểu `input_kind` với các luật trang tắt, một cảnh báo nói rõ phần trang chưa kiểm. Thư viện ghim version, có lý do trong commit.

Xong khi: dán tệp `.docx` vẫn analyze như cũ; dán một câu có ngày sai thì có lỗi ngày và không có lỗi lề; PDF không có thư viện đã duyệt thì task dừng, không cài tạm.

File: `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/requirements.txt` (chỉ sau khi duyệt), `backend/tests/test_inputs.py`, `frontend/src/app/page.tsx`.

### `word-comments`

Owner: implementer.

Khi form `comments=1`, file trả về thêm chú thích Word tại offset đã có. Nội dung chú thích là `title`, `message`, `current_value`, `expected_value`, `reference` của chính issue. Issue không có `paragraph_index` gắn một chú thích ở đoạn đầu, không bịa neo. Không đổi `run.text` ngoài các luật định dạng người dùng đã chọn. Ưu tiên OOXML có sẵn, không thêm thư viện. Cần thư viện thì dừng và hỏi.

Xong khi: fix chỉ với `comments=1` và không chọn luật định dạng thì mọi đoạn giữ nguyên chữ và có chú thích; số chú thích khớp số issue có đoạn.

File: `backend/app/engine/comments.py`, `backend/app/engine/fixer.py`, `backend/app/main.py`, `backend/tests/test_comments.py`, `frontend/src/app/page.tsx` (một ô chọn).

### `agency-profile`

Owner: frontend-engineer cho ô nhập và chỗ lưu; implementer cho cách analyzer dùng tên. Đề xuất của planner: lưu trên trình duyệt, khóa `vanban-agency-profile`, gồm tên cơ quan, tên viết tắt, địa danh. Không tài khoản, không PostgreSQL, không log. Gửi kèm form analyze và fix chỉ khi người dùng đã nhập.

Analyzer dùng tên đó làm giá trị mong đợi của vai `issuing_agency` và địa danh. Ô trống thì bỏ qua so tên, vẫn kiểm tra hình thức nếu luật không cần tên riêng. Không điền tên vào văn bản khi fix.

Xong khi: hồ sơ trống không tạo lỗi "sai tên cơ quan"; hồ sơ có tên, đoạn cơ quan khác tên, thì một cảnh báo; fix không thay đoạn đó; đổi máy hoặc xóa localStorage thì hồ sơ mất và không còn trên server.

File: `frontend/src/app/page.tsx`, có thể `frontend/src/lib/agency-profile.ts`, `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_roles.py`.

### `samples-tips`

Owner: designer chỉ chỗ đặt trên trang trống; frontend-engineer gắn. Implementer tạo tệp mẫu bằng python-docx, nội dung giả, không phải văn bản thật của người dùng, không lấy từ phần mềm khác.

Trang chưa có tệp thêm cách mở mẫu. Không viết bài hướng dẫn. Một dòng trạng thái rỗng là đủ, đúng sở thích giao diện.

Xong khi: mở một mẫu thì chạy analyze như tệp tải lên; trong repo không có văn bản thật; không thêm đoạn giải thích trên trang kết quả.

File: `frontend/public/samples/` (vài `.docx` nhỏ), `frontend/src/app/page.tsx`, script tạo mẫu có thể là `backend/tests/fixtures/build_samples.py` nếu cần tái tạo.

## P2

Chỉ liệt kê. Cần hướng sản phẩm. Không task, không file mã, không triển khai.

- OCR ảnh và PDF quét. Cần biết chạy ở đâu trên server của mình và sai đến mức nào thì vẫn hiện cho người dùng.
- Mẫu theo kỳ, văn bản định kỳ, tạo hàng loạt từ Excel. Cần biết mẫu nào và tệp Excel có được giữ không.
- Sổ văn bản. Cần biết sổ của ai, lưu ở đâu. Đụng PostgreSQL qua FastAPI, Alembic, SQLAlchemy. Không Prisma trong Next.
- Khóa bản phát hành, hình mờ, chống sao chép. Cần mối đe dọa cụ thể.
- Chuẩn hóa bảng Excel. Cần loại bảng và kết quả mong muốn.
- AI trả phí. Đã chốt là không gửi chữ ra ngoài trừ khi Khánh yêu cầu. Cần nhà cung cấp và cách người dùng đồng ý từng tệp.
- Tài khoản và cấp phép. Cần ai đăng nhập và bán gì.
- Add-in Word. Khác ứng dụng web hiện tại. Cần hình thức cài.

## Commands

```
cd backend && python3 -m pytest -q
cd frontend && npx tsc --noEmit
cd frontend && npm run build
docker compose up --build
```

Frontend không có ESLint. Không thêm linter trong các task của spec này.

## Project structure

- `backend/app/engine/` — analyzer, fixer, models, pagination, sau này roles và comments.
- `backend/app/standards/` — một module một bộ quy chuẩn, cộng bảng hiệu lực và từ điển khi tới P1.
- `backend/tests/` — pytest.
- `frontend/src/app/page.tsx` — trang làm việc.
- `frontend/src/components/document-preview.tsx` — một tờ A4.
- `frontend/src/lib/read-docx.ts` — đọc `word/document.xml` trên trình duyệt.
- `docs/specs/`, `docs/plans/`, `docs/decisions/`.

## Code style

Tên biến, id quy chuẩn, commit: tiếng Anh. Câu người dùng thấy: tiếng Việt.

Bộ quy chuẩn mới chỉ ghi đè qua dữ liệu, ví dụ hình dạng (số thật điền lúc triển khai, từ điều khoản đã đối chiếu):

```python
DANG_HD05 = inherit(
    ND30_2020,
    id="dang_hd05_2026",
    short_name="HD 05-HD/VPTW",
    reference="Hướng dẫn 05-HD/VPTW ngày 27/5/2026",
    requires_national_motto=False,
)
```

Engine không khai báo `14` hay `30` làm ngưỡng. Ngưỡng đọc từ `DocumentStandard`.

## Testing strategy

Pytest cho luật và fixer. Mỗi số pháp luật xuất hiện trong assert hoặc trong hằng số mà assert so sánh, kèm câu trích trong module chuẩn. Fixture là văn bản giả.

Giao diện: `tsc --noEmit`, rồi verifier mở trang thật. Desktop trước, rồi bề rộng dưới 1024px cho trang xếp dọc.

Không cần phủ hết OCR hay sổ văn bản. Các mục đó nằm ngoài V1.

## Boundaries

Luôn làm:

- Test trước khi sửa hành vi đã có test.
- Trích điều khoản cạnh thông số mới.
- Giữ offset và màu tô đã chốt.
- Sửa định dạng mà không đổi chữ, ngoài ba luật cũ khi được chọn và ngoài chính tả khi người dùng duyệt từng chỗ.

Hỏi trước:

- Đổi hoặc thêm thông tư BQP.
- Thêm thư viện, nhất là đọc PDF.
- Nguồn từ điển.
- PostgreSQL, tài khoản, gửi chữ sang dịch vụ ngoài.
- Ghi đè số đang có trong `nd30_2020.py` khi thấy lệch với luật.

Không làm:

- Chép mã, JSON, từ điển, câu chữ giao diện của Văn bản Pro.
- Prisma trong Next.js.
- Chia trang bằng LibreOffice.
- Log hoặc lưu nội dung văn bản người dùng.
- Bịa nội dung thành phần bị thiếu.
- Coi P2 là việc của V1.
- Merge khi Khánh chưa đồng ý.

## Success criteria

- P0 đủ năm mục ở trên, hoặc mục BQP vẫn mở và mọi task mã đều không đụng `bqp.py`.
- Một công văn giả đủ thành phần, đúng giãn dòng, đúng số trang: không lỗi P0.
- Cùng tệp thiếu số ký hiệu và giãn dòng 2.0: đúng các lỗi đó, tô đúng đoạn, fixer không thêm số ký hiệu và không đổi câu thân khi sửa giãn dòng.
- Người dùng bấm xem bản sửa và thấy hai tờ A4.
- `pytest -q` và `tsc --noEmit` đạt trên các task đã làm.

## Out of scope

P2 ở mục riêng. Trong P0 còn để ngoài: vẽ đầu trang lên tờ A4, đọc chữ trong bảng, kiểm tra dấu đỏ, kiểm tra độ mật và độ khẩn, tên cơ quan và trích yếu ở mức bắt buộc, sửa ba luật cũ đang đổi ký tự.

## Quyết định cho Khánh

1. Thông tư Bộ Quốc phòng, chưa chọn. Mã đang dùng Thông tư 183/2020/TT-BQP (`bqp_183_2020`). Ghi chú cạnh tranh nói màn Settings của Văn bản Pro chọn Thông tư 68/2023/TT-BQP ngày 25/9/2023 (Quy chế công tác văn thư trong Bộ Quốc phòng). Việc lập kế hoạch này không xác nhận 68 thay thế 183. Chọn một: giữ 183; thay bằng 68; giữ 183 và thêm 68 thành bộ thứ ba. Trước khi chọn, không sửa chuẩn BQP.

2. Xác nhận ba văn bản P1 trước khi ghi thông số. Đảng: Hướng dẫn 05-HD/VPTW ngày 27/5/2026. Mặt trận: Quyết định 207/QĐ-MTTW-BTT ngày 29/8/2025. Đoàn: Hướng dẫn 29-HD/TWĐTN-VP, cần chốt bản vì nguồn công khai lệch ngày. Nếu ý Khánh là văn bản khác, ghi số và ngày.

3. Nguồn từ điển chính tả được phép dùng. Chưa chọn. Không lấy danh sách của Văn bản Pro. Cơ chế duyệt từng chỗ đã nằm trong spec; danh sách từ để trống đến khi có nguồn.

4. Hồ sơ cơ quan, đề xuất lưu trên trình duyệt, không lên server. Khánh gật hoặc bảo chuyển thành việc tài khoản ở P2.

5. Gợi ý trong app, đề xuất chỉ văn bản mẫu và một dòng trạng thái rỗng, không bài hướng dẫn. Khánh nói nếu muốn bài dài hơn.
