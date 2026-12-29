"""Adaptadores de integración documentados en estado stub (Fase 7).

Los adaptadores describen el contrato técnico previsto para conectar sistemas
empresariales reales. Ninguno realiza llamadas salientes ni solicita credenciales
en este entorno de demostración: solo exponen su ficha y requisitos de configuración.
"""

from __future__ import annotations

from typing import Any

INTEGRATION_ADAPTERS: tuple[dict[str, Any], ...] = (
    {
        "code": "msgraph_entra_v1",
        "name": "Microsoft Graph / Entra ID",
        "category": "Identidad y organización",
        "source_system": "Microsoft 365 / Entra ID",
        "protocol": "REST · OAuth 2.0 client credentials",
        "status": "stub",
        "status_label": "Adaptador stub · sin conexión",
        "description": (
            "Sincronizaría el organigrama, usuarios y centros de trabajo desde Entra ID "
            "y Microsoft Graph con mapeo de jefaturas y gerencia."
        ),
        "capabilities": ["organigrama", "directorio de usuarios", "unidades organizativas"],
        "required_config": ["tenant_id", "client_id", "client_secret_ref", "scope"],
        "notes": "Requiere consentimiento del administrador de Entra ID y almacenamiento seguro del secreto.",
    },
    {
        "code": "sap_erp_v1",
        "name": "SAP ERP",
        "category": "Operación y finanzas",
        "source_system": "SAP S/4HANA",
        "protocol": "OData / exportación CSV",
        "status": "stub",
        "status_label": "Adaptador stub · sin conexión",
        "description": (
            "Importaría órdenes de compra, centro de costos y presupuesto desde SAP "
            "hacia las entidades de logística y finanzas."
        ),
        "capabilities": ["órdenes de compra", "presupuesto y costos", "maestros de materiales"],
        "required_config": ["base_url", "client", "service_user_ref", "entity_sets"],
        "notes": "Los datos reales de SAP requieren clasificación authorized_business y acuerdo de acceso.",
    },
    {
        "code": "gis_geojson_v1",
        "name": "GIS · GeoJSON / SHP / GPKG",
        "category": "Territorio y activos",
        "source_system": "ArcGIS / QGIS / GeoServer",
        "protocol": "OGC API / archivos vectoriales",
        "status": "stub",
        "status_label": "Adaptador stub · sin conexión",
        "description": (
            "Cargaría capas geoespaciales de concesiones, tajos, botaderos y rutas "
            "para enlazarlas con áreas e instalaciones del gemelo digital."
        ),
        "capabilities": ["concesiones", "polígonos de operación", "rutas y accesos"],
        "required_config": ["service_url", "layer_ids", "crs", "api_key_ref"],
        "notes": "La geometría se validaría con SRID y se asociaría por código de área o instalación.",
    },
    {
        "code": "cad_bim_ifc_v1",
        "name": "CAD / BIM · IFC / DXF / GLB",
        "category": "Ingeniería y activos",
        "source_system": "Revit / AutoCAD / BIM 360",
        "protocol": "Archivos IFC/DXF/GLB y almacenamiento documental",
        "status": "stub",
        "status_label": "Adaptador stub · sin conexión",
        "description": (
            "Registraría modelos de planta y planos de ingeniería para vincular "
            "activos físicos y documentos controlados con cada instalación."
        ),
        "capabilities": ["modelos 3D", "planos", "jerarquía de activos"],
        "required_config": ["storage_container", "model_index", "document_library_ref"],
        "notes": "Los modelos se almacenarían como activos versionados con licencia y control de cambios.",
    },
)

ADAPTERS_NOTE = (
    "Adaptadores stub documentados: definen contrato, alcance y configuración requerida, "
    "pero no ejecutan conexiones reales ni consultan sistemas externos."
)
