"""JSON report for POST /api/normalize. Fields match the normalization spec."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

AppliedKind = Literal["indent", "heading", "header_block", "header_line", "tab_kept"]
PdfStatus = Literal["ok", "skipped", "failed"]


class AppliedChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: AppliedKind
    paragraph_index: int
    detail: str


class PdfCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: PdfStatus
    warning: str | None = None


class ExtractedHeader(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supervising_agency: str | None = None
    unit_name: str | None = None
    symbol: str | None = None
    place_and_date: str | None = None


class FormatReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool
    standard_id: str
    applied: list[AppliedChange]
    warnings: list[str]
    confidence: float | None
    header_rebuilt: bool
    extracted: ExtractedHeader
    pdf_check: PdfCheck
    docx_base64: str | None = None
