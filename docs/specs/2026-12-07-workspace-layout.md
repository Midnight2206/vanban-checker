# Bố cục màn làm việc sau khi có tệp

## Chủ đề

Phiếu sửa thể thức hai cột: trang Word co vừa cột trái, danh sách lỗi nằm cột phải rộng hơn, nút gọn, bấm «Sửa và tải về» là sửa hết rule tự sửa được.

Khánh đã chốt hướng này. Không đổi nền, chữ, mật độ, hay token. Không hỏi lại.

## Màu và chữ

Giữ token sẵn có. Không thêm màu, không sửa theme, không đụng header.

| Vai | Token / giá trị hiện có |
| --- | --- |
| Nền trang | `--background` `#d5dee3` (sáng) |
| Chữ | `--foreground` `#17211c` |
| Mặt phiếu | `--card` `#f6f7f4` |
| Viền | `--border` `#c3cdd1` |
| Lỗi / cảnh báo / đạt | `--danger` `#9e1b1b`, `--warning` `#8a4e08`, `--success` `#0e6a3a` |
| Nút chính | `--primary` (theo bảng màu đang chọn) |

Họ chữ giao diện: `var(--font-be-vietnam)`. Trang Word vẫn là ảnh PNG. Sàn giấy `.word-desk` `#5c5f63` và tờ `.word-sheet` `#fff` giữ nguyên. Bo góc vẫn `--sheet-radius` `2px`. Không bóng đổ mới, không thẻ marketing.

## Desktop (≥1024px)

`.workspace` là lưới hai cột, khoảng cách `0.5rem`, cả hai cột `min-width: 0`:

```css
grid-template-columns: minmax(0, 1fr) clamp(26rem, 32vw, 34rem);
```

- Cột trái: phần còn lại, được co (`minmax(0, 1fr)`).
- Cột phải (`.pane-issues`): sàn `26rem`, trần `34rem`. `26rem` lớn hơn trần hiện tại `22rem`. `clamp` cho cột lỗi nở trên màn rộng, không nuốt hết chỗ của trang.
- Cột trái cuộn dọc các trang. Cột phải cuộn dọc danh sách lỗi. Không cuộn ngang.

`.desk-bar` giữ ba vùng (tiêu đề và số liệu, quy chuẩn và tệp, nút sửa). Chỉ thu nút sửa. Ô chọn quy chuẩn và ô tệp vẫn cao `--control-h` (`2.75rem`).

## Co trang Word

Nguyên nhân tràn: `.word-desk` đang `width: max-content` và `min-width: 100%`, trong khi `.word-sheet` nhận `width`/`height` theo mm (A4 khoảng 794px) từ `word-pages.tsx`. File đó không được sửa. Chỉnh trong `globals.css`.

`.word-desk`:

- `width: 100%`, `max-width: 100%`, `min-width: 0`, `box-sizing: border-box`
- Bỏ `width: max-content` và `min-width: 100%`
- `align-items: center`
- Padding `0.75rem` (hiện `1.5rem 2rem 2rem`)

`.word-sheet`:

- `min-width: 0` để flex item được co dưới bề rộng mm
- `max-width: 100%` (cùng thuộc tính khác với `width` inline, không cần `!important`)
- `height: auto !important` vì `height` inline theo mm sẽ thắng stylesheet và làm tờ méo khi bề rộng bị cắt
- Không phóng to quá khổ mm: khi cột rộng hơn trang, tờ giữ đúng mm và nằm giữa

`.word-sheet img`:

- `width: 100%`, `max-width: 100%`, `height: auto` (bỏ `height: 100%`)
- Tỉ lệ lấy từ ảnh PNG, trùng tỉ lệ mm của trang

Trang phải nằm trọn trong cột trái trước khi tính đến cuộn. `overflow-x: hidden` trên `body` không phải cách sửa. `.pane-doc` giữ cuộn dọc; chỉ `overflow-x: clip` sau khi tờ đã co vừa, để vòng focus không bị cắt mất nội dung.

## Nút

Không hạ `--control-h` và không hạ `.hit` toàn cục. Header và menu màu dùng `.hit`. Chỉ thu control trong màn làm việc. Sàn bấm `1.5rem` (24px, WCAG 2.2 AA). Không nâng lên 44px.

| Chỗ | Cao | Chữ |
| --- | --- | --- |
| «Sửa và tải về» (`.desk-bar .btn-primary`) | `2rem` | `0.8125rem`, đậm, icon `0.875rem` |
| Tab nhóm lỗi | `1.75rem` | `0.8125rem` |
| Dòng lỗi | theo nội dung, padding `0.5rem 0.625rem` | tiêu đề và nội dung `0.8125rem` |

Nút sửa: padding ngang `0.75rem`, rộng theo chữ. Bỏ `lg:min-w-44`. Trên desktop không kéo full chiều ngang thanh công cụ. Giữ hover, trạng thái disabled (mờ, `cursor: not-allowed`), và `:focus-visible` sẵn có (viền `2px` `--ring`). Không `outline: none`.

Tab nhóm: bỏ class `hit` ở các nút này. Hàng tab `flex-wrap`, khoảng cách `0.25rem`, không `overflow-x-auto`. Giữ `<button>`, `aria-pressed`, gạch dưới tab đang chọn.

Dòng lỗi: vẫn một `<button>` full chiều ngang cột. Giảm padding trong (`px-3 py-1.5` → `px-2.5 py-1`), icon `0.875rem`, khối «Hiện tại / Chuẩn» `mt-1.5` và vẫn hai cột từ `sm`. Không gắn `min-height: 2.75rem`. Vạch lỗi/cảnh báo và `spot-on` giữ.

## Bỏ checkbox lọc rule

Xóa hẳn hàng checkbox `uniqueFixableRules` (các `<input type="checkbox">` lọc rule trước khi sửa).

Trong `page.tsx`, gỡ state chỉ phục vụ hàng đó: `selectedRules`, `setSelectedRules`, `toggleRule`, `uniqueFixableRules`, và chỗ `runAnalyze` gán rule đã chọn.

Nút «Sửa và tải về» vẫn `POST /api/fix` với `file` và `standard_id`. Trường `rules` gửi chuỗi rỗng:

```ts
form.append("rules", "");
```

Không nối danh sách rule. Backend khi `rules` rỗng sửa hết rule auto-fixable; không đổi API hay backend.

Nút tắt khi chưa có kết quả, không có lỗi, hoặc đang sửa. Bỏ điều kiện `selectedRules.size === 0`.

Câu «Chỉ đổi định dạng, không đổi chữ.» giữ.

## Tab nhóm lỗi

Giữ «Tất cả», «Trang & lề», «Phông & cỡ chữ», «Đoạn văn», «Thể thức hành chính» trong sidebar. Lọc danh sách theo tab như hiện tại. Nhóm rỗng vẫn hiện «Không có mục trong nhóm này.»

## Mobile (<1024px)

Giữ một cột: `.desk-bar` và `.workspace` đã `grid-template-columns: 1fr` dưới `1023px`. Không breakpoint mới.

- Trang Word dùng cùng quy tắc co, `max-height: 70vh` của `.pane-doc` giữ, để tới được danh sách lỗi.
- Tab xuống dòng, không tràn ngang.
- Nút giữ cỡ desktop ở trên. Nút sửa có thể full chiều ngang ô của nó, cao `2rem`.
- Chữ lỗi `overflow-wrap` ở giá trị dài; con grid/flex có `min-width: 0`.

## Files được phép sửa

- `frontend/src/app/page.tsx`
- `frontend/src/app/globals.css`

Không sửa `frontend/src/components/word-pages.tsx`, `site-header.tsx`, theme, API, backend, Docker. Không thêm thư viện.

## Đã bỏ từ tra cứu

- Bề rộng chữ 65–75ch: dành cho đoạn văn dài, không áp cho ảnh trang Word. Trần `34rem` của cột lỗi chỉ để chữ lỗi không kéo hết màn hình rất rộng.
- Sidebar dạng app dashboard, bộ lọc marketplace, component Sheet/Sidebar có sẵn: không dùng.
- Sàn bấm 44px (iOS/Android, WCAG AAA): không áp cho nút desktop của màn này.
- `overflow-x: hidden` trên trang như cách duy nhất xử lý tràn: không dùng; co nội dung cho vừa.
