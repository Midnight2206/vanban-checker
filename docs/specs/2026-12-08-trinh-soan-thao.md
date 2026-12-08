# Spec: Sửa chữ trên tờ đang xem — V1

Trạng thái: chờ Khánh Trần duyệt. Tài liệu này không triển khai tính năng. Chưa có mã ứng dụng cho đến khi Khánh đồng ý spec và plan.

Ngày: 2026-12-08. Nhánh tài liệu tách từ `origin/main` tại `919fc78` (merge PR #20). Không đụng nhánh `cursor/spelling-dictionary-spec-cf55` hay PR #11. LibreOffice vẫn tạm dừng.

## Objective

Người soạn văn bản, trên máy tính, sửa được chính câu chữ của tệp `.docx` ngay trong ứng dụng web. Sửa xong thì tờ giấy và danh sách lỗi cập nhật theo bản vừa sửa, hoàn tác được, và tải được file `.docx`.

Việc này khác nút chuẩn hóa hiện có. `/api/fix` chỉ đổi định dạng theo quy chuẩn. Người dùng vẫn phải tự gõ số ký hiệu, tên người ký, chỗ chính tả, hoặc câu mà máy không được bịa.

Thành công của V1: bấm một cảnh báo đang gắn với một đoạn thì khung văn bản cuộn tới đoạn đó và mở ô sửa; gõ xong, đoạn khác và phần đậm/nghiêng không bị xóa; gọi lại `/api/analyze` bằng đúng hợp đồng hiện tại; hoàn tác đưa lại bản trước; tải về được file vừa sửa.

## Hiện trạng trên `919fc78`

Đã đọc mã ở commit đó.

- Trang làm việc là ba vùng cố định: sidebar, cột bước (`.step-column`), khung xem (`.viewer-sheet`). `.app-frame` cao `100dvh`, `overflow: hidden`. Trên desktop mỗi vùng chỉ có một thanh cuộn: cột bước, `.desk` (và khi đặt cạnh nhau thì `.sheet-scroll` của từng tờ), `.issue-scroll`. Dưới 1100px khung trang được phép cuộn; `.desk` cao `80vh`. Đây là bố cục đã merge ở PR #18. V1 không thêm thanh cuộn lồng bên trong tờ giấy.
- Ô xem trước đọc `word/document.xml` ở trình duyệt (`frontend/src/lib/read-docx.ts`). Đoạn con trực tiếp của `w:body` đánh số từ 1, cùng chỉ số với `Issue.paragraph_index`. Bảng là block riêng. Đoạn trong ô bảng gọi `readParagraph` với chỉ số `-1`, không nằm trong `doc.paragraphs` của python-docx. Đầu trang, chân trang, hộp chữ không được vẽ.
- Đoạn bị ngắt trang thì ô xem trước cắt run theo `from`/`to`. Chỉ số đoạn vẫn là chỉ số cả đoạn, không phải chỉ số của lát cắt.
- `POST /api/analyze` trả issue. Issue gắn đoạn thì `paragraph_index` từ 1, kèm `start`/`end` (null nghĩa là cả đoạn). Issue thiếu thành phần có `paragraph_index` null và `current_value` là `Không có`. Bấm một dòng lỗi đã cuộn tới `[data-issue]` hoặc `[data-spot]` trong `.desk`.
- `POST /api/fix` trả file `.docx` đã sửa định dạng. Trang tải blob đó, vẽ tờ «Sau chuẩn hóa», rồi gọi lại `/api/analyze` trên blob đó. Nút «Tải về» chỉ bật khi blob này có.
- `POST /api/normalize` trả JSON. `applied[].paragraph_index` đếm từ 0 trên `doc.paragraphs`. Chuỗi `warnings` không kèm chỉ số. Tab giữa dòng tạo đúng một cảnh báo `cần kiểm tra thủ công` và một mục `applied` kind `tab_kept`. Trang hiện không gọi endpoint này. Nút «Chuẩn hóa» trên cột bước gọi `/api/fix`.
- Fixer sửa chữ ở vài luật bằng cách gán `run.text`, không gán `paragraph.text`. Gán `paragraph.text` sẽ xóa run và định dạng.
- Trần tải lên 15 MB, chỉ nhận đuôi `.docx`. Không ghi log nội dung tệp, không lưu tệp lâu dài. Không gửi chữ ra dịch vụ bên ngoài.
- Compose trên `main` vẫn mặc định cổng 3000 và 8000. Máy Khánh chạy vanban-checker ở 4100/4101 vì 3000/8000/8080 thuộc quân lương. V1 không thêm cổng host và không sửa hai mặc định đó.
- Frontend chưa có TipTap, ProseMirror, Zustand hay TanStack Query. Backend là FastAPI và python-docx `1.1.2`.

## Đã chốt từ việc này

Giữ, không mở lại khi triển khai:

- Không đổi hành vi của `/api/analyze`, `/api/fix`, `/api/normalize`. Endpoint mới là đường riêng.
- Không gửi chữ văn bản ra dịch vụ bên ngoài. Không log nội dung sửa.
- Fixer hiện có vẫn chỉ đổi định dạng, trừ ba luật chữ đã có khi người dùng chọn luật đó.
- Không đụng LibreOffice, không đụng nhánh chính tả.
- Desktop trước. Mobile dùng được, không vỡ, không thêm lớp cuộn.
- Giao diện ít chữ. Chỉ thêm chữ khi là lỗi, trạng thái rỗng, hoặc cảnh báo từ chối lần sửa.

## Approaches

Ba hướng đã xét. Số liệu image lấy ngày 2026-12-08.

### A. Sửa từng đoạn hoặc ô trên tờ đang xem

Người dùng sửa chữ của một đoạn (hoặc một đoạn trong ô bảng) ngay trên trang A4. Trình duyệt gửi tệp hiện tại kèm danh sách sửa dạng chữ thuần. FastAPI dùng python-docx, chèn và xóa ký tự trên từng run, giữ `rPr`. Các phần không nằm trong các run đó không bị viết lại bằng API cấp cao của python-docx.

| Tiêu chí | Nhận định |
|---|---|
| Khớp Word | Cao với chữ trong đoạn và ô mà ô xem trước đã vẽ. Đậm, nghiêng, cỡ, phông của run được giữ vì không gán `paragraph.text`. Ảnh, tab, ngắt trong đoạn được giữ bằng cách từ chối lần sửa nào đè lên chúng. Đầu trang, chân trang, hộp chữ không sửa ở V1 nên XML của chúng không bị API này đụng. Lưu bằng python-docx vẫn viết lại gói zip, cùng mức với `/api/fix` hiện nay. Không phải trình Word. |
| Image và RAM | Không thêm image, không thêm service. Request giữ một `.docx` trong bộ nhớ, cùng trần 15 MB với analyze. |
| Bảo mật | Cùng cửa tải file đã có. Thêm trần kích thước JSON sửa. Chữ sửa là text, không parse HTML. Không URL ra ngoài. Không lưu file sau response. |
| Khối lượng việc | Một module Python, một route, ô sửa trong preview hiện có. Không thư viện mới. |
| Giấy phép | python-docx đang ghim `1.1.2`, giấy phép MIT. Không thêm gói. |

### B. Trình soạn thảo giàu chữ (TipTap / ProseMirror) và vòng docx

TipTap lõi là MIT, xây trên ProseMirror, cũng MIT. Lõi đó không đọc và không ghi `.docx`.

Gói chuyển đổi DOCX của Tiptap là gói Pro, trả phí, không nằm trong lõi MIT. Tài liệu của họ (ma trận tính năng và trang export DOCX, đọc 2026-12-08) nói vòng đi-về không giữ nguyên từng byte. Tab được nhập gần đúng và không được ghi lại ra DOCX. Tab stop và một số chiều cao dòng theo `px`/`pt` cũng hụt. API REST chuyển đổi của họ là dịch vụ bên ngoài, trừ khi mua bản cài trong nhà. Bản cài trong nhà vẫn là sản phẩm trả phí và vẫn mất tab.

Tự viết bộ map OOXML ↔ ProseMirror là một sản phẩm thứ hai. Khối đầu văn bản hành chính sống bằng tab, lề, và trường số trang. Những thứ đó là phần checker đang đo.

| Tiêu chí | Nhận định |
|---|---|
| Khớp Word | Thấp với tệp hành chính nếu dùng đường có sẵn. Mất tab ở chiều ghi ra là đủ để hỏng khối đầu. Tự viết mapper thì mất đầu trang, chân trang, field, hộp chữ. |
| Image và RAM | Editor MIT thêm một khối JS vào frontend. Vòng docx trung thực không có trong image hiện tại. Bản Pro trên mây gửi chữ ra ngoài, bị cấm. Bản trong nhà là dịch vụ riêng, chưa có số image trong repo này. |
| Bảo mật | Parse HTML hoặc JSON tài liệu rồi ghi OOXML là cửa mới. Đường mây bị cấm vì chữ rời máy. |
| Khối lượng việc | Phần editor là phần nhỏ. Phần vòng docx là phần lớn, và va với các luật thể thức đang có. |
| Giấy phép | Lõi MIT. Chuyển đổi DOCX là Pro, trả phí. |

### C. Nhúng ONLYOFFICE hoặc Collabora trong container riêng

ONLYOFFICE Document Server Community `10.0.0`, image `onlyoffice/documentserver`, linux/amd64, lớp nén 899.66 MB trên Docker Hub. GitHub `ONLYOFFICE/Docker-DocumentServer` ghi giấy phép GNU AGPL-3.0. Trang yêu cầu hệ thống của ONLYOFFICE Docs Community (Docker) ghi RAM từ 4 GB, đĩa trống từ 40 GB, swap từ 4 GB. Image nghe cổng 80. Tag 9.x trên Docker Hub nặng hơn, khoảng 1,1–1,8 GB nén. Gắn vào app riêng có thể kéo nghĩa vụ AGPL lên cả công trình kết hợp, hoặc phải mua bản thương mại. Đây là câu hỏi pháp lý cho Khánh, không phải kết luận của planner.

Collabora Online: mã nguồn MPL-2.0 (`CollaboraOnline/online`, file `COPYING`). Trang điều khoản MPL của Collabora nói bản thực thi mang điều kiện riêng, khác mã nguồn. Image `collabora/code` tag `26.04.6.2.1`, linux/amd64, 476.1 MB nén. Trang CODE nói bản này để thử, dùng nhà, nhóm nhỏ, không khuyến nghị production. Tài liệu kỹ thuật Collabora (bản 2026-08-11) nói sản phẩm dựa trên LibreOffice, ước lượng khoảng 1 GB RAM cho server cộng 50 MB cho mỗi người đang mở tài liệu. Image thường nghe cổng 9980. Hướng này chính là LibreOffice đang tạm dừng.

Cả hai đều cần container mới. Cổng host, nếu làm, là `4102`. Không dùng 3000, 8000, 8080. Không publish 80 hay 9980 ra host. Trong container vẫn để cổng riêng của sản phẩm.

| Tiêu chí | Nhận định |
|---|---|
| Khớp Word | Cao nhất trong ba hướng với tệp phức tạp. Vẫn không phải Word: field, font, content control có thể lệch. Iframe thay tờ A4 hiện tại. Nhảy từ một issue tới một đoạn phải đi qua API của editor, thường cần bookmark tự chèn. |
| Image và RAM | ONLYOFFICE: khoảng 900 MB nén và 4 GB RAM theo số ở trên. Collabora CODE: khoảng 476 MB nén và RAM theo ước lượng của hãng. Cả hai lớn hơn nhiều so với hai service hiện có. |
| Bảo mật | Editor phải tải file bằng URL. Đó là chỗ lưu tạm, trái với «không lưu tệp lâu dài» nếu không xóa ngay sau callback. Cần JWT. Bề mặt CVE của cả hai bộ là lớn. Phải tắt kiểm tra cập nhật và telemetry, nếu không máy editor gọi ra ngoài. |
| Khối lượng việc | Compose, khóa JWT, callback, vòng đời file tạm, iframe trong `.desk` sao cho không thêm thanh cuộn trang, và đường nhảy đoạn. |
| Giấy phép | ONLYOFFICE Community: AGPL-3.0. Collabora: MPL-2.0 cho mã nguồn; image CODE không phải bản production; bản thực thi có điều kiện riêng. Collabora nằm trên LibreOffice. |

### Chọn

Chọn A.

Người dùng cần sửa câu chữ mà checker không được bịa, trên chính tệp đang kiểm. A bám chỉ số đoạn đã có, không thêm container, không đưa chữ ra ngoài, không mở lại LibreOffice, và không đổi ba route cũ. B mất tab hoặc phải gửi chữ ra ngoài. C khớp Word hơn nhưng nặng, thêm cổng, thêm chỗ lưu file, và Collabora đụng LibreOffice đang dừng.

B và C giữ trong tài liệu này để khỏi khảo sát lại. Không triển khai chúng trong plan đi kèm, trừ khi Khánh bác A.

## Capability map

Một năng lực. Không tách module.

| Module id | Việc | Phụ thuộc |
|---|---|---|
| `inline-edit` | Sửa chữ một đoạn hoặc một đoạn trong ô, ghi lại vào `.docx`, rồi phân tích lại bằng route cũ | Preview và `Issue.paragraph_index` hiện có |

## Hành vi V1

### Bản đang làm việc

Bản đang làm việc bắt đầu là tệp người dùng nạp. Mỗi lần sửa thành công, bản đó bị thay bằng byte mới, giữ nguyên tên file. Tờ «Sau chuẩn hóa» không phải bản đang làm việc. Sửa xong thì xóa tờ đó, cùng cách `runAnalyze` đang xóa khi đổi file. Người dùng muốn chuẩn hóa thì bấm nút cũ, nút đó gọi `/api/fix` trên bản vừa sửa.

Không sửa trực tiếp trên tờ «Sau chuẩn hóa».

### Ô sửa

Bấm một issue của `/api/analyze` mà `paragraph_index` khác null: chuyển sang tab Văn bản, chế độ Bản gốc, cuộn `.desk` tới đoạn (đường `[data-issue]` / `[data-spot]` đang có), rồi mở ô sửa của cả đoạn đó.

Con trỏ đặt tại `start` nếu `start` khác null và nằm trong chuỗi. Nếu không, đặt ở đầu đoạn.

Issue không có `paragraph_index` (thiếu thành phần, lề, khổ giấy) không mở ô sửa. Chúng vẫn được cuộn và tô như hiện tại.

Bấm vào chính đoạn trên tờ gốc cũng mở ô sửa. Một lúc chỉ một ô. Đoạn `pageBreakOnly` không sửa được.

Đoạn bị cắt qua hai trang: ô sửa luôn chứa `plain` của cả đoạn, không phải lát `from`/`to`. Ô mở ở trang đoạn bắt đầu. Lát còn lại của cùng đoạn được ẩn trong lúc sửa, để người dùng không ghi đè một nửa câu. Hủy thì vẽ lại cả hai lát.

Ô nằm trong `p.doc-p` / ô bảng, bên trong `.desk` hoặc `.sheet-scroll`. Không `overflow: auto` trên ô sửa. Ô cao theo nội dung, tờ giấy dài ra, thanh cuộn sẵn có của khung văn bản đảm nhận. Không modal trên desktop.

Control là `contenteditable`. Giá trị lưu là `textContent`, không phải `innerHTML`. Dán vào thành chữ thuần. Enter ghi sửa, không tách đoạn. Escape hủy. Ô trống được phép và sẽ xóa chữ của các text run, không xóa phần tử đoạn.

Trong lúc gõ, các run có thể mất lớp đậm trên màn hình. Sau khi lưu, preview đọc lại file nên định dạng hiện lại. Trong lúc sửa, phông và cỡ lấy từ đoạn.

Dưới 1100px, ô vẫn nằm trong `.desk` (`80vh`). Cỡ chữ ô sửa ít nhất 16px để bàn phím điện thoại không phóng trang. Không khóa lại `100dvh` trên mobile.

### Đích từ `/api/normalize`

Không đổi JSON của route này. Không gọi route này từ trang nếu Khánh không yêu cầu thêm ở mục câu hỏi.

Khi client đã có `FormatReport`:

- Mỗi `applied` có `kind === "tab_kept"` nhảy tới đoạn thân `paragraph_index + 1`. Cộng 1 vì normalize đếm từ 0, analyze và preview đếm từ 1.
- Chuỗi `cần kiểm tra thủ công` không có chỉ số. Không đoán đoạn. Nếu có đúng các mục `tab_kept`, bấm cảnh báo đó nhảy tới mục `tab_kept` đầu tiên, rồi người dùng sửa chữ quanh tab. Tab không bị xóa.
- `Giữ nguyên khối quốc hiệu.` chỉ xuất hiện khi rebuild header trả warning. Trường hợp giữ khối thì `applied` của lần rebuild đó rỗng. Không có đoạn để nhảy. Không bịa đích.
- `header_block` không mở ô sửa. Việc đó viết lại cấu trúc đầu trang, không phải sửa một câu.

### Ghi vào docx

`POST /api/edit`, multipart.

- `file`: cùng kiểm tra với analyze (đuôi `.docx`, không rỗng, tối đa 15 MB).
- `edits`: chuỗi JSON, tối đa 1_000_000 byte.

```json
{
  "edits": [
    {
      "target": {"kind": "body", "paragraph_index": 4},
      "text": "Câu mới"
    },
    {
      "target": {"kind": "cell", "table_index": 1, "row": 1, "cell": 1, "paragraph_index": 1},
      "text": "Ô mới"
    }
  ]
}
```

Chỉ số:

- `body.paragraph_index` từ 1, cùng `Issue.paragraph_index` và `DocParagraph.index`.
- `table_index` từ 1, theo thứ tự `w:tbl` con trực tiếp của `w:body`.
- `row` từ 1.
- `cell` từ 1, theo các ô mà preview thực sự vẽ trên hàng đó. Bỏ ô `vMerge` continue. Ô có `gridSpan` vẫn là một ô.
- `paragraph_index` trong ô từ 1, theo `w:p` con của ô.

Một request có từ 1 đến 20 phần tử. `text` là chuỗi Unicode, dài tối đa `max(len(cũ) * 4, 20_000)` và không quá 100_000 ký tự.

Xử lý, tất cả hoặc không:

1. Mở bằng python-docx. Sai gói thì 400, cùng câu với analyze.
2. Với mỗi đích, lấy đoạn. Sai chỉ số thì 400, không trả file.
3. Nếu `text` bằng `paragraph.text` thì bỏ qua đích đó.
4. So khớp bằng `difflib.SequenceMatcher` (thư viện chuẩn). Không thêm gói.
5. Xóa và chèn chỉ trên text run, theo offset ký tự của `paragraph.text`.
6. Chữ chèn vào run đang chứa vị trí chèn, hoặc text run liền trước nếu chèn ở ranh giới. Giữ `rPr` của run nhận chữ.
7. Xóa được phép cắt qua nhiều text run. Mỗi run mất đúng lát của nó, `rPr` giữ nguyên.
8. Nếu lát xóa hoặc lát mà lệnh so khớp coi là đổi đè lên tab, ngắt, ảnh, drawing, hoặc run không phải chữ, thì 400 cả request. File gốc không bị trả về dưới dạng đã sửa.
9. Đoạn không có text run mà `text` khác chuỗi hiện tại: 400. Không tạo run mới với phông mặc định.
10. Không gán `paragraph.text`. Không đổi `pPr`. Không thêm, không xóa đoạn. Không đụng header, footer, hộp chữ.
11. Gói sau khi lưu vẫn tối đa 15 MB. Vượt thì 413, không trả file.

Response 200 là byte `.docx`, cùng kiểu với `/api/fix`. `Content-Disposition` dùng tên file gốc, không thêm `_da_chuan_hoa`. Body không chứa lại câu chữ dưới dạng JSON.

Không log `text`, không log đoạn văn.

### Phân tích lại

Client, khi 200:

1. Đưa byte cũ vào chồng hoàn tác.
2. Thay bản đang làm việc bằng byte mới, giữ tên file.
3. Preview đọc lại bằng `readDocxPreview` (effect theo `file` đang có).
4. Gọi đúng `POST /api/analyze` hiện tại với file mới và cùng `standard_id`. Không thêm field. Không sửa parser kết quả.
5. `runAnalyze` đã xóa tờ chuẩn hóa và đưa về Bản gốc. Giữ hành vi đó.

Sửa chưa ghi (ô đang mở) không được gửi đi analyze. Analyze chạy trên bản đã lưu.

### Hoàn tác

Hoàn tác và làm lại nằm trong RAM của tab, tối đa 20 bản mỗi chiều. Không có API hoàn tác. Không lưu server.

Hoàn tác đổi bản đang làm việc về byte trước, rồi gọi lại `/api/analyze` như trên. Không gọi `/api/edit`. Nạp tệp khác thì xóa cả hai chồng.

Nút «Hoàn tác» trên thanh của khung văn bản, cạnh «Tải về». Tắt khi chồng rỗng. «Làm lại» cùng chỗ.

### Tải về

Khi vừa có blob `/api/fix` và chưa sửa gì sau lần đó: «Tải về» vẫn tải file `_da_chuan_hoa`, như hiện tại.

Khi chưa có blob đó, hoặc đã sửa sau lần chuẩn hóa (blob đã bị xóa): «Tải về» tải bản đang làm việc, đúng tên file đang giữ.

Nút bật khi có bản đang làm việc. Hôm nay nút chỉ bật sau chuẩn hóa; đây là thay đổi giao diện, không đổi `/api/fix`.

## Giả định của planner

Khánh sửa được khi duyệt. Nếu im lặng, triển khai theo các dòng này:

- Không nút đậm, nghiêng, căn lề trong ô sửa. Định dạng là việc của quy chuẩn và của run sẵn có.
- Enter ghi, không tách đoạn. Muốn đoạn mới thì chưa có trong V1.
- Từ chối cả request khi một đích không hợp lệ.
- Ô sửa dùng `contenteditable` và `textContent`.
- Không thêm dependency, không thêm service, không thêm cổng host.

## Boundaries

- Always: test trước khi sửa mã ứng dụng; chỉ số đoạn analyze giữ từ 1; normalize giữ từ 0; không log chữ; không gửi chữ ra ngoài.
- Ask first: thêm hoặc xóa cả đoạn; cho xóa tab; sửa đầu trang hoặc chân trang; thêm thư viện; thêm container; gọi `/api/normalize` từ trang chính.
- Never: đổi hành vi ba route cũ; gán `paragraph.text` để sửa chữ; commit secret hoặc nội dung văn bản thật; đụng nhánh chính tả; bật LibreOffice.

## Success Criteria

- Một đoạn một run: đổi một từ, các đoạn khác giữ nguyên từng ký tự, `rPr` của run vừa sửa còn.
- Một đoạn hai run, run sau đậm: chèn một ký tự trong run đậm thì run trước giữ nguyên chữ, run sau vẫn đậm.
- Sửa làm mất một tab: HTTP 400, và byte trả về không phải bản đã mất tab.
- Một ảnh trong đoạn: sau khi sửa text run khác, số relationship ảnh không đổi.
- Sửa một ô bảng không làm đổi `paragraph_index` của đoạn thân đứng sau bảng khi gọi `analyze_docx_bytes`.
- `/api/analyze`, `/api/fix`, `/api/normalize` vẫn đạt test hiện có, không thêm field bắt buộc.
- Bấm issue có `paragraph_index` thì `.desk` cuộn tới đoạn và ô sửa chứa cả câu, kể cả khi preview đang cắt đoạn qua hai trang.
- Mapper: `tab_kept` với `paragraph_index` 3 trở thành đoạn preview 4. Issue thiếu thành phần không có đích sửa.
- Hoàn tác một lần đưa lại đúng byte trước đó và gọi analyze trên byte đó.
- Trên desktop 1366×768, `documentElement` không thành thanh cuộn thứ hai. Ô sửa không có `overflow: auto`.

## Out of Scope

- TipTap, ProseMirror, ONLYOFFICE, Collabora, LibreOffice.
- Sửa đầu trang, chân trang, hộp chữ, ảnh, field, comment, track changes.
- Thêm hoặc xóa đoạn, tách đoạn, gộp ô, đổi định dạng bằng tay.
- Nhiều người sửa cùng lúc.
- Lưu lịch sử trên server hoặc trong database.
- Gọi `/api/normalize` từ trang chính, trừ khi Khánh chọn câu đó bên dưới.
- Từ điển chính tả. Nhánh đó đứng riêng.
- Đổi cổng mặc định 3000/8000 trong Compose.

## Câu hỏi Khánh phải chốt

1. Giữ hướng A, hay bác để làm B hoặc C? Planner chọn A.
2. V1 có được thêm hoặc xóa cả đoạn không? Planner chọn không, để chỉ số đoạn của analyze giữ nghĩa.
3. Người dùng có được xóa tab, ngắt, hoặc ảnh bằng ô sửa không? Planner chọn không: lần sửa đó bị từ chối.
4. Tờ «Sau chuẩn hóa» có sửa trực tiếp không? Planner chọn không. Sửa bản đang làm việc, chuẩn hóa lại bằng nút cũ nếu cần.
5. «Tải về» một nút theo luật ở trên, hay hai nút riêng cho bản đang sửa và bản đã chuẩn hóa?
6. Issue «Không có» (thiếu thành phần, không có đoạn) có cần lệnh chèn đoạn không? Planner chọn không trong V1.
7. Có đưa cảnh báo `tab_kept` của `/api/normalize` vào danh sách lỗi ngay V1 không? Trang hiện không gọi route đó. Planner chọn chỉ làm hàm nhảy và test, chưa thêm cuộc gọi mới.

## Commands

Không đổi lệnh kiểm tra của repo:

- Backend: `cd backend && python3 -m pytest -q`
- Kiểu frontend: `cd frontend && npx tsc --noEmit`
- Build: `cd frontend && npm run build`
- Test node hiện có: `cd frontend && npm test`

## Testing Strategy

pytest cho splice run, route mới, và việc ba route cũ không đổi hợp đồng. Một test node cho hàm đổi chỉ số (analyze từ 1, normalize từ 0, issue thiếu thành phần không có đích). Phần giao diện, khi được duyệt để làm, đi `webapp-testing`: bấm cảnh báo, sửa, phân tích lại, hoàn tác, tải file, rồi kiểm tra số thanh cuộn trên desktop.
