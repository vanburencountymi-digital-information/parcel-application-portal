from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ParcelSearchResult:
    """One row from the parcel service's search. No geometry."""

    id: int
    parcel_number: str
    address: str
    owner_name: str
    city: str
    zip_code: str
