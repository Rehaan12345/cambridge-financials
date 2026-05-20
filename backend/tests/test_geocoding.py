from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.geocoding import NominatimGeocoder, choose_best_result


class GeocodingTests(unittest.TestCase):
    def test_choose_best_result_prefers_cambridge(self) -> None:
        results = [
            {"lat": "1", "lon": "2", "display_name": "Boston", "address": {"city": "Boston", "state": "Massachusetts"}},
            {"lat": "3", "lon": "4", "display_name": "Cambridge", "address": {"city": "Cambridge", "state": "Massachusetts"}},
        ]
        chosen = choose_best_result(results)
        self.assertEqual(chosen["display_name"], "Cambridge")

    def test_cache_hit_skips_live_request(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_path = Path(tmpdir) / "cache.json"
            cache_path.write_text(
                json.dumps(
                    {
                        "employer::mit": {
                            "lat": 42.36,
                            "lon": -71.09,
                            "display_name": "MIT, Cambridge, Massachusetts",
                            "status": "resolved",
                            "raw": {"display_name": "MIT"},
                        }
                    }
                )
            )
            geocoder = NominatimGeocoder(
                cache_path=cache_path,
                user_agent="test-agent",
                delay_seconds=0,
                enable_live_geocoding=False,
            )
            result = geocoder.geocode_employer("MIT")
            self.assertIsNotNone(result)
            self.assertEqual(result.display_name, "MIT, Cambridge, Massachusetts")

    def test_donor_geocode_uses_structured_request_first(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            geocoder = NominatimGeocoder(
                cache_path=Path(tmpdir) / "cache.json",
                user_agent="test-agent",
                delay_seconds=0,
                enable_live_geocoding=True,
            )
            captured: list[dict] = []

            def fake_request(params):
                captured.append(params)
                return [
                    {
                        "lat": "42.37",
                        "lon": "-71.11",
                        "display_name": "1 Main St, Cambridge, Massachusetts",
                        "address": {"city": "Cambridge", "state": "Massachusetts"},
                    }
                ]

            geocoder._request = fake_request  # type: ignore[method-assign]
            result = geocoder.geocode_donor("1 Main St", "Cambridge", "MA", "02139")
            self.assertIsNotNone(result)
            self.assertEqual(captured[0]["street"], "1 Main St")
            self.assertEqual(captured[0]["city"], "Cambridge")
            self.assertEqual(captured[0]["countrycodes"], "us")


if __name__ == "__main__":
    unittest.main()
