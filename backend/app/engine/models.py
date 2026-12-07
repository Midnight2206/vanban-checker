from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["error", "warning"]
Category = Literal["page_layout", "typography", "paragraph", "administrative"]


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


class AnalysisResult(BaseModel):
    filename: str
    standard_id: str
    standard_name: str
    summary: AnalysisSummary
    issues: list[Issue]
