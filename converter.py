# converter.py
import os
from docx import Document

# BẢNG MÃ CHUYỂN ĐỔI TCVN3 (ABC) SANG UNICODE
tcvn3_map = {
    'a': 'a', 'b': 'b', 'c': 'c', 'd': 'd', 'e': 'e', 'g': 'g', 'h': 'h', 'i': 'i', 'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'o': 'o', 'p': 'p', 'q': 'q', 'r': 'r', 's': 's', 't': 't', 'u': 'u', 'v': 'v', 'x': 'x', 'y': 'y',
    'µ': 'à', '¸': 'á', '¶': 'ả', '·': 'ã', '¹': 'ạ', '©': 'â', 'å': 'ầ', 'î': 'ấ', '¨': 'ă', '»': 'è', '¾': 'é', '¼': 'ẻ', '½': 'ẽ', 'Æ': 'ẹ', 'ª': 'ê', 'Ò': 'ì', 'Ó': 'í', 'í': 'í',
    'ï': 'ò', 'ó': 'ó', 'ß': 'ỏ', '×': 'õ', 'ä': 'ọ', '«': 'ô', 'è': 'ơ', 'ù': 'ù', 'ú': 'ú', 'ñ': 'ủ', 'ò': 'ũ', 'ô': 'ụ', '¬': 'ư', 'ú': 'ỳ', 'ý': 'ý', 'û': 'ỷ', 'ü': 'ỹ', 'þ': 'ỵ', '®': 'đ'
}

def convert_tcvn3_to_unicode(text: str) -> str:
    if not text:
        return text
    return "".join(tcvn3_map.get(char, char) for char in text)

def process_fix_font_docx(file_path: str):
    """ Tự động kiểm tra và sửa font .VNTime về Times New Roman """
    try:
        doc = Document(file_path)
        modified = False
        
        # Duyệt qua các đoạn văn
        for p in doc.paragraphs:
            for run in p.runs:
                if run.font.name and run.font.name.lower().startswith('.vntime'):
                    run.text = convert_tcvn3_to_unicode(run.text)
                    run.font.name = 'Times New Roman'
                    modified = True
                    
        # Duyệt qua các bảng biểu
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        for run in p.runs:
                            if run.font.name and run.font.name.lower().startswith('.vntime'):
                                run.text = convert_tcvn3_to_unicode(run.text)
                                run.font.name = 'Times New Roman'
                                modified = True
        if modified:
            doc.save(file_path)
    except Exception as e:
        print(f"Lỗi khi chuyển đổi font: {e}")
