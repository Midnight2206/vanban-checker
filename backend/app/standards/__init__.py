from __future__ import annotations

from app.standards.base import DocumentStandard
from app.standards.bqp import BQP_STANDARD, TT68_RULES
from app.standards.nd30_2020 import ND30_2020

STANDARDS_REGISTRY: dict[str, DocumentStandard] = {
    ND30_2020.id: ND30_2020,
    BQP_STANDARD.id: BQP_STANDARD,
}


def get_standard(standard_id: str) -> DocumentStandard:
    if standard_id not in STANDARDS_REGISTRY:
        raise ValueError(f"Không tìm thấy bộ quy chuẩn: {standard_id}")
    return STANDARDS_REGISTRY[standard_id]


def list_standards() -> list[DocumentStandard]:
    return list(STANDARDS_REGISTRY.values())
