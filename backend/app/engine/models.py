from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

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
