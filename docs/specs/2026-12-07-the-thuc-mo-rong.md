# Spec: Mở rộng kiểm tra thể thức — V1

Trạng thái: Khánh Trần đã chốt năm quyết định ngày 2026-12-07. Tài liệu này không triển khai tính năng.

Ngày: 2026-12-07, cập nhật cùng ngày sau quyết định. Nhánh tài liệu so với `feat/docker-compose` (đã gồm PR #1 và #2).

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

Khánh chốt thêm, cùng ngày:

- Bộ quân sự dùng Thông tư 68/2023/TT-BQP, thay Thông tư 183/2020/TT-BQP trong kế hoạch. Số liệu chỉ ghi sau khi đối chiếu bản gốc. Không bịa số điều.
- Ba bộ P1 là Hướng dẫn 05-HD/VPTW, Quyết định 207/QĐ-MTTW-BTT, Hướng dẫn 29-HD/TWĐTN-VP. Mặt trận và Đảng đã có bảng thông số từ bản gốc. Đoàn vẫn chờ bản gốc.
- Chính tả dùng từ điển của dự án, một danh sách từ nằm trong repo, làm sau P1. Không phụ thuộc từ điển bên ngoài.
- Hồ sơ cơ quan của người đã đăng nhập nằm trên server. Khách lưu IndexedDB. Có đăng nhập tối thiểu và bước đưa hồ sơ khách vào tài khoản khi người dùng chọn. Việc này cuối P1, trước các mục P2 còn mở.
- Gợi ý trong app: văn bản mẫu và một dòng trạng thái rỗng. Không có bài hướng dẫn.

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
| `bqp-circular` | Thay bộ 183 bằng Thông tư 68/2023/TT-BQP | Bản thông tư gốc trước khi giữ hoặc sửa số |
| `side-by-side` | Trang gốc cạnh trang đã sửa | API `/api/fix` và `/api/analyze` hiện có |
| `rule-packs` | QĐ 207 và HD 05 đã có số; HD 29 vẫn chờ bản gốc | `component-roles` |
| `legal-warnings` | Cảnh báo dẫn chiếu hết hiệu lực, tên cơ quan cũ | Bản gốc của từng dòng dữ liệu |
| `pdf-paste` | PDF và dán chữ | Duyệt thư viện PDF trước khi thêm |
| `word-comments` | Xuất lỗi thành chú thích Word | Offset hiện có |
| `agency-profile` | Hồ sơ khách (IndexedDB), đăng nhập tối thiểu, hồ sơ trên server | `component-roles`. Cuối P1, trước P2 |
| `samples-tips` | Vài tệp mẫu và một dòng trạng thái rỗng | — |
| `spelling` | Từ điển do dự án giữ trong repo, duyệt từng chỗ | Sau P1. Không chờ từ điển ngoài |

Thứ tự P0: `component-roles` → `line-spacing` → `page-numbers`. Ba task này sửa `analyzer.py` và `fixer.py`, làm tuần tự, và không sửa `bqp.py`. `bqp-circular` là task P0 riêng: chỉ chạy khi có bản Thông tư 68 gốc, không chặn ba task trên. `side-by-side` làm sau spec ngắn của designer; phần khung hai tờ có thể song song với giãn dòng vì không cần luật mới để vẽ hai tờ. Nhãn nhóm "Thành phần" trên giao diện chờ field category mới.

P1 làm sau khi P0 được duyệt và `component-roles` đã vào mã. `rule-packs` của Mặt trận và Đảng dùng bảng ở dưới; Đoàn không có số cho đến khi có bản gốc. Ba cỡ lệch của QĐ 207 nhận cả hai nguồn, theo quyết định của Khánh ngày 07/12/2026. Ký hiệu TB và CL của HD 05 vẫn để trống. Trong P1, `legal-warnings`, `word-comments`, `samples-tips` không chung file với nhau thì làm song song. Hồ sơ khách trên IndexedDB làm sau `component-roles`. Đăng nhập và hồ sơ server là task cuối P1. `pdf-paste` sau khi security-auditor chấp nhận thư viện PDF; dán chữ không cần thư viện đó. `spelling` không nằm trong P1.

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

Owner: implementer. Review test: test-engineer. Security-auditor không bắt buộc vì không thêm lối vào mới.

Khánh đã chọn bộ quân sự là Thông tư 68/2023/TT-BQP, thay Thông tư 183/2020/TT-BQP. Id mới `bqp_68_2023`. Id `bqp_183_2020` rời `STANDARDS_REGISTRY`. Sửa mã của việc này là một PR code riêng, không phải PR tài liệu này.

Ghi chú khi đọc bản Thông tư 68: văn bản không nhắc Thông tư 183/2020/TT-BQP, và câu thay thế đang thấy là Thông tư 22/2021/TT-BQP. PR code phải chép đúng câu đó từ bản gốc trước khi ghi vào module. PR tài liệu không điền số của Thông tư 68 vào `bqp.py`.

Di chuyển lời trích và id ở các chỗ đang gắn 183:

- `backend/app/standards/bqp.py` (id, tên, tên ngắn, reference, câu mô tả, comment đầu file)
- `backend/app/standards/__init__.py` (khóa registry theo id)
- `frontend/src/app/page.tsx`, danh sách `FALLBACK_STANDARDS`
- `AGENTS.md`, câu mở đầu

`POST /api/analyze` và `POST /api/fix` nhận `standard_id=bqp_183_2020` thì trả 400 và nói id thay bằng `bqp_68_2023`. Không ánh xạ thầm sang bộ mới. Test hiện không gọi id cũ; task thêm test cho 400.

Các số dưới đây đang nằm trong `bqp.py` với lời trích 183. Chúng chưa phải quy định của Thông tư 68. Giữ, sửa, hoặc bỏ từng trường chỉ sau khi đọc trên bản thông tư gốc. Không bịa số điều. Không lấy số từ bài tóm tắt hay từ phần mềm khác. Task dừng nếu gói việc chưa có bản gốc: không được đổi nhãn thành 68 trong khi số vẫn là số của 183.

- Khổ giấy 210 mm × 297 mm, dung sai 2 mm
- Lề trên và dưới 20–25 mm, mặc định 20 mm; lề trái 30–35 mm, mặc định 30 mm; lề phải 15–20 mm, mặc định 15 mm
- Phông Times New Roman
- Cỡ chữ thân tối thiểu 14 pt, tối đa 14 pt, mặc định 14 pt. Module NĐ 30 đang để thân 13–14 pt. Mức 14 pt cố định là khác biệt đang ghi dưới lời trích 183, không mang sang 68 nếu bản gốc không nói vậy
- Giãn dòng tối thiểu 1.0, tối đa 1.5, mặc định 1.15. Engine hiện chưa đọc các trường này
- Khoảng sau đoạn tối thiểu 6 pt, mặc định 6 pt
- Thụt dòng đầu 10–12.7 mm, mặc định 12.7 mm
- Câu mô tả đang ghi cỡ chữ nội dung 14 pt
- Quốc hiệu và tiêu ngữ: `bqp.py` không ghi đè, đang dùng mặc định của `DocumentStandard`. Bản gốc phải cho biết hai câu đó còn đúng với văn bản quân sự hay không

Luật thành phần P0 (quốc hiệu, số ký hiệu, nơi nhận, chữ ký, số trang) khi chạy với bộ 68 cũng chờ cùng bản gốc. Không giả định 68 dùng cùng vị trí và cùng cỡ với NĐ 30.

Bản gốc có nói 68 thay thế 183 hay không thì chỉ ghi sau khi đọc đúng câu đó. Chưa đưa 183 vào bảng cảnh báo hiệu lực.

Xong khi: select và API chỉ còn `bqp_68_2023`; id cũ trả 400; mỗi số còn trong module có dòng trích chép từ bản gốc, hoặc trường đó không được mô tả là quy định của 68. Không có số điều nào thiếu trong bản gốc.

File: `backend/app/standards/bqp.py`, `backend/app/standards/__init__.py`, `frontend/src/app/page.tsx`, `AGENTS.md`, `backend/tests/test_standards_bqp.py`.

P0 vai đoạn, giãn dòng và số trang không sửa `bqp.py` và không chờ task này.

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

Owner: implementer viết module và test. Test-engineer soi test có trích đúng số. Frontend-engineer chỉ sửa chữ trên select. PR tài liệu này không viết luật vào engine.

Ba bộ là module Python kế thừa `ND30_2020`, chỉ ghi đè trường có trích dẫn. Trích đầy đủ hơn nằm ở `docs/sources/`. Không lấy câu chữ từ phần mềm khác.

#### Mặt trận — Quyết định 207/QĐ-MTTW-BTT ngày 29/8/2025

Ban Thường trực Ủy ban Trung ương MTTQ Việt Nam. Có hiệu lực từ ngày ký. Điều 2 thay Quyết định 2260/QĐ-MTTW-BTT ngày 05/11/2018. Phạm vi: Ủy ban MTTQ các cấp (Điều 1).

Khác NĐ 30 ở những điểm đã đọc được, không chờ chọn:

| Thành phần | Giá trị ghi đè | Nguồn |
|---|---|---|
| Lề trái | 28–35 mm (trên, dưới 20–25; phải 15–20, cùng khoảng NĐ 30) | Điều 17 khoản 3 |
| Tên cơ quan ban hành | In hoa, cỡ 14, đứng, đậm; đường kẻ dưới dài bằng dòng chữ, không dùng underline | Điều 18 khoản 2.2 |
| Tên loại | In hoa, cỡ 15 hoặc 16, đứng, đậm | Điều 18 khoản 5.3 |
| Số văn bản | Từ 01 cho mỗi loại, liên tục trong một nhiệm kỳ Đại hội; con số in đậm; dưới 10 thêm 0 | Điều 18 khoản 3.1 và 3.3 |
| Cỡ số, ký hiệu | 13 hoặc 14 đều đạt. Khánh chốt ngày 07/12/2026: nhận cả lời văn và Phụ lục III | Điều 18 khoản 3.3 ghi 13; Phụ lục III ghi 14 |
| Số trang | Chữ số Ả Rập, đứng, giữa chiều ngang, trong phần lề dưới. Có thể hiện từ trang 1 hoặc từ trang 2. Cỡ 13 hoặc 14 đều đạt, cùng quyết định 07/12/2026 | Điều 17 khoản 5 ghi 13–14; Phụ lục III ghi 14 |
| Khối liên hệ công văn | Cỡ 11 hoặc 12 đều đạt, cùng quyết định 07/12/2026 | Điều 18 khoản 13 ghi 11–12; Phụ lục III ghi 11 |
| Ký hiệu cơ quan | MTTW cho Trung ương, MTTQ cho địa phương, rồi UB, BTT, VP… Ví dụ `Số: 12/HD-MTTW-BTT` | Điều 18 khoản 3.2 |
| Quyền hạn ký | TM., Q., KT., TL., TUQ. Dòng quyền hạn in hoa, cỡ 14, đứng, không đậm | Điều 18 khoản 7 |
| Nơi nhận | Nhãn cỡ 12, nghiêng, đậm; danh sách cỡ 11 | Điều 18 khoản 9.2 |

Ký hiệu tên loại theo Phụ lục V, không dùng bảng của NĐ 30: QĐ, QĐi (quy định ban hành trực tiếp), TT, HD, TB, TTr, NQ, KH, CT (chương trình công tác), BB, BC, ĐA, DA, SL, GT, GM, QC, QCPH. Công văn không dùng ký hiệu thể loại. PL V in `/ĐA` không có gạch cuối; ghi nhận lỗi in, không suy ra thêm ký hiệu.

Nội dung vẫn cỡ 14, thụt 1,27 cm, cách đoạn 6 pt, giãn dòng từ single đến 1,5. Quốc hiệu 13 hoặc 14, đậm; tiêu ngữ cỡ 14, đậm. Phông Times New Roman.

Ba dòng cỡ chữ ở bảng trên là quyết định của chủ dự án ngày 07/12/2026, không phải chỗ còn mở. Khi P1 được code sau này: kiểm tra nhận hợp của hai nguồn, văn bản khớp lời văn hoặc khớp Phụ lục III thì không lỗi. Fixer chỉ sửa trường không khớp nguồn nào, và khi sửa thì đặt đúng một giá trị của Phụ lục III: cỡ số ký hiệu 14, cỡ số trang 14, cỡ khối liên hệ 11. Trường đã khớp một trong hai nguồn thì fixer không đổi. PR này không viết luật đó.

#### Đảng — Quyết định 399-QĐ/TW ngày 09/01/2026 và Hướng dẫn 05-HD/VPTW ngày 27/5/2026

QĐ 399 của Ban Bí thư quy định thể loại, thẩm quyền và thành phần thể thức. Điều 19 giao Văn phòng Trung ương hướng dẫn kỹ thuật. HD 05 là hướng dẫn đó, hiệu lực từ ngày ký, Phần III mục 1 thay Hướng dẫn 36-HD/VPTW ngày 04/3/2018. QĐ 399 không có số lề, cỡ chữ hay giãn dòng. Mọi số trình bày lấy từ HD 05.

Thành phần bắt buộc, Điều 15 QĐ 399, chín mục: tiêu đề "ĐẢNG CỘNG SẢN VIỆT NAM"; tên cơ quan; số và ký hiệu; địa danh và ngày; tên loại và trích yếu; nội dung; quyền hạn, chức vụ, họ tên và chữ ký; dấu; nơi nhận. Không có quốc hiệu và tiêu ngữ. Thành phần thêm, Điều 16, do người ký quyết định: phụ lục, dấu mật, dấu khẩn, chỉ dẫn lưu hành hoặc dự thảo, ký hiệu người soạn và số bản, thông tin liên hệ.

Khác NĐ 30 ở những điểm HD 05 đã nêu:

| Thành phần | Giá trị ghi đè | Nguồn HD 05 |
|---|---|---|
| Tiêu đề | "ĐẢNG CỘNG SẢN VIỆT NAM", in hoa, cỡ 15, đứng, đậm; kẻ ngang dài bằng tiêu đề | Mục I.1.2 |
| Tên cơ quan | In hoa, cỡ 14, đứng, đậm; dưới có dấu `*`, không kẻ gạch | Mục I.2.2 |
| Lề mặt trước | Trên 20 mm, dưới 20 mm, trái 30 mm, phải 15 mm, cố định. Mặt sau khi in hai mặt: trái 15, phải 30 | Mục IV.4.1 và IV.4.2 |
| Số, ký hiệu | Dạng `Số 127-QĐ/TW`: gạch nối giữa số và ký hiệu, không có dấu hai chấm sau "Số"; cỡ 14, đứng. Số từ 01 theo từng loại trong một nhiệm kỳ cấp ủy | Mục I.3.1.1 và I.3.2 |
| Tên loại | In hoa, cỡ 15–16, đứng, đậm. Công văn không ghi tên loại | Mục I.5 |
| Trích yếu | Cỡ 14–15, đứng, đậm; dưới có `-----` | Mục I.5.2.1 |
| Nội dung | Căn đều hai lề, cỡ 14–15, thụt khoảng 10 mm, cách đoạn tối thiểu 6 pt, giãn dòng Exactly 18–22 pt | Mục I.6.2.2 |
| Quyền hạn ký | T/M, K/T, T/L, có gạch chéo. Dòng quyền hạn cỡ 14, đậm. Chức vụ cỡ 14, không đậm. Không ghi quân hàm | Mục I.7 |
| Nơi nhận | Nhãn cỡ 14, đứng, có gạch chân. Danh sách cỡ 12 | Mục I.9.2 |
| Số trang | Cỡ 14, đứng, giữa, cách mép trên 10 mm, không hiện trang 1 | Mục IV.5 |
| Dấu bản sao giấy | Khung 80×50 mm, mực đỏ; dòng tiêu đề cỡ 13, đậm | Phụ lục 3 |

Ký hiệu HD 05 nêu rõ: Quyết định và Quy định cùng là QĐ; Chỉ thị CT; Chương trình CTr; Thông tri TT; Tờ trình TTr. Bản sao dùng BS. Không có bảng viết tắt đầy đủ cho mọi tên loại.

Danh mục thể loại và thẩm quyền nằm trong QĐ 399 Điều 5–13. P1 ghi danh mục đó vào module. Chưa báo "sai thẩm quyền": nhận diện chủ thể ký chưa đủ chắc để gắn lỗi.

Quân ủy Trung ương và Đảng ủy Công an Trung ương được HD 05, Phần III mục 2, cho phép cụ thể hóa riêng. Bản cụ thể hóa chưa có trong gói nguồn. Bộ Đảng không áp các điểm đó.

#### Đoàn — Hướng dẫn 29-HD/TWĐTN-VP

Chưa có bản gốc trong gói Khánh gửi. Không ghi lề, cỡ chữ, câu tiêu đề, ngày ban hành. Module chưa được tạo cho đến khi có file. Không điền số từ nguồn khác.

#### Còn để trống

HD 05 không liệt kê hết ký hiệu tên loại. TB và CL để trống: TB có thể là Thông báo hoặc Tuyên bố, CL có thể là Cương lĩnh hoặc Chiến lược. Không suy bảng còn lại thành luật. Ký hiệu năm cặp đã nêu ở trên thì được dùng.

Xong khi: module Mặt trận và Đảng ghi đúng các dòng đã chốt, kể cả hợp hai cỡ của QĐ 207; test có một trường lệch cả hai nguồn thì fixer đặt giá trị Phụ lục III, và một trường khớp lời văn thì fixer không đổi; TB và CL không có ký hiệu trong module; không có file Đoàn mang số; `GET /api/standards` trả hai id mới cùng hai bộ cũ.

File: `backend/app/standards/base.py`, `dang_hd05.py`, `mat_tran_qd207.py`, `__init__.py`, `backend/tests/test_standards_packs.py`, `frontend/src/app/page.tsx` (chỉ fallback). Không tạo `doan_hd29.py` trong task này.

### `legal-warnings`

Owner: implementer. Security-auditor không bắt buộc trừ khi dữ liệu người dùng bị ghi. Test-engineer review phủ.

Bảng nhỏ do dự án lập: mã trích dẫn đã bị thay, tên cơ quan cũ. Mỗi dòng có văn bản nguồn. Không nhập danh sách từ phần mềm khác. Không có dòng nào thì không cảnh báo. Trích dẫn lạ thì im lặng, tránh báo oan.

Mức cảnh báo, `auto_fixable` false. Fixer không đổi tên cơ quan và không đổi câu trích dẫn. Đó là đổi chữ.

Một dòng sản phẩm chỉ được thêm khi điều khoản thay thế được đọc trên bản gốc. Ba dòng sau đã có câu trong bản Khánh gửi, task được phép ghi:

- Quyết định 2260/QĐ-MTTW-BTT ngày 05/11/2018, thay bằng Quyết định 207/QĐ-MTTW-BTT, Điều 2.
- Hướng dẫn 36-HD/VPTW ngày 04/3/2018, thay bằng Hướng dẫn 05-HD/VPTW, Phần III mục 1. QĐ 207 dẫn ngày khác cho cùng số hiệu 36; không gộp hai ngày thành một dòng.
- Quyết định 66-QĐ/TW ngày 06/02/2017 và Quyết định 223-QĐ/TW ngày 06/3/2020, thay bằng Quyết định 399-QĐ/TW, Điều 18 khoản 2.

Không lấy thêm dòng từ nguồn thứ cấp. Ngoài các dòng này, bảng có thể để trống.

Xong khi: test với một dòng fixture tạo một cảnh báo đúng offset câu trích; fix không đổi câu đó; trích dẫn không có trong bảng thì không có issue.

File: `backend/app/standards/legal_effect.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_legal_effect.py`.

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

Pha: cuối P1, sau `component-roles`, trước mọi mục P2. Đăng nhập tối thiểu và hồ sơ trên server được kéo ra khỏi mục P2 "tài khoản và cấp phép". Cấp phép và bán hàng vẫn ở P2. Khách không chờ tài khoản: IndexedDB làm được trước task đăng nhập.

Owner: implementer cho API, schema, analyzer. Frontend-engineer cho ô nhập, IndexedDB và nút đưa hồ sơ vào tài khoản. Devops thêm Postgres vào `docker-compose.yml` ở task đăng nhập. Security-auditor review task đăng nhập trước khi merge. Test-engineer xem test phân quyền.

Hai chỗ lưu, cùng các trường tên:

- Khách, chưa có session: IndexedDB, database `vanban-checker`, object store `agency-profiles`. Không gửi hồ sơ lên server ngoài lúc analyze/fix đang chạy, và server không ghi các trường đó.
- Người đã đăng nhập: bảng Postgres qua FastAPI, SQLAlchemy 2.0, migration Alembic. Next.js không dùng Prisma và không nối Postgres.

Một người dùng có nhiều hồ sơ. Hồ sơ khách cũng là một danh sách. Analyzer dùng tên cơ quan, tên viết tắt và địa danh của hồ sơ đang chọn làm giá trị mong đợi của vai `issuing_agency` và địa danh. Ô trống thì bỏ qua so tên. Fixer không điền tên vào văn bản.

Model, tên cột tiếng Anh:

- `users`: `id` UUID khóa chính, `email` duy nhất, `password_hash`, `created_at`.
- `sessions`: `id` UUID, `user_id` khóa ngoại, `token_hash`, `expires_at`, `created_at`. Cookie `vanban_session` httpOnly, Secure khi chạy production, SameSite Lax. Bảng chỉ giữ hash của token.
- `agency_profiles`: `id` UUID, `user_id` khóa ngoại xóa theo user, `display_name`, `agency_name`, `agency_abbrev`, `place_name`, `created_at`, `updated_at`.

Giới hạn do planner đặt cho validate, chưa phải quy định pháp luật: email tối đa 254 ký tự; mật khẩu 8–128 ký tự; `display_name`, `agency_name`, `place_name` tối đa 200; `agency_abbrev` tối đa 50; tối đa 20 hồ sơ mỗi user; một lần import tối đa 20 hồ sơ. Từ chối ký tự điều khiển trong các tên.

API:

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `GET /api/agency-profiles`, `POST /api/agency-profiles`, `PATCH /api/agency-profiles/{id}`, `DELETE /api/agency-profiles/{id}` — đều đòi session
- `POST /api/agency-profiles/import` — body là danh sách hồ sơ khách, chỉ khi đã đăng nhập và người dùng bấm đưa vào tài khoản
- Analyze và fix: khách gửi ba chuỗi tên khi đã chọn hồ sơ. Người đăng nhập gửi `agency_profile_id`; server đọc dòng của đúng user đó. Có id thì bỏ qua chuỗi tên do client gửi kèm.

Đăng nhập xong, nếu IndexedDB còn hồ sơ, trang hỏi một lần. Không tự import. Sau import thành công, bản trên máy giữ nguyên trừ khi người dùng chọn xóa.

Điểm security-auditor phải xem:

- Mọi câu query hồ sơ có `user_id` của session. Id của người khác hoặc id không có trả 404, cùng một kiểu lỗi.
- Không nhận `user_id` từ body.
- Validate độ dài và ký tự như trên, trước khi ghi.
- Không log mật khẩu, token, nội dung văn bản. Hồ sơ không chứa câu của văn bản.
- Cookie auth: auditor chốt cách chống CSRF trước khi merge. Plan để SameSite Lax làm mốc, chưa coi là đủ.
- Thư viện băm mật khẩu: implementer đề xuất một gói, ghim version, auditor chấp nhận rồi mới sửa `requirements.txt`. Không lưu mật khẩu dạng đọc được.
- CORS giữ danh sách origin tường minh; `allow_credentials` đã bật trong `main.py`, không nới thành mọi origin.
- Import không ghi đè hồ sơ server có cùng id của người khác. Id khách là id local, server cấp id mới.

Xong khi: khách tạo hồ sơ, tải lại trang vẫn còn, server không có dòng đó; user A không đọc được hồ sơ user B; import chỉ chạy sau cú bấm và tạo dòng của A; hồ sơ trống không báo sai tên; tên lệch thì một cảnh báo; fix không thay tên trong file.

File: `backend/app/models/` (user, session, agency profile), `backend/alembic/`, `backend/app/main.py` hoặc router `backend/app/auth.py` và `backend/app/agency_profiles.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_auth.py`, `backend/tests/test_agency_profiles.py`, `docker-compose.yml`, `frontend/src/lib/agency-profile.ts`, `frontend/src/app/page.tsx`.

### `samples-tips`

Đã chốt: văn bản mẫu và một dòng trạng thái rỗng. Không bài hướng dẫn.

Owner: designer chỉ chỗ đặt trên trang trống; frontend-engineer gắn. Implementer tạo tệp mẫu bằng python-docx, nội dung giả, không phải văn bản thật của người dùng, không lấy từ phần mềm khác.

Trang chưa có tệp thêm cách mở mẫu. Một dòng trạng thái rỗng là đủ.

Xong khi: mở một mẫu thì chạy analyze như tệp tải lên; trong repo không có văn bản thật; không thêm đoạn giải thích trên trang kết quả.

File: `frontend/public/samples/` (vài `.docx` nhỏ), `frontend/src/app/page.tsx`, script tạo mẫu có thể là `backend/tests/fixtures/build_samples.py` nếu cần tái tạo.

## Sau P1 — từ điển của dự án

Không thuộc P1. Làm sau khi P1 xong, trước hoặc xen với các mục P2 còn chờ hướng. Không phụ thuộc từ điển bên ngoài.

Owner: implementer. Test-engineer. Security-auditor chỉ để xác nhận danh sách từ và request không bị ghi log nội dung văn bản.

Danh sách từ là của dự án, file trong repo, ví dụ `backend/app/standards/spelling_words.py`. Người làm dự án sửa file đó bằng commit. Không tải danh sách lúc chạy, không nhúng danh sách của phần mềm khác.

Cơ chế: issue `spelling`, severity warning, `auto_fixable` false, có offset. Ô chọn theo từng issue, không theo `rule_id`. `POST /api/fix` nhận danh sách thay thế đã duyệt (`paragraph_index`, `start`, `end`, `text`). Không gửi trường này thì không sửa chính tả. Nút "Sửa và tải về" của luật định dạng không nuốt các ô chính tả, vì `page.tsx` đang bật mọi `auto_fixable`.

Xong khi: hai chỗ trong fixture khớp từ điển, duyệt một chỗ thì chỗ kia và mọi câu khác giữ nguyên; không duyệt thì file tải về không đổi các chỗ đó.

File: `backend/app/standards/spelling_words.py`, `backend/app/engine/analyzer.py`, `backend/app/engine/fixer.py`, `backend/app/main.py`, `backend/tests/test_spelling.py`, `frontend/src/app/page.tsx`.

## P2

Chỉ liệt kê. Cần hướng sản phẩm. Không task, không file mã, không triển khai.

- OCR ảnh và PDF quét. Cần biết chạy ở đâu trên server của mình và sai đến mức nào thì vẫn hiện cho người dùng.
- Mẫu theo kỳ, văn bản định kỳ, tạo hàng loạt từ Excel. Cần biết mẫu nào và tệp Excel có được giữ không.
- Sổ văn bản. Cần biết sổ của ai và ai được xem. Bảng user xuất hiện từ cuối P1; sổ vẫn cần hướng riêng. Không Prisma trong Next.
- Khóa bản phát hành, hình mờ, chống sao chép. Cần mối đe dọa cụ thể.
- Chuẩn hóa bảng Excel. Cần loại bảng và kết quả mong muốn.
- AI trả phí. Đã chốt là không gửi chữ ra ngoài trừ khi Khánh yêu cầu. Cần nhà cung cấp và cách người dùng đồng ý từng tệp.
- Cấp phép và bán hàng. Đăng nhập tối thiểu và hồ sơ cơ quan đã nằm cuối P1. Phần còn lại cần biết bán gì.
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
- `backend/app/standards/` — một module một bộ quy chuẩn, bảng hiệu lực ở P1, danh sách từ chính tả sau P1.
- `backend/app/models/` và `backend/alembic/` — chỉ từ task đăng nhập cuối P1.
- `backend/tests/` — pytest.
- `frontend/src/app/page.tsx` — trang làm việc.
- `frontend/src/components/document-preview.tsx` — một tờ A4.
- `frontend/src/lib/read-docx.ts` — đọc `word/document.xml` trên trình duyệt.
- `docs/specs/`, `docs/plans/`, `docs/decisions/`, `docs/sources/` (trích thông số P1).

## Code style

Tên biến, id quy chuẩn, commit: tiếng Anh. Câu người dùng thấy: tiếng Việt.

Bộ quy chuẩn mới chỉ ghi đè qua dữ liệu, ví dụ hình dạng (số thật điền lúc triển khai, từ điều khoản đã đối chiếu):

```python
DANG_HD05 = inherit(
    ND30_2020,
    id="dang_hd05",
    short_name="HD 05-HD/VPTW",
    reference="Hướng dẫn 05-HD/VPTW ngày 27/5/2026, mục IV.4.1",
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

- Thêm thư viện, nhất là đọc PDF và gói băm mật khẩu.
- Gửi chữ sang dịch vụ ngoài.
- Thêm bảng ngoài `users`, `sessions`, `agency_profiles` ở cuối P1.
- Ghi đè số đang có trong `nd30_2020.py` khi thấy lệch với luật.
- Giữ hoặc sửa một số trong `bqp.py` khi bản Thông tư 68 gốc chưa có câu tương ứng.

Không làm:

- Chép mã, JSON, từ điển, câu chữ giao diện của Văn bản Pro.
- Prisma trong Next.js.
- Chia trang bằng LibreOffice.
- Log hoặc lưu nội dung văn bản người dùng.
- Bịa nội dung thành phần bị thiếu.
- Coi P2 là việc của V1.
- Merge khi Khánh chưa đồng ý.

## Success criteria

- P0 đủ vai đoạn, giãn dòng, số trang và hai tờ A4. Bộ 68 chỉ vào mã khi từng số còn lại đã có câu trích từ bản gốc; id 183 không còn được analyze.
- Một công văn giả đủ thành phần, đúng giãn dòng, đúng số trang: không lỗi P0.
- Cùng tệp thiếu số ký hiệu và giãn dòng 2.0: đúng các lỗi đó, tô đúng đoạn, fixer không thêm số ký hiệu và không đổi câu thân khi sửa giãn dòng.
- Người dùng bấm xem bản sửa và thấy hai tờ A4.
- `pytest -q` và `tsc --noEmit` đạt trên các task đã làm.

## Out of scope

P2 ở mục riêng. Trong P0 còn để ngoài: vẽ đầu trang lên tờ A4, đọc chữ trong bảng, kiểm tra dấu đỏ, kiểm tra độ mật và độ khẩn, tên cơ quan và trích yếu ở mức bắt buộc, sửa ba luật cũ đang đổi ký tự.

## Đã chốt

1. Bộ quân sự: Thông tư 68/2023/TT-BQP thay Thông tư 183/2020/TT-BQP. Số và số điều chỉ sau bản gốc.
2. Ba bộ P1 giữ đúng tên. Mặt trận và Đảng có bảng thông số. Đoàn chưa có bản gốc nên chưa có số.
3. Từ điển chính tả là danh sách của dự án trong repo, làm sau P1.
4. Hồ sơ người đăng nhập trên server; khách dùng IndexedDB; cuối P1 có đăng nhập tối thiểu và import khi người dùng chọn.
5. Văn bản mẫu và một dòng trạng thái rỗng. Không bài hướng dẫn.

Sửa mã Thông tư 68 là PR code riêng. PR này chỉ ghi chú rằng bản đã đọc không nhắc Thông tư 183 và đang thấy câu thay thế Thông tư 22/2021.

Còn chờ bản gốc: Hướng dẫn 29-HD/TWĐTN-VP.

Đã chốt thêm ngày 07/12/2026: ba cỡ lệch của QĐ 207 nhận cả lời văn và Phụ lục III. Fixer, khi P1 được làm, chỉ đưa trường không khớp nguồn nào về giá trị Phụ lục III.

Vẫn để trống: ký hiệu TB và CL của HD 05. Không lập bảng viết tắt đầy đủ bằng suy đoán.
