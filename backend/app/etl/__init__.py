from app.etl.base import EtlConnector, EtlRunReport, ValidationIssue
from app.etl.minem_connector import MinemBoletinConnector
from app.etl.oefa_connector import OefaMonitoreoConnector

CONNECTOR_REGISTRY: dict[str, EtlConnector] = {
    MinemBoletinConnector.code: MinemBoletinConnector(),
    OefaMonitoreoConnector.code: OefaMonitoreoConnector(),
}

__all__ = [
    "CONNECTOR_REGISTRY",
    "EtlConnector",
    "EtlRunReport",
    "MinemBoletinConnector",
    "OefaMonitoreoConnector",
    "ValidationIssue",
]
