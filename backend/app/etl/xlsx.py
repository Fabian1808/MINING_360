"""Conversión mínima de libros XLSX a CSV usando solo la biblioteca estándar.

No pretende reemplazar a un motor de hojas de cálculo: lee la primera hoja del
libro, respeta celdas de texto compartido o en línea y devuelve un CSV con
encabezados para reutilizar los validadores ETL existentes. Las fórmulas, estilos,
fechas serializadas y hojas adicionales se ignoran de forma explícita.
"""

from __future__ import annotations

import base64
import binascii
import csv
import io
import re
import zipfile
from xml.etree import ElementTree as ET

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_CELL_REF_RE = re.compile(r"^([A-Z]+)")
_MAX_ROWS = 10_000
_MAX_COLUMNS = 80


def _column_index(ref: str) -> int:
    match = _CELL_REF_RE.match(ref or "")
    if not match:
        return 0
    index = 0
    for char in match.group(1):
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def _string_value(node: ET.Element) -> str:
    return "".join(part.text or "" for part in node.iter(f"{_NS}t"))


def _decode_payload(payload: str) -> bytes:
    raw = payload.strip()
    if raw.startswith("data:") and "," in raw:
        raw = raw.split(",", 1)[1]
    try:
        return base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("El archivo Excel debe enviarse codificado en base64 válido.") from exc


def xlsx_payload_to_csv(payload: str) -> str:
    """Convierte la primera hoja de un XLSX (base64) en texto CSV."""
    data = _decode_payload(payload)
    if not data:
        raise ValueError("El archivo Excel está vacío.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("El archivo no es un libro XLSX válido.") from exc

    with archive:
        names = set(archive.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            try:
                shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            except ET.ParseError as exc:
                raise ValueError("El archivo Excel tiene cadenas compartidas dañadas.") from exc
            shared = [_string_value(item) for item in shared_root.findall(f"{_NS}si")]

        sheets = sorted(
            name
            for name in names
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        )
        if not sheets:
            raise ValueError("El libro XLSX no contiene hojas de cálculo legibles.")

        try:
            sheet_root = ET.fromstring(archive.read(sheets[0]))
        except ET.ParseError as exc:
            raise ValueError("La primera hoja del libro XLSX está dañada.") from exc

    parsed_rows: list[list[str]] = []
    for row in sheet_root.iter(f"{_NS}row"):
        if len(parsed_rows) >= _MAX_ROWS:
            raise ValueError(f"La hoja supera el límite de {_MAX_ROWS} filas para importación.")
        cells: dict[int, str] = {}
        next_index = 0
        for cell in row.findall(f"{_NS}c"):
            index = _column_index(cell.get("r", "")) if cell.get("r") else next_index
            if index >= _MAX_COLUMNS:
                continue
            next_index = index + 1
            cell_type = cell.get("t")
            value_node = cell.find(f"{_NS}v")
            if cell_type == "inlineStr":
                inline = cell.find(f"{_NS}is")
                value = _string_value(inline) if inline is not None else ""
            elif cell_type == "s" and value_node is not None and value_node.text:
                try:
                    value = shared[int(value_node.text)]
                except (ValueError, IndexError) as exc:
                    raise ValueError("El archivo Excel referencia una cadena compartida inexistente.") from exc
            elif cell_type == "b" and value_node is not None:
                value = "TRUE" if value_node.text == "1" else "FALSE"
            else:
                value = value_node.text if value_node is not None and value_node.text else ""
            cells[index] = value
        if not cells:
            continue
        width = max(cells) + 1
        parsed_rows.append([cells.get(index, "") for index in range(width)])

    if not parsed_rows:
        raise ValueError("La primera hoja del libro XLSX no contiene filas.")
    width = max(len(row) for row in parsed_rows)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    for row in parsed_rows:
        writer.writerow(row + [""] * (width - len(row)))
    return output.getvalue().strip()
