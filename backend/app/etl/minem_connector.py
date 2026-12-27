from __future__ import annotations

import csv
import io
import json
import re
from typing import Any, Literal

from app.etl.base import EtlConnector, EtlRunReport, ValidationIssue, sha256_text

PERIOD_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
REQUIRED_COLUMNS: tuple[str, ...] = (
    "periodo",
    "region",
    "producto",
    "volumen_tmf",
    "unidad",
    "fuente_url",
)


class MinemBoletinConnector(EtlConnector):
    """Validador y normalizador de series del Boletín Estadístico Minero (MINEM)."""

    code = "minem_boletin_v1"
    source_code = "SRC-MINEM"
    name = "MINEM · Boletín Estadístico Minero"
    description = (
        "Ingesta y validación de producción metálica regional en CSV/JSON con control "
        "de columnas obligatorias, periodo YYYY-MM, rangos numéricos no negativos, "
        "duplicados y URL oficial de trazabilidad."
    )
    expected_columns = REQUIRED_COLUMNS

    def _parse(self, raw_payload: str, fmt: Literal["csv", "json"]) -> tuple[list[dict[str, Any]], list[ValidationIssue]]:
        issues: list[ValidationIssue] = []
        if not raw_payload.strip():
            issues.append(ValidationIssue(row=0, field="payload", severity="error", message="El archivo o payload está vacío."))
            return [], issues

        if fmt == "csv":
            reader = csv.DictReader(io.StringIO(raw_payload.strip()))
            headers = {h.strip() for h in (reader.fieldnames or []) if h}
            missing = [col for col in REQUIRED_COLUMNS if col not in headers]
            if missing:
                issues.append(
                    ValidationIssue(
                        row=1,
                        field="headers",
                        severity="error",
                        message=f"Faltan columnas obligatorias: {', '.join(missing)}.",
                    )
                )
                return [], issues
            rows = [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]
            return rows, issues

        try:
            data = json.loads(raw_payload)
        except json.JSONDecodeError as exc:
            issues.append(
                ValidationIssue(row=0, field="payload", severity="error", message=f"JSON inválido: {exc.msg}.")
            )
            return [], issues
        if not isinstance(data, list):
            issues.append(
                ValidationIssue(row=0, field="payload", severity="error", message="El payload JSON debe ser una lista de registros.")
            )
            return [], issues
        rows = [item for item in data if isinstance(item, dict)]
        if len(rows) != len(data):
            issues.append(
                ValidationIssue(row=0, field="payload", severity="error", message="Todos los elementos JSON deben ser objetos.")
            )
        return rows, issues

    def validate(self, raw_payload: str, fmt: Literal["csv", "json"]) -> EtlRunReport:
        checksum = sha256_text(raw_payload)
        rows, issues = self._parse(raw_payload, fmt)
        normalized: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, str, str]] = set()
        periods: set[str] = set()
        commodities: set[str] = set()

        for index, row in enumerate(rows, start=1):
            row_errors = 0
            periodo = str(row.get("periodo", "")).strip()
            region = str(row.get("region", "")).strip()
            producto = str(row.get("producto", "")).strip().lower()
            unidad = str(row.get("unidad", "")).strip()
            fuente_url = str(row.get("fuente_url", "")).strip()
            raw_vol = row.get("volumen_tmf", "")

            if not PERIOD_PATTERN.match(periodo):
                issues.append(ValidationIssue(index, "periodo", "error", f"Formato inválido '{periodo}'; se espera YYYY-MM."))
                row_errors += 1
            if not region:
                issues.append(ValidationIssue(index, "region", "error", "Región obligatoria."))
                row_errors += 1
            if not producto:
                issues.append(ValidationIssue(index, "producto", "error", "Producto obligatorio."))
                row_errors += 1
            if not unidad:
                issues.append(ValidationIssue(index, "unidad", "warning", "Unidad vacía; se recomienda especificar TMF o unidad oficial."))
            if not fuente_url.startswith(("https://", "http://")):
                issues.append(ValidationIssue(index, "fuente_url", "error", "La URL de fuente debe iniciar con https:// o http://."))
                row_errors += 1

            volumen: float | None = None
            if raw_vol in ("", None):
                issues.append(ValidationIssue(index, "volumen_tmf", "warning", "Valor ausente; se conserva como nulo (no se imputa cero)."))
            else:
                try:
                    volumen = float(str(raw_vol).replace(",", ""))
                    if volumen < 0:
                        issues.append(ValidationIssue(index, "volumen_tmf", "error", f"Volumen negativo no permitido ({volumen})."))
                        row_errors += 1
                except ValueError:
                    issues.append(ValidationIssue(index, "volumen_tmf", "error", f"Volumen no numérico '{raw_vol}'."))
                    row_errors += 1

            dup_key = (periodo, region.lower(), producto)
            if periodo and region and producto:
                if dup_key in seen_keys:
                    issues.append(
                        ValidationIssue(
                            index,
                            "clave_compuesta",
                            "error",
                            f"Registro duplicado para ({periodo}, {region}, {producto}).",
                        )
                    )
                    row_errors += 1
                else:
                    seen_keys.add(dup_key)

            if row_errors == 0:
                periods.add(periodo)
                commodities.add(producto)
                normalized.append(
                    {
                        "periodo": periodo,
                        "region": region,
                        "producto": producto,
                        "volumen_tmf": volumen,
                        "unidad": unidad or "TMF",
                        "fuente_url": fuente_url,
                    }
                )

        if rows and not normalized and not any(i.severity == "error" for i in issues):
            issues.append(ValidationIssue(0, "payload", "error", "Ninguna fila válida para ingestar."))

        error_count = sum(1 for issue in issues if issue.severity == "error")
        warning_count = sum(1 for issue in issues if issue.severity == "warning")
        valid = bool(rows) and error_count == 0
        transformations = (
            f"Normalización trim/lowercase en producto, parseo numérico de volumen_tmf sin imputación "
            f"de nulos, deduplicación por (periodo, region, producto) y checksum SHA-256={checksum[:12]}."
        )
        return EtlRunReport(
            connector_code=self.code,
            source_code=self.source_code,
            format=fmt,
            checksum_sha256=checksum,
            row_count=len(rows),
            valid_row_count=len(normalized),
            error_count=error_count,
            warning_count=warning_count,
            valid=valid,
            periods=sorted(periods),
            commodities=sorted(commodities),
            issues=issues,
            normalized_rows=normalized,
            transformations=transformations,
        )
