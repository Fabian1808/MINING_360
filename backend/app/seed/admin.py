"""Bootstrap idempotente del administrador configurado por variables de entorno.

Uso:
    python -m app.seed.admin

Se ejecuta en cada arranque del backend (ver `entrypoint.sh`). Si `ADMIN_EMAIL` o
`ADMIN_PASSWORD` no están definidos no hace nada. No requiere que la semilla de
datos de demostración esté habilitada.
"""

from __future__ import annotations

import logging

from app.db.session import SessionLocal
from app.seed.run import ensure_admin_user


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        ensure_admin_user(db)


if __name__ == "__main__":
    main()
