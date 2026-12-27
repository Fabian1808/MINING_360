#!/usr/bin/env python3
"""Sincronización HTTP segura de fuentes públicas hacia los conectores ETL de MINING 360.

Uso:
  python scripts/sync_public_sources.py --url https://... --connector minem_boletin_v1 --dry-run
  python scripts/sync_public_sources.py --url https://... --connector oefa_monitoreo_v1 \
      --dataset-code DS-OEFA-2026-12 --dataset-name "OEFA Dic 2026" --api http://127.0.0.1:8010/api/v1 --token <JWT>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.etl import CONNECTOR_REGISTRY  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Descarga, valida y opcionalmente ingesta una serie pública.")
    parser.add_argument("--url", required=True, help="URL HTTPS/HTTP del recurso CSV o JSON.")
    parser.add_argument("--connector", required=True, choices=sorted(CONNECTOR_REGISTRY))
    parser.add_argument("--format", choices=("csv", "json"), default="csv")
    parser.add_argument("--dry-run", action="store_true", help="Solo descarga y valida; no llama /etl/ingest.")
    parser.add_argument("--api", default="http://127.0.0.1:8010/api/v1")
    parser.add_argument("--token", default="", help="Bearer JWT con permiso etl:manage.")
    parser.add_argument("--dataset-code", default="")
    parser.add_argument("--dataset-name", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()

    if not args.url.startswith(("https://", "http://")):
        print("Error: --url debe iniciar con https:// o http://", file=sys.stderr)
        return 2

    with httpx.Client(timeout=args.timeout, follow_redirects=True) as client:
        resp = client.get(args.url)
        resp.raise_for_status()
        payload = resp.text

    report = CONNECTOR_REGISTRY[args.connector].validate(payload, args.format)
    print(json.dumps(report.to_dict(include_rows=False), indent=2, ensure_ascii=False))
    if not report.valid:
        return 1
    if args.dry_run:
        return 0

    if not args.token or not args.dataset_code or not args.dataset_name:
        print("Error: para ingestar se requieren --token, --dataset-code y --dataset-name.", file=sys.stderr)
        return 2

    with httpx.Client(timeout=args.timeout) as client:
        ing = client.post(
            f"{args.api.rstrip('/')}/etl/ingest",
            headers={"Authorization": f"Bearer {args.token}"},
            json={
                "connector_code": args.connector,
                "format": args.format,
                "payload": payload,
                "dataset_code": args.dataset_code,
                "dataset_name": args.dataset_name,
                "source_url": args.url,
                "classification": "public_real",
            },
        )
        print(f"HTTP {ing.status_code}: {ing.text}")
        return 0 if ing.status_code in (200, 201) else 1


if __name__ == "__main__":
    raise SystemExit(main())
