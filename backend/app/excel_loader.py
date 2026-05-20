from __future__ import annotations

import logging
from collections.abc import Iterable
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from .models import ContributionRecord


LOGGER = logging.getLogger(__name__)

NS = {
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

EXPECTED_HEADERS = [
    "Date",
    "Contributor",
    "Address",
    "City",
    "State",
    "Zip",
    "Occupation",
    "Employer",
    "Principal Officer",
    "Amount",
    "CPF ID",
    "Recipient",
    "Tender Type ID",
    "Tender Type Description",
    "Record Type ID",
    "Record Type Description",
    "Source Description",
]


def _shared_strings(archive: ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []

    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    strings: list[str] = []
    for item in root.findall("main:si", NS):
        strings.append("".join(text.text or "" for text in item.iterfind(".//main:t", NS)))
    return strings


def _sheet_target(archive: ZipFile, sheet_name: str) -> str:
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

    for sheet in workbook.findall("main:sheets/main:sheet", NS):
        if sheet.attrib.get("name") == sheet_name:
            rel_id = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            return f"xl/{rel_map[rel_id]}"
    raise ValueError(f"Worksheet '{sheet_name}' not found")


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> str:
    value = cell.find("main:v", NS)
    if value is None:
        return ""
    raw = value.text or ""
    if cell.attrib.get("t") == "s":
        return shared_strings[int(raw)]
    return raw


def _iter_rows(path: Path, sheet_name: str) -> Iterable[list[str]]:
    with ZipFile(path) as archive:
        shared_strings = _shared_strings(archive)
        sheet_xml = ET.fromstring(archive.read(_sheet_target(archive, sheet_name)))
        sheet_data = sheet_xml.find("main:sheetData", NS)
        if sheet_data is None:
            return
        for row in sheet_data.findall("main:row", NS):
            yield [_cell_value(cell, shared_strings) for cell in row.findall("main:c", NS)]


def _parse_amount(raw_amount: str) -> float | None:
    try:
        return float(str(raw_amount).replace(",", "").strip())
    except ValueError:
        return None


def _is_blank(value: str) -> bool:
    normalized = " ".join(str(value).split()).strip().lower()
    return not normalized or normalized in {"nan", "none", "null"}


def load_contributions(path: Path, sheet_name: str = "Contributions") -> list[ContributionRecord]:
    rows = list(_iter_rows(path, sheet_name))
    if not rows:
        return []

    headers = rows[0]
    if headers[: len(EXPECTED_HEADERS)] != EXPECTED_HEADERS:
        raise ValueError(f"Unexpected worksheet headers: {headers}")

    records: list[ContributionRecord] = []
    for index, row in enumerate(rows[1:], start=2):
        if len(row) < len(EXPECTED_HEADERS):
            row = row + [""] * (len(EXPECTED_HEADERS) - len(row))

        amount = _parse_amount(row[9])
        if amount is None:
            LOGGER.warning("Skipping row %s due to malformed amount: %s", index, row[9])
            continue

        employer = row[7]
        if _is_blank(employer) or " ".join(employer.split()).strip().lower() == "retired":
            continue

        records.append(
            ContributionRecord(
                date=row[0],
                contributor=row[1],
                address=row[2],
                city=row[3],
                state=row[4],
                zip_code=row[5],
                occupation=row[6],
                employer=employer,
                principal_officer=row[8],
                amount=amount,
                cpf_id=row[10],
                recipient=row[11],
                tender_type_id=row[12],
                tender_type_description=row[13],
                record_type_id=row[14],
                record_type_description=row[15],
                source_description=row[16],
            )
        )
    return records
