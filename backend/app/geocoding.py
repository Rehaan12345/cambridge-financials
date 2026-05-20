from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .models import GeocodeResult


LOGGER = logging.getLogger(__name__)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def _normalize(value: str) -> str:
    return " ".join(value.split()).strip().lower()


def _address_is_cambridge(address: dict[str, Any]) -> bool:
    values = {str(value).strip().lower() for value in address.values() if value}
    return "cambridge" in values and ("ma" in values or "massachusetts" in values)


def _address_is_massachusetts(address: dict[str, Any]) -> bool:
    values = {str(value).strip().lower() for value in address.values() if value}
    return "ma" in values or "massachusetts" in values


def choose_best_result(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not results:
        return None

    cambridge = [item for item in results if _address_is_cambridge(item.get("address", {}))]
    if cambridge:
        return cambridge[0]

    massachusetts = [item for item in results if _address_is_massachusetts(item.get("address", {}))]
    if massachusetts:
        return massachusetts[0]

    return results[0]


class NominatimGeocoder:
    def __init__(
        self,
        cache_path: Path,
        user_agent: str,
        delay_seconds: float,
        enable_live_geocoding: bool,
    ) -> None:
        self.cache_path = cache_path
        self.user_agent = user_agent
        self.delay_seconds = delay_seconds
        self.enable_live_geocoding = enable_live_geocoding
        self._lock = Lock()
        self._last_request_at = 0.0
        self._cache = self._load_cache()

    def cache_size(self) -> int:
        return len(self._cache)

    def _load_cache(self) -> dict[str, dict[str, Any]]:
        if not self.cache_path.exists():
            return {}
        try:
            return json.loads(self.cache_path.read_text())
        except json.JSONDecodeError:
            LOGGER.warning("Failed to parse geocode cache %s; starting fresh", self.cache_path)
            return {}

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self._cache, indent=2, sort_keys=True))

    def _request(self, params: dict[str, Any]) -> Any:
        with self._lock:
            elapsed = time.monotonic() - self._last_request_at
            if elapsed < self.delay_seconds:
                time.sleep(self.delay_seconds - elapsed)

            encoded_params = urlencode(params)
            request = Request(
                f"{NOMINATIM_URL}?{encoded_params}",
                headers={
                    "User-Agent": self.user_agent,
                    "Accept-Language": "en",
                },
            )

            try:
                with urlopen(request, timeout=20) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                self._last_request_at = time.monotonic()

        return payload

    def _resolve(self, cache_key: str, search_requests: list[dict[str, Any]]) -> GeocodeResult | None:
        normalized_key = _normalize(cache_key)
        cached = self._cache.get(normalized_key)
        if cached:
            return GeocodeResult(**cached)

        if not self.enable_live_geocoding:
            return None

        for params in search_requests:
            try:
                results = self._request(params)
            except URLError as exc:
                LOGGER.warning("Geocode request failed for %s: %s", params, exc)
                return None
            except TimeoutError as exc:
                LOGGER.warning("Geocode timeout for %s: %s", params, exc)
                return None

            match = choose_best_result(results if isinstance(results, list) else [])
            if match is None:
                continue

            geocode = GeocodeResult(
                lat=float(match["lat"]),
                lon=float(match["lon"]),
                display_name=str(match.get("display_name", params.get("q", cache_key))),
                status="resolved",
                raw=match,
            )
            self._cache[normalized_key] = geocode.model_dump()
            self._save_cache()
            return geocode

        self._cache[normalized_key] = {
            "lat": 0.0,
            "lon": 0.0,
            "display_name": search_requests[0].get("q", cache_key),
            "status": "not_found",
            "raw": {},
        }
        self._save_cache()
        return None

    def geocode_employer(self, employer_name: str) -> GeocodeResult | None:
        name = " ".join(employer_name.split()).strip()
        base = {
            "format": "jsonv2",
            "limit": 5,
            "addressdetails": 1,
            "countrycodes": "us",
        }
        queries = [
            {**base, "q": f"{name}, Cambridge, Massachusetts"},
            {**base, "q": f"{name}, Massachusetts"},
            {**base, "q": name},
        ]
        return self._resolve(f"employer::{name}", queries)

    def geocode_donor(self, address: str, city: str, state: str, zip_code: str) -> GeocodeResult | None:
        formatted = ", ".join(part for part in [address, city, state, zip_code] if part)
        base = {
            "format": "jsonv2",
            "limit": 5,
            "addressdetails": 1,
            "countrycodes": "us",
        }
        queries = [
            {
                **base,
                "street": address,
                "city": city,
                "state": state,
                "postalcode": zip_code,
                "country": "United States",
            },
            {**base, "q": formatted},
        ]
        return self._resolve(f"donor::{formatted}", queries)

    def geocode_city_outline(self, place_name: str) -> dict[str, Any] | None:
        normalized_key = _normalize(f"city::{place_name}")
        cached = self._cache.get(normalized_key)
        if cached and cached.get("status") == "resolved" and cached.get("raw"):
            return cached["raw"]

        if not self.enable_live_geocoding:
            return None

        params = {
            "q": place_name,
            "format": "geojson",
            "polygon_geojson": 1,
            "addressdetails": 1,
            "limit": 1,
            "countrycodes": "us",
        }

        try:
            feature_collection = self._request(params)
        except URLError as exc:
            LOGGER.warning("City outline request failed for %s: %s", place_name, exc)
            return None
        except TimeoutError as exc:
            LOGGER.warning("City outline timeout for %s: %s", place_name, exc)
            return None

        if not isinstance(feature_collection, dict):
            if isinstance(feature_collection, list):
                return None
        features = feature_collection.get("features", []) if isinstance(feature_collection, dict) else []
        if not features:
            return None

        feature = features[0]
        cached_entry = {
            "lat": 0.0,
            "lon": 0.0,
            "display_name": place_name,
            "status": "resolved",
            "raw": feature,
        }
        self._cache[normalized_key] = cached_entry
        self._save_cache()
        return feature
