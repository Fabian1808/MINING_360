"""Regeneración determinística de datos DEMO de MINING 360.

Uso:
    python -m app.seed.regenerate_demo

Borra y vuelve a generar las series de 12 meses (KPI + producción diaria) y las
entidades operativas sintéticas (órdenes de trabajo, logística, comercial, HSE,
RRHH, hitos e importaciones). No modifica catálogos base, usuarios ni entidades
de gobierno de datos.
"""

from __future__ import annotations

import logging
from datetime import date

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import Company
from app.seed.run import (
    ensure_digital_twin_hierarchy,
    ensure_org_reference_data,
    regenerate_operational_history,
)

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    import app.models  # noqa: F401

    with SessionLocal() as db:
        company = db.scalar(select(Company).where(Company.code == "EMP-DEMO"))
        if company is None:
            raise SystemExit("La base no contiene la semilla base MINING 360; ejecuta app.seed.run primero.")
        ensure_org_reference_data(db)
        ensure_digital_twin_hierarchy(db)
        counts = regenerate_operational_history(db)
        logger.info(
            "Datos DEMO regenerados al corte %s: %s",
            date.fromisoformat(get_settings().demo_as_of).isoformat(),
            counts,
        )


if __name__ == "__main__":
    main()
