from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import BaseModel


@dataclass(frozen=True)
class ContributionRecord:
    date: str
    contributor: str
    address: str
    city: str
    state: str
    zip_code: str
    occupation: str
    employer: str
    principal_officer: str
    amount: float
    cpf_id: str
    recipient: str
    tender_type_id: str
    tender_type_description: str
    record_type_id: str
    record_type_description: str
    source_description: str

    @property
    def normalized_employer(self) -> str:
        return " ".join(self.employer.split()).strip().lower()

    @property
    def normalized_address(self) -> str:
        parts = [self.address, self.city, self.state, self.zip_code]
        return ", ".join(" ".join(part.split()).strip().lower() for part in parts if part)


class EmployerNode(BaseModel):
    id: str
    name: str
    normalized_name: str
    lat: float
    lon: float
    donor_count: int
    bubble_size: float


class DonorNode(BaseModel):
    id: str
    contributor: str
    date_label: str
    total_amount: float
    lat: float
    lon: float
    bubble_size: float


class LinkEdge(BaseModel):
    id: str
    employer_id: str
    donor_id: str
    from_lat: float
    from_lon: float
    to_lat: float
    to_lon: float


class Bounds(BaseModel):
    south: float
    west: float
    north: float
    east: float


class ContributionDetail(BaseModel):
    contributor: str
    date: str
    amount: float
    recipient: str
    employer: str


class DonorDetail(BaseModel):
    id: str
    contributor: str
    date_label: str
    total_amount: float
    contribution_count: int
    employer_names: list[str]
    contributions: list[ContributionDetail]


class EmployerContributionDetail(BaseModel):
    contributor: str
    recipient: str
    amount: float
    date: str


class EmployerDetail(BaseModel):
    id: str
    name: str
    donor_count: int
    total_amount: float
    contributions: list[EmployerContributionDetail]


class MapDataResponse(BaseModel):
    employers: list[EmployerNode]
    donors: list[DonorNode]
    links: list[LinkEdge]
    donor_details: dict[str, DonorDetail]
    employer_details: dict[str, EmployerDetail]
    bounds: Bounds | None = None
    city_outline: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str
    workbook_path: str
    cache_path: str
    workbook_loaded: bool
    live_geocoding_enabled: bool
    employers: int
    donors: int
    links: int
    cache_entries: int
    loaded_at: datetime | None = None


class GeocodeResult(BaseModel):
    lat: float
    lon: float
    display_name: str
    status: str
    raw: dict[str, Any]
