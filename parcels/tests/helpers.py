"""Parcel service data shared by the parcels tests."""

from __future__ import annotations

from typing import Any

PROPERTIES: dict[str, Any] = {
    "parcel_no": "80-99-035-009-40",
    "address": "MAIN ST",
    "city": "TESTVILLE",
    "state": "MI",
    "zip": "49064",
    "owner_name": "TEST OWNER & SPOUSE TRUST",
    "owner_address": "6 TEST CT",
    "owner_city": "BOLINGBROOK",
    "owner_state": "IL",
    "owner_zip": 60490,
    "acres": 1.5,
    "class": "402",
    "currmbort": 41000.0,
    "state_assessed_value": 56100.0,
    "taxable_value_yr0": 55500.0,
    "taxable_value_yr1": 55000.0,
    "taxable_value_yr2": 54000.0,
    "taxable_value_yr3": 53000.0,
    "taxable_value_yr4": 52000.0,
}
GEOMETRY = {"type": "MultiPolygon", "coordinates": []}
