from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from factory import LazyAttribute, LazyFunction, SelfAttribute, Sequence, SubFactory, Trait
from factory.django import DjangoModelFactory

from applications.models import Application, ApplicationHold, ParcelSnapshot
from assessing.tests.factories import AssessingUnitFactory, AssessorFactory
from common.tests.factories import UserFactory


class ApplicationFactory(DjangoModelFactory[Application]):
    """A saved draft split with its own unit and assessor; the contact is the submitter.

    Takes: `status=` to start in another state (it can only be set when the row is created;
    without it the model default, draft, applies), or any other field.
    """

    class Meta:
        model = Application

    type = Application.Type.SPLIT
    assessing_unit = SubFactory(AssessingUnitFactory)
    submitted_by = SubFactory(AssessorFactory)
    contact = SelfAttribute("submitted_by")


class ApplicationHoldFactory(DjangoModelFactory[ApplicationHold]):
    """A saved open hold (delinquent taxes) on a new application, placed by a new user.

    Takes: `released=True` for a hold released an hour after it was placed (with a releasing
    user), or any other field. The application is not moved to `on_hold`; that is the
    service's job.
    """

    class Meta:
        model = ApplicationHold

    application = SubFactory(ApplicationFactory)
    kind = ApplicationHold.Kind.DELINQUENT_TAXES
    placed_by = SubFactory(UserFactory)
    placed_at = LazyFunction(timezone.now)

    class Params:
        released = Trait(
            released_by=SubFactory(UserFactory),
            released_at=LazyAttribute(lambda hold: hold.placed_at + timedelta(hours=1)),
        )


class ParcelSnapshotFactory(DjangoModelFactory[ParcelSnapshot]):
    """A saved parent parcel on a new draft application, with only the required fields.

    Parcel numbers and source record ids are sequences, so two snapshots never clash. Takes:
    any field, or `with_all_fields=True` to also fill in every optional field (address, owner,
    values, geometry and so on).
    """

    class Meta:
        model = ParcelSnapshot

    class Params:
        with_all_fields = Trait(
            address="123 Main St",
            city="Paw Paw",
            state="MI",
            zip_code="49079",
            owner_name="Pat Example",
            owner_address="PO Box 9",
            owner_city="Paw Paw",
            owner_state="MI",
            owner_zip_code="49079",
            property_class="401",
            acres=2.5,
            taxable_value=Decimal("41000"),
            state_assessed_value=Decimal("56100"),
            equalized_value_latest_year=Decimal("55500"),
            equalized_value_1_year_prev=Decimal("55000"),
            equalized_value_2_years_prev=Decimal("54000"),
            equalized_value_3_years_prev=Decimal("53000"),
            equalized_value_4_years_prev=Decimal("52000"),
            geometry=LazyFunction(
                lambda: {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]}
            ),
        )

    application = SubFactory(ApplicationFactory)
    source_record_id = Sequence(lambda n: 30000 + n)
    parcel_number = Sequence(lambda n: f"80-01-{n:03d}-001-00")
