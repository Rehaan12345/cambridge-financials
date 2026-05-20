from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.excel_loader import load_contributions


WORKBOOK = Path(__file__).resolve().parents[2] / "ocpf-2026-reports" / "ocpf-output.xlsx"


class ExcelLoaderTests(unittest.TestCase):
    def test_real_workbook_loads_non_empty_rows(self) -> None:
        records = load_contributions(WORKBOOK)
        self.assertGreater(len(records), 0)

    def test_retired_employers_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "mock.xlsx"
            self._write_workbook(
                path,
                [
                    ["Date", "Contributor", "Address", "City", "State", "Zip", "Occupation", "Employer", "Principal Officer", "Amount", "CPF ID", "Recipient", "Tender Type ID", "Tender Type Description", "Record Type ID", "Record Type Description", "Source Description"],
                    ["1/1/2026", "Person A", "1 Main", "Cambridge", "MA", "02139", "", "Retired", "", "10000", "1", "Recipient", "0", "", "201", "Individual", ""],
                    ["1/1/2026", "Person B", "2 Main", "Cambridge", "MA", "02139", "", "MIT", "", "20000", "2", "Recipient", "0", "", "201", "Individual", ""],
                ],
            )
            records = load_contributions(path)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].employer, "MIT")

    def _write_workbook(self, path: Path, rows: list[list[str]]) -> None:
        from zipfile import ZipFile

        content_types = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>
</Types>"""
        rels = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""
        workbook = """<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Contributions" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>"""
        workbook_rels = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>
</Relationships>"""

        shared_string_items: list[str] = []
        string_index: dict[str, int] = {}

        def sst_index(value: str) -> int:
            if value not in string_index:
                string_index[value] = len(shared_string_items)
                shared_string_items.append(value)
            return string_index[value]

        row_xml: list[str] = []
        for row_num, row in enumerate(rows, start=1):
            cells = []
            for col_num, value in enumerate(row, start=1):
                idx = sst_index(value)
                col = chr(64 + col_num)
                cells.append(f'<c r="{col}{row_num}" t="s"><v>{idx}</v></c>')
            row_xml.append(f'<row r="{row_num}">{"".join(cells)}</row>')

        sheet = f"""<?xml version="1.0" encoding="UTF-8"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheetData>
    {''.join(row_xml)}
  </sheetData>
</worksheet>"""
        shared_strings = """<?xml version="1.0" encoding="UTF-8"?>
<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{count}" uniqueCount="{count}">
  {items}
</sst>""".format(
            count=len(shared_string_items),
            items="".join(f"<si><t>{value}</t></si>" for value in shared_string_items),
        )

        with ZipFile(path, "w") as archive:
            archive.writestr("[Content_Types].xml", content_types)
            archive.writestr("_rels/.rels", rels)
            archive.writestr("xl/workbook.xml", workbook)
            archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
            archive.writestr("xl/worksheets/sheet1.xml", sheet)
            archive.writestr("xl/sharedStrings.xml", shared_strings)


if __name__ == "__main__":
    unittest.main()
