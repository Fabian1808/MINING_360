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
    "estacion",
    "parametro",
    "valor",
    "limite_eca",
    "unidad",
    "fuente_url",
)


class OefaMonitoreoConnector(EtlConnector):
    """Validador y normalizador de monitoreo ambiental (OEFA / ECA)."""

    code = "oefa_monitoreo_v1"
    source_code = "SRC-OEFA"
    name = "OEFA · Monitoreo Ambiental ECA"
    description = (
        "Valida series de monitoreo ambiental (agua/aire/suelo) comparando contra "
        "límite ECA declarado. Marca excedencias como advertencias sin imputar valores ausentes."
    )
    expected_columns = REQUIRED_COLUMNS

    def _parse(self, raw_payload: str, fmt: Literal["csv", "json"]) -> tuple[list[dict[str, Any]], list[ValidationIssue]]:
        issues: list[ValidationIssue] = []
        if not raw_payload.strip():
            issues.append(ValidationIssue(0, "payload", "error", "El archivo o payload está vacío."))
            return [], issues

        if fmt == "csv":
            reader = csv.DictReader(io.StringIO(raw_payload.strip()))
            headers = {h.strip() for h in (reader.fieldnames or []) if h}
            missing = [col for col in REQUIRED_COLUMNS if col not in headers]
            if missing:
                issues.append(
                    ValidationIssue(
                        1,
                        "headers",
                        "error",
                        f"Faltan columnas obligatorias: {', '.join(missing)}.",
                    )
                )
                return [], issues
            return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader], issues

        try:
            data = json.loads(raw_payload)
        except json.JSONDecodeError as exc:
            issues.append(ValidationIssue(0, "payload", "error", f"JSON inválido: {exc.msg}."))
            return [], issues
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            issues.append(ValidationIssue(0, "payload", "error", "El JSON debe ser una lista de objetos."))
            return [], issues
        return data, issues

    def validate(self, raw_payload: str, fmt: Literal["csv", "json"]) -> EtlRunReport:
        checksum = sha256_text(raw_payload)
        rows, issues = self._parse(raw_payload, fmt)
        normalized: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, str, str]] = set()
        periods: set[str] = set()
        params: set[str] = set()

        for index, row in enumerate(rows, start=1):
            row_errors = 0
            periodo = str(row.get("periodo", "")).strip()
            estacion = str(row.get("estacion", "")).strip().upper()
            parametro = str(row.get("parametro", "")).strip().lower()
            unidad = str(row.get("unidad", "")).strip()
            fuente_url = str(row.get("fuente_url", "")).strip()

            if not PERIOD_PATTERN.match(periodo):
                issues.append(ValidationIssue(index, "periodo", "error", f"Formato inválido '{periodo}'; se espera YYYY-MM."))
                row_errors += 1
            if not estacion:
                issues.append(ValidationIssue(index, "estacion", "error", "Estación obligatoria."))
                row_errors += 1
            if not parametro:
                issues.append(ValidationIssue(index, "parametro", "error", "Parámetro obligatorio."))
                row_errors += 1
            if not fuente_url.startswith(("https://", "http://")):
                issues.append(ValidationIssue(index, "fuente_url", "error", "La URL de fuente debe iniciar con https:// o http://."))
                row_errors += 1

            valor: float | None = None
            raw_val = row.get("valor", "")
            if raw_val in ("", None):
                issues.append(ValidationIssue(index, "valor", "warning", "Medición ausente; se mantiene como nulo."))
            else:
                try:
                    valor = float(str(raw_val).replace(",", ""))
                    if valor < 0:
                        issues.append(ValidationIssue(index, "valor", "error", f"Valor negativo no permitido ({valor})."))
                        row_errors += 1
                except ValueError:
                    issues.append(ValidationIssue(index, "valor", "error", f"Valor no numérico '{raw_val}'."))
                    row_errors += 1

            limite: float | None = None
            raw_lim = row.get("limite_eca", "")
            if raw_lim not in ("", None):
                try:
                    limite = float(str(raw_lim).replace(",", ""))
                    if limite < 0:
                        issues.append(ValidationIssue(index, "limite_eca", "error", "Límite ECA negativo no permitido."))
                        row_errors += 1
                except ValueError:
                    issues.append(ValidationIssue(index, "limite_eca", "error", f"Límite ECA no numérico '{raw_lim}'."))
                    row_errors += 1

            if valor is not None and limite is not None and valor > limite:
                issues.append(
                    ValidationIssue(
                        index,
                        "valor",
                        "warning",
                        f"Excedencia ECA en {estacion}/{parametro}: {valor} > {limite} {unidad}.",
                    )
                )

            dup_key = (periodo, estacion, parametro)
            if periodo and estacion and parametro:
                if dup_key in seen_keys:
                    issues.append(
                        ValidationIssue(index, "clave_compuesta", "error", f"Duplicado para ({periodo}, {estacion}, {parametro}).")
                    )
                    row_errors += 1
                else:
                    seen_keys.add(dup_key)

            if row_errors == 0:
                periods.add(periodo)
                params.add(parametro)
                normalized.append(
                    {
                        "periodo": periodo,
                        "estacion": estacion,
                        "parametro": parametro,
                        "valor": valor,
                        "limite_eca": limite,
                        "unidad": unidad or "mg/L",
                        "fuente_url": fuente_url,
                        "excede_eca": bool(valor is not None and limite is not None and valor > limite),
                    }
                )

        error_count = sum(1 for i in issues if i.severity == "error")
        warning_count = sum(1 for i in issues if i.severity == "warning")
        return EtlRunReport(
            connector_code=self.code,
            source_code=self.source_code,
            format=fmt,
            checksum_sha256=checksum,
            row_count=len(rows),
            valid_row_count=len(normalized),
            error_count=error_count,
            warning_count=warning_count,
            valid=bool(rows) and error_count == 0,
            periods=sorted(periods),
            commodities=sorted(params),
            issues=issues,
            normalized_rows=normalized,
            transformations=(
                f"Normalización estación uppercase y parámetro lowercase, evaluación ECA sin imputar nulos, "
                f"deduplicación por (periodo, estacion, parametro) y SHA-256={checksum[:12]}."
            ),
        )
