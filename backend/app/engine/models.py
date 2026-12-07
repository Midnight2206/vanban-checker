from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["error", "warning"]
Category = Literal["page_layout", "typography", "paragraph", "administrative", "component"]


class Issue(BaseModel):
    id: str
    rule_id: str
    category: Category
    severity: Severity
    title: str
    message: str
    location: str
    current_value: str
    expected_value: str
    reference: str
    auto_fixable: bool = True
    component: str | None = Field(
        default=None,
        description="Vai đoạn gắn với lỗi. Null nếu lỗi không thuộc một vai.",
    )
    paragraph_index: int | None = Field(
        default=None,
        description="Chỉ số đoạn trong thân văn bản, bắt đầu từ 1. Null nếu lỗi không gắn với một đoạn.",
    )
    section_index: int | None = Field(
        default=None,
        description="Chỉ số phần (section) trong tệp, bắt đầu từ 1. Null nếu không xác định được phần.",
    )
    start: int | None = Field(
        default=None,
        description="Offset ký tự bắt đầu trong paragraph.text, tính cả đầu. Null nếu lỗi phủ cả đoạn hoặc cả phần.",
    )
    end: int | None = Field(
        default=None,
        description="Offset ký tự kết thúc trong paragraph.text, không tính đầu này. Null nếu lỗi phủ cả đoạn hoặc cả phần.",
    )


class AnalysisSummary(BaseModel):
    total_issues: int
    errors: int
    warnings: int
    auto_fixable: int
    paragraph_count: int
    section_count: int


class PageStart(BaseModel):
    page: int = Field(description="Số trang, bắt đầu từ 1.")
    paragraph_index: int = Field(description="Đoạn bắt đầu trang này, bắt đầu từ 1.")
    start: int = Field(description="Offset ký tự trong paragraph.text nơi trang này bắt đầu.")
    section_index: int | None = Field(default=None, description="Phần (section) chứa điểm bắt đầu trang.")


class SectionLayout(BaseModel):
    section_index: int
    width_mm: float | None = None
    height_mm: float | None = None
    top_mm: float | None = None
    right_mm: float | None = None
    bottom_mm: float | None = None
    left_mm: float | None = None


class AnalysisResult(BaseModel):
    filename: str
    standard_id: str
    standard_name: str
    summary: AnalysisSummary
    issues: list[Issue]
    page_count: int = 1
    pagination: str = Field(
        default="explicit",
        description="word nếu có lastRenderedPageBreak do Word lưu; explicit nếu chỉ có ngắt trang tường minh hoặc một trang.",
    )
    pages: list[PageStart] = Field(default_factory=list)
    sections: list[SectionLayout] = Field(default_factory=list)
    roles: list[str] = Field(
        default_factory=list,
        description="Vai của từng đoạn trong doc.paragraphs, cùng thứ tự, bắt đầu từ đoạn 1. unknown nếu chưa đủ căn cứ.",
    )
