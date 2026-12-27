# 04 · Inventario de áreas

## Resumen

| Métrica | Valor |
| --- | ---: |
| Dominios | 13 |
| Áreas (incluye todos los niveles) | 185 |
| KPI definidos | 35 (16 ejecutivos + 19 operativos) |
| Dominios con datos en el período | 9 de 13 con al menos un KPI observado |

El inventario se expone en `GET /api/v1/areas` como árbol por dominio y en `GET /api/v1/areas/{code}` como detalle trazable. Los códigos son estables y se usan en URLs (`/areas/{code}`) y búsqueda.

## Dominios

| Código | Nombre | Áreas | Estado agregado |
| --- | --- | ---: | --- |
| `corporate` | Dirección y Gestión Corporativa | 11 | Desviación moderada |
| `geology` | Exploración y Geología | 12 | Sin indicadores cargados |
| `mining_ops` | Planeamiento y Operaciones Mina | 16 | Desviación moderada |
| `processing` | Planta de Procesamiento | 16 | Desviación moderada |
| `maintenance` | Mantenimiento y Confiabilidad | 17 | Desviación crítica |
| `supply_chain` | Logística y Abastecimiento | 17 | Desviación crítica |
| `contracts_projects` | Contratos y Proyectos | 18 | Desviación crítica |
| `finance` | Finanzas y Control de Gestión | 15 | Desviación moderada |
| `hse` | SSOMA y Medio Ambiente | 17 | Desviación moderada |
| `hr_services` | Personas y Servicios Generales | 15 | Sin indicadores cargados |
| `technology` | Tecnología y Transformación Digital | 15 | En plan |
| `commercial` | Comercialización y Comunidad | 12 | Desviación moderada |
| `legal` | Asesoría Legal y Cumplimiento | 4 | Sin indicadores cargados |
| **Total** | | **185** | |

Estados: `en_plan` = «En plan», `alerta` = «Desviación moderada», `critico` = «Desviación crítica», `sin_datos` = «Sin datos» o «Sin indicadores cargados» a nivel de dominio sin KPI.

Tres dominios (`geology`, `hr_services`, `legal`) no tienen indicadores cargados en la Fase 1; se muestran explícitamente como «Sin indicadores cargados», no como cero ni en plan.

## Estructura jerárquica

- Cada dominio contiene áreas raíz; un área puede tener subáreas (`parent_id`).
- El inventario anida las subáreas bajo su padre; no se duplican en la raíz del dominio.
- El contador `area_count` del dominio incluye todos los niveles; `kpi_count` de un área del árbol agrega los KPI propios y los de sus subáreas.
- El detalle de un área incluye `path` (cadena de ancestros), `children` (subáreas directas) y registros asociados.

Ejemplo de jerarquía:

```text
processing · Planta de Procesamiento (16 áreas)
└── PLA-PRO · Planta Concentradora (15 subáreas, 6 KPI directos)
    ├── PLA-CH · Chancado
    ├── PLA-MO · Molienda
    ├── PLA-FL · Flotación
    ├── PLA-LX · Lixiviación
    ├── PLA-ES · Espesamiento
    ├── PLA-FI · Filtrado
    ├── PLA-RM · Recuperación Metalúrgica
    ├── PLA-LQ · Laboratorio Químico
    ├── PLA-LM · Laboratorio Metalúrgico
    ├── PLA-BM · Balance Metalúrgico
    ├── PLA-RE · Gestión de Relaves
    ├── PLA-AG · Tratamiento de Aguas
    ├── PLA-FU · Fundición
    ├── PLA-REF · Refinación
    └── PLA-CC · Control de Calidad
```

## Contrato del inventario (`GET /api/v1/areas`)

Respuesta:

```json
{
  "total_domains": 13,
  "total_areas": 185,
  "domains": [
    {
      "code": "processing",
      "name": "Planta de Procesamiento",
      "description": "...",
      "status": "alerta",
      "status_label": "Desviación moderada",
      "area_count": 16,
      "areas": [
        {
          "code": "PLA-PRO",
          "name": "Planta Concentradora",
          "owner_role": "...",
          "kpi_count": 9,
          "children": []
        }
      ]
    }
  ]
}
```

Cada nodo incluye código, nombre, responsable (`owner_role`), estado y contadores; el árbol se recorre en la UI con expansión/colapso.

## Detalle de área (`GET /api/v1/areas/{code}`)

Secciones devueltas:

| Campo | Descripción |
| --- | --- |
| `area` | Entidad del área: código, nombre, dominio, padre, descripción, responsable |
| `domain` | Dominio de pertenencia |
| `path` | Ancestros desde la raíz del dominio hasta el área |
| `status` / `status_label` | Estado agregado del área |
| `children` | Subáreas directas con estado y contadores |
| `kpis` | KPI del área y de sus instalaciones, con valor, meta, estado, motivo y dataset |
| `budget_lines` | Líneas OPEX/CAPEX del área |
| `installations` | Instalaciones del gemelo vinculadas al área |
| `assets` | Activos de mantenimiento del área o sus instalaciones |
| `materials` | Materiales e insumos asociados |
| `contracts` | Contratos del área con `expiry_status` y `expiry_label` |
| `projects` | Proyectos con SPI, CPI y varianza de cronograma |
| `incidents` | Incidentes HSE |
| `process_stages` | Etapas de la cadena de valor ejecutadas por el área |
| `datasets` | Datasets utilizados por los registros del área, deduplicados por código |

### Ejemplo: `PLA-PRO` · Planta Concentradora

- Estado: `alerta`.
- 15 subáreas directas (`PLA-CH` … `PLA-CC`).
- 6 KPI directos: `EXEC-PROD`, `KPI-PLA-AGUA`, `KPI-PLA-DISP`, `KPI-PLA-ENER`, `KPI-PLA-REC`, `KPI-PLA-TRIT`.
- 2 líneas de presupuesto, 1 instalación (`INST-PLANTA-01`), 2 activos (`ESP-01`, `MOL-01`).
- 3 datasets distintos en la respuesta de detalle (`DS-DEMO-OPS-2026-12`, `DS-DEMO-MNT-2026-12`, `DS-DEMO-FIN-2026-12`), deduplicados por código.
- 3 grupos de etapas del proceso.
- Sin materiales, contratos, proyectos ni incidentes propios.

### Ejemplo: `PLA-CH` · Chancado

- Área hija de `PLA-PRO`; `path` = `[PLA-PRO, PLA-CH]`.
- Etapa `CHA`; instalación `INST-CHAN-01`; 1 KPI (`KPI-PLA-CHAN`); dataset `synthetic_demo`.

### Ejemplo: `GEO-EX` · Exploración Geológica

- Estado `sin_datos`, KPI vacío, datasets vacíos, activos vacíos y presupuesto vacío.
- Sigue mostrando 11 subáreas y la etapa `EXP` de la cadena de valor: la ausencia de indicadores no oculta la estructura organizacional y de proceso.

### Ejemplos de registros de negocio

| Área | Registros relevantes |
| --- | --- |
| `MAN-RP` | 6 materiales (5 en `bajo_minimo`, 1 `normal`); 1 contrato vigente por 45 días |
| `LOG-TR` | 1 contrato `CTR-2026-003` por vencer en 28 días |
| `MIN-DM` | 1 proyecto `PRY-003` con SPI 0.891, CPI 1.108 y varianza < −5 pp |
| `CYP-PMO` | 1 proyecto `PRY-002` (SPI 1.10, CPI 1.19) |
| `PLA-MO` | 1 incidente HSE |
| `PLA-ES` | 1 proyecto `PRY-004` (SPI 1.044, CPI 1.044) |

## Reglas de presentación

- Sin KPI: estado `sin_datos`, etiqueta «Sin datos»; el panel de indicadores muestra un estado vacío explicativo.
- La UI nunca calcula valores de negocio; muestra los derivados del API.
- Los códigos y nombres usan español; los estados internos usan snake_case en inglés (`en_plan`, `alerta`, `critico`, `sin_datos`).
- La búsqueda global (`/api/v1/search?q=`) indexa áreas, instalaciones, KPI, activos, proyectos y contratos; devuelve `href` para navegación directa.
