"""
ZenithX ERP — Document Numbering Schemas

Pydantic schemas for previewing and applying batch document numbering conversions
for Invoices and Quotations.
"""

from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, ConfigDict, field_validator
from app.utils.document_number import DocumentNumberFormat


class NumberingScope(str, Enum):
    ALL = "all"
    DRAFTS_ONLY = "drafts_only"


class NumberingDocumentType(str, Enum):
    INVOICE = "invoice"
    QUOTATION = "quotation"


class NumberingPreviewRequest(BaseModel):
    document_type: NumberingDocumentType
    target_format: str
    target_prefix: Optional[str] = None
    scope: NumberingScope = NumberingScope.ALL

    @field_validator("target_format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        if not DocumentNumberFormat.is_valid(v):
            valid = ", ".join(m.value for m in DocumentNumberFormat)
            raise ValueError(f"Invalid format '{v}'. Must be one of: {valid}")
        return v


class NumberingPreviewItem(BaseModel):
    id: str
    current_number: str
    proposed_number: Optional[str] = None
    document_date: Optional[str] = None
    financial_year: Optional[str] = None
    sequence: Optional[int] = None
    status: str
    is_draft: bool
    can_convert: bool
    reason: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class NumberingPreviewResponse(BaseModel):
    document_type: str
    target_format: str
    target_prefix: str
    total_count: int
    draft_count: int
    issued_count: int
    unconvertible_count: int
    has_conflicts: bool
    conflict_messages: List[str] = []
    items: List[NumberingPreviewItem] = []


class NumberingApplyRequest(BaseModel):
    document_type: NumberingDocumentType
    target_format: str
    target_prefix: Optional[str] = None
    scope: NumberingScope = NumberingScope.ALL
    include_issued: bool = False
    confirm: bool = False

    @field_validator("target_format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        if not DocumentNumberFormat.is_valid(v):
            valid = ", ".join(m.value for m in DocumentNumberFormat)
            raise ValueError(f"Invalid format '{v}'. Must be one of: {valid}")
        return v


class NumberingApplyResponse(BaseModel):
    success: bool
    document_type: str
    format_applied: str
    prefix_applied: str
    converted_count: int
    skipped_count: int
    next_sequence: int
    message: str

