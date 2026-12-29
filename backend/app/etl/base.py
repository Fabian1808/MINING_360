from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Literal

from app.models import DataClassification

IssueSeverity = Literal["error", "warning"]


@dataclass(slots=True)
class ValidationIssue:
    row: int
    field: str
    severity: IssueSeverity
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "row": self.row,
            "field": self.field,
            "severity": self.severity,
            "message": self.message,
        }


@dataclass(slots=True)
class EtlRunReport:
    connector_code: str
    source_code: str
    format: str
    checksum_sha256: str
    row_count: int
    valid_row_count: int
    error_count: int
    warning_count: int
    valid: bool
    periods: list[str] = field(default_factory=list)
    commodities: list[str] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)
    normalized_rows: list[dict[str, Any]] = field(default_factory=list)
    transformations: str = ""

    def issue_row_counts(self) -> tuple[int, int]:
        """Devuelve (filas rechazadas, filas duplicadas) a partir de las incidencias."""
        error_rows = {issue.row for issue in self.issues if issue.severity == "error" and issue.row > 0}
        duplicate_rows = {
            issue.row
            for issue in self.issues
            if issue.severity == "error" and issue.row > 0 and issue.field == "clave_compuesta"
        }
        return len(error_rows - duplicate_rows), len(duplicate_rows)

    def to_dict(self, *, include_rows: bool = False) -> dict[str, Any]:
        rejected_rows, duplicate_rows = self.issue_row_counts()
        payload: dict[str, Any] = {
            "connector_code": self.connector_code,
            "source_code": self.source_code,
            "format": self.format,
            "checksum_sha256": self.checksum_sha256,
            "row_count": self.row_count,
            "valid_row_count": self.valid_row_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "rejected_rows": rejected_rows,
            "duplicate_rows": duplicate_rows,
            "valid": self.valid,
            "periods": self.periods,
            "commodities": self.commodities,
            "issues": [issue.to_dict() for issue in self.issues],
            "transformations": self.transformations,
        }
        if include_rows:
            payload["rows"] = self.normalized_rows
        return payload


def sha256_text(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class EtlConnector:
    code: str
    source_code: str
    name: str
    description: str
    expected_columns: tuple[str, ...]
    default_classification: DataClassification = DataClassification.PUBLIC_REAL

    def describe(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "source_code": self.source_code,
            "name": self.name,
            "description": self.description,
            "expected_columns": list(self.expected_columns),
            "default_classification": self.default_classification.value,
        }

    def validate(self, raw_payload: str, fmt: Literal["csv", "json"]) -> EtlRunReport:
        raise NotImplementedError
