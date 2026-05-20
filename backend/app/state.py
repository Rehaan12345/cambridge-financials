from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import HealthResponse, MapDataResponse


@dataclass
class AppState:
    map_data: MapDataResponse
    workbook_loaded: bool
    workbook_path: str
    cache_path: str
    live_geocoding_enabled: bool
    cache_entries: int
    loaded_at: datetime | None

    def health(self) -> HealthResponse:
        return HealthResponse(
            status="ok" if self.workbook_loaded else "degraded",
            workbook_path=self.workbook_path,
            cache_path=self.cache_path,
            workbook_loaded=self.workbook_loaded,
            live_geocoding_enabled=self.live_geocoding_enabled,
            employers=len(self.map_data.employers),
            donors=len(self.map_data.donors),
            links=len(self.map_data.links),
            cache_entries=self.cache_entries,
            loaded_at=self.loaded_at,
        )
