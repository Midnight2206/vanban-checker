import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

def chuan_hoa_van_ban(file_dau_vao, file_dau_ra):
    """
    Tự động đọc file Word bị lỗi định dạng, quét lỗi và sửa lại chuẩn quy cách
    """
    if not os.path.exists(file_dau_vao):
        print(f"❌ Không tìm thấy file nguồn tại: {file_dau_vao}")
        return

    # 1. Tải tài liệu vào bộ nhớ xử lý
    doc = Document(file_dau_vao)
    print("🔍 Đang quét và tự động tối ưu hệ thống văn bản...")

    # 2. Sửa lỗi Căn lề trang (Chuẩn Thể thức văn bản hành chính)
    for section in doc.sections:
        section.top_margin = Inches(0.79)     # Lề trên: 20mm
        section.bottom_margin = Inches(0.79)  # Lề dưới: 20mm
        section.left_margin = Inches(1.18)    # Lề trái: 30mm
        section.right_margin = Inches(0.59)   # Lề phải: 15mm

    # 3. Quét từng đoạn văn (Paragraph) để cấu trúc lại Font chữ và Khoảng cách
    for index, paragraph in enumerate(doc.paragraphs):
        # Bỏ qua các dòng trống không chứa dữ liệu chữ
        if not paragraph.text.strip():
            continue

        # Căn chỉnh mặc định: Căn đều hai bên (Justify) cho nội dung văn bản
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        # Định dạng khoảng cách dòng chuẩn văn phòng (Line spacing 1.5, trước sau 0pt)
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)

        # Xử lý toàn bộ các chữ cấu thành đoạn văn
        for run in paragraph.runs:
            run.font.name = 'Times New Roman'  # Ép toàn bộ về font Times New Roman
            run.font.size = Pt(14)             # Kích cỡ chuẩn văn bản thông thường (Size 14)

        # ⚙️ TÍNH NĂNG THÔNG MINH: Tự nhận diện dòng tiêu đề lớn (Nếu viết Hoa toàn bộ)
        if paragraph.text.isupper() and len(paragraph.text) < 100:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER # Tự căn giữa dòng tiêu đề
            for run in paragraph.runs:
                run.font.bold = True  # Tự in đậm tiêu đề chính
                run.font.size = Pt(16) # Cho cỡ tiêu đề lớn hơn (Size 16)

    # 4. Xuất file kết quả sạch lỗi ra máy tính
    doc.save(file_dau_ra)
    print(f"✅ Hoàn thành! File chuẩn quy cách đã được lưu tại: {file_dau_ra}")

# --- KHU VỰC CHẠY THỬ NGHIỆM ---
if __name__ == "__main__":
    # Thay đổi đường dẫn đến một file Word thật trên máy của bạn để test thử nhé
    file_goc = "tai_lieu_loi.docx"
    file_sach_loi = "tai_lieu_da_sua_chuan.docx"
    
    # Tạo nhanh một file word giả lập lỗi nếu chưa có file sẵn trên máy
    if not os.path.exists(file_goc):
        test_doc = Document()
        test_doc.add_paragraph("TIEU DE KIEU MAU CUA VAN BAN")
        test_doc.add_paragraph("Day la mot doan van ban hanh chinh bi viet sai font, sai canh le va dong chu lung tung.")
        test_doc.save(file_goc)
        print(f"📝 Đã tạo tự động file '{file_goc}' giả lập để bạn test nhanh.")

    # Tiến hành chạy bộ lọc
    chuan_hoa_van_ban(file_goc, file_sach_loi)
