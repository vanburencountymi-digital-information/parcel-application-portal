"""Serializers that build application records from outside data."""

from __future__ import annotations

from typing import Any

from parcels.serializers import ParcelDetailSerializer

from .models import ParcelSnapshot


class ParcelSnapshotSerializer(ParcelDetailSerializer):
    """The parcel service's detail response, built into a `ParcelSnapshot`.

    Pass it to `ParcelClient.get_parcel_by_id` as `serializer_class`. `parcels` checks and
    renames the fields; this only builds the model.
    """

    def create(self, validated_data: dict[str, Any]) -> ParcelSnapshot:
        """Takes: the validated response, plus anything passed to `save()`, such as
        `application`. Returns: an unsaved `ParcelSnapshot`; it needs an application before
        it can be saved.
        """
        # DRF mixes `save()` arguments into `validated_data`, and the parent only reads the
        # response's own keys, so pick the rest out here or they would be silently dropped.
        save_arguments = {k: v for k, v in validated_data.items() if k not in self.fields}
        return ParcelSnapshot(**super().create(validated_data), **save_arguments)
