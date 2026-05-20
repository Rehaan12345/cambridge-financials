from __future__ import annotations

import unittest

from app.map_data import build_map_data, scale_linear
from app.models import ContributionRecord, GeocodeResult


class StubGeocoder:
    def geocode_employer(self, employer_name: str):
        return GeocodeResult(
            lat=42.37,
            lon=-71.11,
            display_name=employer_name,
            status="resolved",
            raw={"name": employer_name},
        )

    def geocode_donor(self, address: str, city: str, state: str, zip_code: str):
        return GeocodeResult(
            lat=42.38,
            lon=-71.12,
            display_name=f"{address}, {city}",
            status="resolved",
            raw={"address": address},
        )

    def geocode_city_outline(self, place_name: str):
        return {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[-71.12, 42.36], [-71.10, 42.36], [-71.10, 42.38], [-71.12, 42.38], [-71.12, 42.36]]],
            },
            "properties": {"display_name": place_name},
        }


def record(employer: str, amount: float, contributor: str = "A") -> ContributionRecord:
    return ContributionRecord(
        date="1/1/2026",
        contributor=contributor,
        address="1 Main St",
        city="Cambridge",
        state="MA",
        zip_code="02139",
        occupation="Engineer",
        employer=employer,
        principal_officer="",
        amount=amount,
        cpf_id="1",
        recipient="Recipient",
        tender_type_id="0",
        tender_type_description="Not Specified",
        record_type_id="201",
        record_type_description="Individual",
        source_description="Source",
    )


class MapDataTests(unittest.TestCase):
    def test_employer_names_group_case_insensitively(self) -> None:
        data = build_map_data(
            [record("MIT", 10000, "A"), record("mit", 20000, "B")],
            StubGeocoder(),
        )
        self.assertEqual(len(data.employers), 1)
        self.assertEqual(data.employers[0].donor_count, 2)
        self.assertEqual(len(data.donors), 2)

    def test_amount_scaling_clamps(self) -> None:
        small = scale_linear(5000, 10000, 500000, 7, 22)
        large = scale_linear(700000, 10000, 500000, 7, 22)
        self.assertEqual(small, 7)
        self.assertEqual(large, 22)

    def test_donor_bubbles_aggregate_total_amount(self) -> None:
        data = build_map_data(
            [record("MIT", 10000, "A"), record("MIT", 25000, "A")],
            StubGeocoder(),
        )
        self.assertEqual(len(data.donors), 1)
        self.assertEqual(data.donors[0].total_amount, 35000)
        self.assertEqual(data.donor_details[data.donors[0].id].contribution_count, 2)
        self.assertEqual(len(data.links), 1)


if __name__ == "__main__":
    unittest.main()
