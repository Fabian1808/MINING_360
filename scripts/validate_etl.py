#!/usr/bin/env python3
"""Validador CLI offline para archivos CSV/JSON con los conectores ETL de MINING 360."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.etl import CONNECTOR_REGISTRY  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida un archivo CSV/JSON con un conector ETL.")
    parser.add_argument("file", type=Path, help="Ruta al archivo CSV o JSON.")
    parser.add_argument("--connector", default="minem_boletin_v1", choices=sorted(CONNECTOR_REGISTRY))
    parser.add_argument("--format", choices=("csv", "json"), default=None)
    args = parser.parse_args()

    fmt = args.format or ("json" if args.file.suffix.lower() == ".json" else "csv")
    raw = args.file.read_text(encoding="utf-8")
    report = CONNECTOR_REGISTRY[args.connector].validate(raw, fmt)
    print(json.dumps(report.to_dict(include_rows=False), indent=2, ensure_ascii=False))
    return 0 if report.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
