from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import connection
from django.test import SimpleTestCase

from applications.models import ParcelSnapshot
from applications.serializers import ParcelSnapshotSerializer
from applications.tests.factories import ApplicationFactory
from parcels import limits
from parcels.serializers import ParcelPropertiesSerializer

PAYLOAD: dict[str, Any] = {
    "properties": {"parcel_no": "80-99-035-009-40", "currmbort": 41000.0},
    "geometry": None,
}


class ParcelSnapshotSerializerTests(SimpleTestCase):
    def test_builds_an_unsaved_snapshot(self) -> None:
        serializer = ParcelSnapshotSerializer(data=PAYLOAD, parcel_id=56408)

        self.assertTrue(serializer.is_valid(), serializer.errors)
        snapshot = serializer.save()
        self.assertIsInstance(snapshot, ParcelSnapshot)
        self.assertIsNone(snapshot.pk)
        self.assertEqual(
            (snapshot.source_record_id, snapshot.parcel_number, snapshot.taxable_value),
            (56408, "80-99-035-009-40", Decimal(41000)),
        )

    def test_save_arguments_are_set_on_the_snapshot(self) -> None:
        application = ApplicationFactory.build()
        serializer = ParcelSnapshotSerializer(data=PAYLOAD, parcel_id=56408)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        snapshot = serializer.save(application=application)

        self.assertIs(snapshot.application, application)

    def test_serializer_and_model_have_the_same_size_limits(self) -> None:
        for field in ParcelPropertiesSerializer().fields.values():
            column: Any = ParcelSnapshot._meta.get_field(str(field.source))
            for limit in ("max_length", "max_digits", "decimal_places"):
                with self.subTest(field=field.source, limit=limit):
                    self.assertEqual(getattr(column, limit, None), getattr(field, limit, None))

    def test_largest_accepted_parcel_id_matches_the_column(self) -> None:
        column = ParcelSnapshot._meta.get_field("source_record_id")

        _lowest, highest = connection.ops.integer_field_range(column.get_internal_type())

        self.assertEqual(limits.MAX_PARCEL_ID, highest)

    def test_serializer_and_model_have_the_same_parcel_fields(self) -> None:
        serializer = ParcelSnapshotSerializer(data=PAYLOAD, parcel_id=56408)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        parsed = {
            "source_record_id",
            "geometry",
            *serializer.validated_data["properties"],
        }

        columns = {field.name for field in ParcelSnapshot._meta.concrete_fields}

        self.assertEqual(columns - {"id", "application", "fetched_at"}, parsed)
