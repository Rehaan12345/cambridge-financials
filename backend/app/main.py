from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, UTC

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .excel_loader import load_contributions
from .geocoding import NominatimGeocoder
from .map_data import build_map_data
from .models import HealthResponse, MapDataResponse
from .state import AppState


logging.basicConfig(level=logging.INFO)
LOGGER = logging.getLogger(__name__)


def load_app_state() -> AppState:
    geocoder = NominatimGeocoder(
        cache_path=settings.geocode_cache_path,
        user_agent=settings.user_agent,
        delay_seconds=settings.geocode_delay_seconds,
        enable_live_geocoding=settings.enable_live_geocoding,
    )

    try:
        records = load_contributions(settings.workbook_path)
        map_data = build_map_data(records, geocoder)
        workbook_loaded = True
    except Exception as exc:  # pragma: no cover - top-level safety
        LOGGER.exception("Failed to load workbook: %s", exc)
        map_data = MapDataResponse(
            employers=[],
            donors=[],
            links=[],
            donor_details={},
            employer_details={},
            bounds=None,
            city_outline=None,
        )
        workbook_loaded = False

    return AppState(
        map_data=map_data,
        workbook_loaded=workbook_loaded,
        workbook_path=str(settings.workbook_path),
        cache_path=str(settings.geocode_cache_path),
        live_geocoding_enabled=settings.enable_live_geocoding,
        cache_entries=geocoder.cache_size(),
        loaded_at=datetime.now(UTC),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ocpf = load_app_state()
    yield


app = FastAPI(title="OCPF Donor Employer Map API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return app.state.ocpf.health()


@app.get("/api/map-data", response_model=MapDataResponse)
async def map_data() -> MapDataResponse:
    return app.state.ocpf.map_data
