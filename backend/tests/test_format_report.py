from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.engine.format_report import AppliedChange, ExtractedHeader, FormatReport, PdfCheck


def _report(**overrides) -> FormatReport:
    payload = {
        "dry_run": True,
        "standard_id": "nd30_2020",
        "applied": [],
        "warnings": [],
        "confidence": None,
        "header_rebuilt": False,
        "extracted": ExtractedHeader(),
        "pdf_check": PdfCheck(status="skipped", warning=None),
    }
    payload.update(overrides)
    return FormatReport(**payload)


def test_dry_run_report_allows_null_docx_and_skipped_pdf():
    report = _report()

    assert report.dry_run is True
    assert report.docx_base64 is None
    assert report.pdf_check.status == "skipped"
    assert report.pdf_check.warning is None
    assert report.extracted.supervising_agency is None
    assert report.extracted.unit_name is None
    assert report.extracted.symbol is None
    assert report.extracted.place_and_date is None


def test_report_rejects_fields_outside_the_spec():
    with pytest.raises(ValidationError):
        _report(pdf_bytes="not-in-spec")


def test_applied_kind_and_pdf_status_are_closed_sets():
    AppliedChange(kind="indent", paragraph_index=0, detail="leading_tab_removed")
    AppliedChange(kind="heading", paragraph_index=1, detail="first_line_indent")
    AppliedChange(kind="header_block", paragraph_index=2, detail="header_rebuilt")
    AppliedChange(kind="header_line", paragraph_index=0, detail="national_name")
    AppliedChange(kind="tab_kept", paragraph_index=3, detail="tab_kept")
    PdfCheck(status="ok", warning=None)
    PdfCheck(status="failed", warning=None)

    with pytest.raises(ValidationError):
        AppliedChange(kind="page", paragraph_index=0, detail="x")
    with pytest.raises(ValidationError):
        PdfCheck(status="pending")


def test_report_fields_match_the_spec():
    assert set(FormatReport.model_fields) == {
        "dry_run",
        "standard_id",
        "applied",
        "warnings",
        "confidence",
        "header_rebuilt",
        "extracted",
        "pdf_check",
        "docx_base64",
    }
