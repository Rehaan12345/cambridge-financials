from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    workbook_path: Path = Path(
        os.getenv("OCPF_WORKBOOK_PATH", ROOT_DIR / "ocpf-2026-reports" / "ocpf-output.xlsx")
    )
    geocode_cache_path: Path = Path(
        os.getenv("OCPF_GEOCODE_CACHE_PATH", ROOT_DIR / "backend" / "data" / "geocode_cache.json")
    )
    geocode_delay_seconds: float = float(os.getenv("OCPF_GEOCODE_DELAY_SECONDS", "1.1"))
    enable_live_geocoding: bool = os.getenv("OCPF_ENABLE_LIVE_GEOCODING", "true").lower() == "true"
    user_agent: str = os.getenv(
        "OCPF_NOMINATIM_USER_AGENT",
        "cmb-odp-ocpf-map/1.0 (contact: local-development)",
    )


settings = Settings()
