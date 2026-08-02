# models/receipt.py
"""
Receipt model for expense attachments.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel

if TYPE_CHECKING:
    from .expense import Expense


class Receipt(BaseModel):
    """Receipt attachment for expenses."""

    __tablename__ = "receipts"
    __table_args__ = (
        CheckConstraint("file_size > 0", name="positive_file_size"),
        CheckConstraint("file_size <= 10485760", name="max_file_size_10mb"),
        Index("idx_receipts_expense", "expense_id", postgresql_where="deleted_at IS NULL", unique=True),
        {"comment": "Receipt attachments for expenses"}
    )

    # Foreign Key
    expense_id: Mapped[int] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        comment="Associated expense ID"
    )

    # File Information
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original file name"
    )

    file_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Storage path or URL"
    )

    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        comment="File size in bytes"
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="MIME type (e.g., image/jpeg, application/pdf)"
    )

    # Optional Metadata
    thumbnail_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Path to thumbnail image"
    )

    ocr_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Extracted text from OCR"
    )

    # Relationship
    expense: Mapped[Expense] = relationship(
        "Expense",
        back_populates="receipt"
    )

    # Validation
    @validates("file_size")
    def validate_file_size(self, key: str, size: int) -> int:
        """Validate file size."""
        if size <= 0:
            raise ValueError("File size must be greater than 0")

        # 10 MB limit
        if size > 10 * 1024 * 1024:
            raise ValueError("File size cannot exceed 10MB")

        return size

    @validates("mime_type")
    def validate_mime_type(self, key: str, mime_type: str) -> str:
        """Validate MIME type."""
        allowed_types = {
            "image/jpeg",
            "image/jpg",
            "image/png",
            "image/gif",
            "image/webp",
            "application/pdf"
        }

        mime_type = mime_type.lower().strip()

        if mime_type not in allowed_types:
            raise ValueError(f"MIME type must be one of: {', '.join(allowed_types)}")

        return mime_type

    # Utility Methods
    @property
    def file_extension(self) -> str:
        """Get file extension."""
        return self.file_name.rsplit(".", 1)[-1].lower() if "." in self.file_name else ""

    @property
    def formatted_file_size(self) -> str:
        """Get human-readable file size."""
        size = self.file_size

        for unit in ["B", "KB", "MB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024

        return f"{size:.1f} GB"

    @property
    def is_image(self) -> bool:
        """Check if receipt is an image."""
        return self.mime_type.startswith("image/")

    @property
    def is_pdf(self) -> bool:
        """Check if receipt is a PDF."""
        return self.mime_type == "application/pdf"

    def __repr__(self) -> str:
        """String representation."""
        return f"<Receipt(id={self.id}, expense_id={self.expense_id}, file_name='{self.file_name}')>"
