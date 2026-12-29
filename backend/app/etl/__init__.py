from app.etl.adapters import ADAPTERS_NOTE, INTEGRATION_ADAPTERS
from app.etl.base import EtlConnector, EtlRunReport, ValidationIssue
from app.etl.minem_connector import MinemBoletinConnector
from app.etl.oefa_connector import OefaMonitoreoConnector
from app.etl.xlsx import xlsx_payload_to_csv

CONNECTOR_REGISTRY: dict[str, EtlConnector] = {
    MinemBoletinConnector.code: MinemBoletinConnector(),
    OefaMonitoreoConnector.code: OefaMonitoreoConnector(),
}

__all__ = [
    "ADAPTERS_NOTE",
    "CONNECTOR_REGISTRY",
    "EtlConnector",
    "EtlRunReport",
    "INTEGRATION_ADAPTERS",
    "MinemBoletinConnector",
    "OefaMonitoreoConnector",
    "ValidationIssue",
    "xlsx_payload_to_csv",
]
