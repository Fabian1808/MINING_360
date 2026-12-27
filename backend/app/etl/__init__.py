from app.etl.base import EtlConnector, EtlRunReport, ValidationIssue
from app.etl.minem_connector import MinemBoletinConnector

CONNECTOR_REGISTRY: dict[str, EtlConnector] = {
    MinemBoletinConnector.code: MinemBoletinConnector(),
}

__all__ = [
    "CONNECTOR_REGISTRY",
    "EtlConnector",
    "EtlRunReport",
    "MinemBoletinConnector",
    "ValidationIssue",
]
