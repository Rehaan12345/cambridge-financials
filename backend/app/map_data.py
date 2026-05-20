from __future__ import annotations

import logging
from collections import Counter, defaultdict
from datetime import datetime
from math import inf
from typing import Any

from .geocoding import NominatimGeocoder
from .models import (
    Bounds,
    ContributionDetail,
    ContributionRecord,
    DonorDetail,
    DonorNode,
    EmployerContributionDetail,
    EmployerDetail,
    EmployerNode,
    LinkEdge,
    MapDataResponse,
)


LOGGER = logging.getLogger(__name__)

DONOR_MIN_AMOUNT = 10_000.0
DONOR_MAX_AMOUNT = 500_000.0
DONOR_MIN_RADIUS = 7.0
DONOR_MAX_RADIUS = 22.0
EMPLOYER_MIN_RADIUS = 12.0
EMPLOYER_MAX_RADIUS = 32.0
CAMBRIDGE_CENTER = {"lat": 42.3736, "lon": -71.1097}
CAMBRIDGE_FALLBACK_BOUNDS = Bounds(south=42.3315, west=-71.1606, north=42.4045, east=-71.0617)


def scale_linear(value: float, domain_min: float, domain_max: float, range_min: float, range_max: float) -> float:
    clamped = min(max(value, domain_min), domain_max)
    if domain_max == domain_min:
        return range_min
    ratio = (clamped - domain_min) / (domain_max - domain_min)
    return range_min + ratio * (range_max - range_min)


def display_employer_name(records: list[ContributionRecord]) -> str:
    choices = Counter(" ".join(record.employer.split()).strip() for record in records if record.employer.strip())
    return choices.most_common(1)[0][0]


def normalized_contributor(record: ContributionRecord) -> str:
    return " ".join(record.contributor.split()).strip().lower()


def date_sort_key(value: str) -> tuple[int, int, int, str]:
    try:
        parsed = datetime.strptime(value, "%m/%d/%Y")
        return (parsed.year, parsed.month, parsed.day, value)
    except ValueError:
        return (inf, inf, inf, value)


def build_date_label(records: list[ContributionRecord]) -> str:
    dates = sorted({record.date for record in records}, key=date_sort_key)
    if not dates:
        return ""
    if len(dates) == 1:
        return dates[0]
    return f"{dates[0]} to {dates[-1]}"


def most_common_address_records(records: list[ContributionRecord]) -> list[ContributionRecord]:
    address_groups: dict[str, list[ContributionRecord]] = defaultdict(list)
    for record in records:
        address_groups[record.normalized_address].append(record)
    return max(address_groups.values(), key=len)


def geometry_bounds(geometry: dict[str, Any]) -> Bounds | None:
    coords = geometry.get("coordinates")
    if not coords:
        return None

    latitudes: list[float] = []
    longitudes: list[float] = []

    def walk(node: Any) -> None:
        if isinstance(node, (list, tuple)):
            if len(node) >= 2 and all(isinstance(value, (int, float)) for value in node[:2]):
                lon, lat = node[:2]
                latitudes.append(float(lat))
                longitudes.append(float(lon))
            else:
                for child in node:
                    walk(child)

    walk(coords)
    if not latitudes or not longitudes:
        return None

    return Bounds(
        south=min(latitudes),
        west=min(longitudes),
        north=max(latitudes),
        east=max(longitudes),
    )


def build_map_data(records: list[ContributionRecord], geocoder: NominatimGeocoder) -> MapDataResponse:
    employer_groups: dict[str, list[ContributionRecord]] = defaultdict(list)
    donor_groups: dict[str, list[ContributionRecord]] = defaultdict(list)

    for record in records:
        employer_groups[record.normalized_employer].append(record)
        donor_groups[normalized_contributor(record)].append(record)

    employer_counts = [len(items) for items in employer_groups.values()]
    employer_count_min = min(employer_counts) if employer_counts else 1
    employer_count_max = max(employer_counts) if employer_counts else 1

    employers: list[EmployerNode] = []
    donors: list[DonorNode] = []
    links: list[LinkEdge] = []
    donor_details: dict[str, DonorDetail] = {}
    employer_details: dict[str, EmployerDetail] = {}

    employer_id_by_name: dict[str, str] = {}
    employer_display_by_name: dict[str, str] = {}
    donor_id_by_name: dict[str, str] = {}

    for employer_index, (normalized_name, employer_records) in enumerate(sorted(employer_groups.items()), start=1):
        employer_name = display_employer_name(employer_records)
        employer_geocode = geocoder.geocode_employer(employer_name)
        if employer_geocode is None or employer_geocode.status != "resolved":
            LOGGER.info("Skipping employer %s due to missing geocode", employer_name)
            continue

        employer_id = f"employer-{employer_index}"
        employer_id_by_name[normalized_name] = employer_id
        employer_display_by_name[normalized_name] = employer_name
        employer_total_amount = sum(record.amount for record in employer_records)
        employers.append(
            EmployerNode(
                id=employer_id,
                name=employer_name,
                normalized_name=normalized_name,
                lat=employer_geocode.lat,
                lon=employer_geocode.lon,
                donor_count=len({normalized_contributor(record) for record in employer_records}),
                bubble_size=scale_linear(
                    len(employer_records),
                    employer_count_min,
                    employer_count_max,
                    EMPLOYER_MIN_RADIUS,
                    EMPLOYER_MAX_RADIUS,
                ),
            )
        )
        employer_details[employer_id] = EmployerDetail(
            id=employer_id,
            name=employer_name,
            donor_count=len({normalized_contributor(record) for record in employer_records}),
            total_amount=employer_total_amount,
            contributions=[
                EmployerContributionDetail(
                    contributor=record.contributor,
                    recipient=record.recipient,
                    amount=record.amount,
                    date=record.date,
                )
                for record in sorted(employer_records, key=lambda item: date_sort_key(item.date))
            ],
        )

    donor_totals = [sum(record.amount for record in donor_records) for donor_records in donor_groups.values()]
    donor_total_min = min(donor_totals) if donor_totals else DONOR_MIN_AMOUNT
    donor_total_max = max(donor_totals) if donor_totals else DONOR_MAX_AMOUNT

    for donor_index, (normalized_name, donor_records) in enumerate(sorted(donor_groups.items()), start=1):
        representative_records = most_common_address_records(donor_records)
        representative = representative_records[0]
        donor_geocode = geocoder.geocode_donor(
            representative.address,
            representative.city,
            representative.state,
            representative.zip_code,
        )
        if donor_geocode is None or donor_geocode.status != "resolved":
            LOGGER.info("Skipping donor %s due to missing geocode", representative.contributor)
            continue

        valid_employer_names = sorted(
            {
                employer_display_by_name[record.normalized_employer]
                for record in donor_records
                if record.normalized_employer in employer_id_by_name
            }
        )
        if not valid_employer_names:
            continue

        donor_id = f"donor-{donor_index}"
        donor_id_by_name[normalized_name] = donor_id
        total_amount = sum(record.amount for record in donor_records)
        contributor_name = Counter(record.contributor for record in donor_records).most_common(1)[0][0]
        donors.append(
            DonorNode(
                id=donor_id,
                contributor=contributor_name,
                date_label=build_date_label(donor_records),
                total_amount=total_amount,
                lat=donor_geocode.lat,
                lon=donor_geocode.lon,
                bubble_size=scale_linear(
                    total_amount,
                    min(donor_total_min, DONOR_MIN_AMOUNT),
                    max(donor_total_max, DONOR_MAX_AMOUNT),
                    DONOR_MIN_RADIUS,
                    DONOR_MAX_RADIUS,
                ),
            )
        )
        donor_details[donor_id] = DonorDetail(
            id=donor_id,
            contributor=contributor_name,
            date_label=build_date_label(donor_records),
            total_amount=total_amount,
            contribution_count=len(donor_records),
            employer_names=valid_employer_names,
            contributions=[
                ContributionDetail(
                    contributor=record.contributor,
                    date=record.date,
                    amount=record.amount,
                    recipient=record.recipient,
                    employer=employer_display_by_name[record.normalized_employer],
                )
                for record in sorted(donor_records, key=lambda item: date_sort_key(item.date))
                if record.normalized_employer in employer_id_by_name
            ],
        )

    seen_links: set[tuple[str, str]] = set()
    donor_lookup = {donor.id: donor for donor in donors}
    employer_lookup = {employer.id: employer for employer in employers}

    for normalized_donor, donor_records in donor_groups.items():
        donor_id = donor_id_by_name.get(normalized_donor)
        if donor_id is None:
            continue
        for employer_key in sorted({record.normalized_employer for record in donor_records}):
            employer_id = employer_id_by_name.get(employer_key)
            if employer_id is None:
                continue
            pair = (donor_id, employer_id)
            if pair in seen_links:
                continue
            seen_links.add(pair)
            donor_node = donor_lookup[donor_id]
            employer_node = employer_lookup[employer_id]
            links.append(
                LinkEdge(
                    id=f"link-{employer_id}-{donor_id}",
                    employer_id=employer_id,
                    donor_id=donor_id,
                    from_lat=employer_node.lat,
                    from_lon=employer_node.lon,
                    to_lat=donor_node.lat,
                    to_lon=donor_node.lon,
                )
            )

    city_outline = geocoder.geocode_city_outline("Cambridge, Massachusetts")
    bounds = CAMBRIDGE_FALLBACK_BOUNDS
    if city_outline and city_outline.get("geometry"):
        outline_bounds = geometry_bounds(city_outline["geometry"])
        if outline_bounds is not None:
            bounds = outline_bounds

    return MapDataResponse(
        employers=employers,
        donors=donors,
        links=links,
        donor_details=donor_details,
        employer_details=employer_details,
        bounds=bounds,
        city_outline=city_outline,
    )
