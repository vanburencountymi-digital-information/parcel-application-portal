"""Serializers for the parcel service's responses.

They check each response and rename the service's fields to our names.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.core.validators import ProhibitNullCharactersValidator
from rest_framework import serializers
from rest_framework.fields import empty
from rest_framework.validators import ProhibitSurrogateCharactersValidator

from . import limits
from .types import ParcelSearchResult


class BlankIfMissingCharField(serializers.CharField):
    """Text the service may leave out or send as null. Both become "" instead of an error."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("required", False)
        kwargs.setdefault("allow_blank", True)
        super().__init__(**kwargs)

    def run_validation(self, data: Any = empty) -> Any:
        """Takes: the raw value, which may be missing (`empty`) or None.
        Returns: "" for a missing or null value, otherwise the cleaned text.
        """
        if data is empty or data is None:
            return ""
        return super().run_validation(data)


class ZipCodeField(BlankIfMissingCharField):
    """A ZIP code as text, padded via to_internal_value back to five digits.

    Needed because the service sends some ZIPs (`owner_zip`) as JSON numbers, so a ZIP like
    02134 arrives as 2134. Anything that isn't all ASCII digits (such as "49064-1234") is left
    as is. DRF calls `to_internal_value` itself while validating; nothing in our code does.
    """

    def to_internal_value(self, data: Any) -> str:
        """Takes: a ZIP that is a string or a number. Returns: it as text, zero-padded to
        five digits when it is all ASCII digits.
        """
        value = super().to_internal_value(data)
        return value.zfill(5) if value.isascii() and value.isdigit() else value


class DollarsField(serializers.DecimalField):
    """A dollar amount the service may leave out or send as null. Both become None.

    Amounts too large or too precise for the database are rejected.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Takes: any `DecimalField` option except `max_digits` and `decimal_places`.
        Returns: nothing.
        """
        kwargs.setdefault("allow_null", True)
        kwargs.setdefault("default", None)
        super().__init__(
            max_digits=limits.DOLLARS_MAX_DIGITS,
            decimal_places=limits.DOLLARS_DECIMAL_PLACES,
            **kwargs,
        )


def validate_storable_json(value: Any, depth: int = 1) -> None:
    """Takes: decoded JSON, and how deep in it `value` sits. Raises: `ValidationError` if any
    string or key holds a null or surrogate character, which the database can't store, or if
    lists and objects are nested more than `MAX_JSON_DEPTH` deep. (DRF already rejects NaN
    and infinity.)
    """
    if isinstance(value, str):
        ProhibitNullCharactersValidator()(value)
        ProhibitSurrogateCharactersValidator()(value)
        return
    if not isinstance(value, dict | list):
        return
    # This function calls itself once per level, so very deep data would crash it.
    if depth > limits.MAX_JSON_DEPTH:
        raise serializers.ValidationError("Nested too deeply.")
    items: Iterable[Any] = value
    if isinstance(value, dict):
        for key in value:
            validate_storable_json(key)
        items = value.values()
    for item in items:
        validate_storable_json(item, depth + 1)


class StorableJSONField(serializers.JSONField):
    """JSON the database can store."""

    def __init__(self, **kwargs: Any) -> None:
        """Takes: any `JSONField` option. Returns: nothing. Extra `validators` run as well as
        the storage check, never instead of it.
        """
        kwargs["validators"] = [*kwargs.get("validators", []), validate_storable_json]
        super().__init__(**kwargs)

    def to_internal_value(self, data: Any) -> Any:
        """Takes: decoded JSON. Returns: it unchanged. Raises: `ValidationError` if DRF
        can't encode it.
        """
        # DRF encodes the value to check it, which crashes on extremely deep data before
        # `validate_storable_json` gets to run.
        try:
            return super().to_internal_value(data)
        except RecursionError as exc:
            raise serializers.ValidationError("Nested too deeply.") from exc


class ParcelSearchRowSerializer(serializers.Serializer[Any]):
    """One row of search results."""

    # The same range `ParcelClient.get_parcel_by_id` accepts.
    id = serializers.IntegerField(min_value=0, max_value=limits.MAX_PARCEL_ID)
    parcel_no = serializers.CharField(source="parcel_number")
    address = BlankIfMissingCharField()
    # Search calls this `owner`; the detail response calls it `owner_name`. We use owner_name.
    # Likewise the service's `zip` is our `zip_code` (a bare `zip` is ambiguous).
    owner = BlankIfMissingCharField(source="owner_name")
    city = BlankIfMissingCharField()
    zip = ZipCodeField(source="zip_code")


class ParcelSearchResponseSerializer(serializers.Serializer[Any]):
    """The whole search response. `save()` returns a list of `ParcelSearchResult`."""

    results = ParcelSearchRowSerializer(many=True)

    def create(self, validated_data: dict[str, Any]) -> list[ParcelSearchResult]:
        """Takes: the validated response. Returns: one `ParcelSearchResult` per row."""
        return [ParcelSearchResult(**row) for row in validated_data["results"]]


class ParcelPropertiesSerializer(serializers.Serializer[Any]):
    """The `properties` of a parcel's GeoJSON Feature."""

    parcel_no = serializers.CharField(
        source="parcel_number", max_length=limits.PARCEL_NUMBER_MAX_LENGTH
    )
    address = BlankIfMissingCharField(max_length=limits.ADDRESS_MAX_LENGTH)
    city = BlankIfMissingCharField(max_length=limits.CITY_MAX_LENGTH)
    state = BlankIfMissingCharField(max_length=limits.STATE_MAX_LENGTH)
    zip = ZipCodeField(source="zip_code", max_length=limits.ZIP_CODE_MAX_LENGTH)
    owner_name = BlankIfMissingCharField(max_length=limits.OWNER_NAME_MAX_LENGTH)
    owner_address = BlankIfMissingCharField(max_length=limits.ADDRESS_MAX_LENGTH)
    owner_city = BlankIfMissingCharField(max_length=limits.CITY_MAX_LENGTH)
    owner_state = BlankIfMissingCharField(max_length=limits.STATE_MAX_LENGTH)
    owner_zip = ZipCodeField(source="owner_zip_code", max_length=limits.ZIP_CODE_MAX_LENGTH)
    # Passed through as the service sends it. None when there's no acreage on record.
    acres = serializers.FloatField(allow_null=True, default=None)
    # The service's names for these are misleading, so we rename them (checked against the
    # county Parcel Viewer): `currmbort` is the taxable value, and `taxable_value_yr0` to
    # `yr4` are equalized values, latest year first. `state_assessed_value` keeps its own
    # name. It and `taxable_value_yr0` have matched so far, but we keep both in case they differ.
    currmbort = DollarsField(source="taxable_value")
    state_assessed_value = DollarsField()
    taxable_value_yr0 = DollarsField(source="equalized_value_latest_year")
    taxable_value_yr1 = DollarsField(source="equalized_value_1_year_prev")
    taxable_value_yr2 = DollarsField(source="equalized_value_2_years_prev")
    taxable_value_yr3 = DollarsField(source="equalized_value_3_years_prev")
    taxable_value_yr4 = DollarsField(source="equalized_value_4_years_prev")

    def get_fields(self) -> dict[str, Any]:
        """Returns: the declared fields plus `class`, which Python won't allow as an
        attribute name, stored as `property_class`.
        """
        fields = super().get_fields()
        fields["class"] = BlankIfMissingCharField(
            source="property_class", max_length=limits.PROPERTY_CLASS_MAX_LENGTH
        )
        return fields


class ParcelDetailSerializer(serializers.Serializer[Any]):
    """A parcel as a GeoJSON Feature. `save()` returns a flat dict of the parcel's fields
    under our names. A subclass overrides `create` to build something else from that dict.

    The response doesn't repeat the parcel's id, so it is a required argument:
    `ParcelDetailSerializer(data=payload, parcel_id=123)`.
    """

    properties = ParcelPropertiesSerializer()
    geometry = StorableJSONField(allow_null=True, default=None)

    def __init__(self, *args: Any, parcel_id: int, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.parcel_id = parcel_id

    def create(self, validated_data: dict[str, Any]) -> Any:
        """Takes: the validated response. Returns: the parcel's fields in one dict, with the id
        we asked for as `source_record_id`.
        """
        return {
            "source_record_id": self.parcel_id,
            "geometry": validated_data["geometry"],
            **validated_data["properties"],
        }
