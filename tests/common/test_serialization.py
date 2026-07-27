from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from common import (
    Condition,
    DeadLetter,
    Listing,
    ListingSource,
    Money,
    NormalizationResult,
)


UTC_NOW = datetime(2026, 1, 15, 14, 30, tzinfo=timezone.utc)


class TestMoneyRoundtrip:
    def test_basic_roundtrip_preserves_equality(self):
        original = Money(amount=Decimal("19.99"), currency="USD")
        restored = Money.model_validate_json(original.model_dump_json())
        assert restored == original

    def test_zero_amount_roundtrips(self):
        original = Money(amount=Decimal("0"), currency="USD")
        restored = Money.model_validate_json(original.model_dump_json())
        assert restored == original

    def test_decimal_precision_is_preserved(self):
        original = Money(amount=Decimal("0.1"), currency="USD")
        restored = Money.model_validate_json(original.model_dump_json())
        assert restored.amount == Decimal("0.1")

    def test_large_amount_roundtrips(self):
        original = Money(amount=Decimal("999999999.99"), currency="USD")
        restored = Money.model_validate_json(original.model_dump_json())
        assert restored == original


class TestListingRoundtrip:
    def test_minimum_fields_roundtrip(self):
        original = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="test-1",
            observed_at=UTC_NOW,
            title="test item",
            price=Money(amount=Decimal("19.99"), currency="USD"),
        )
        restored = Listing.model_validate_json(original.model_dump_json())
        assert restored == original

    def test_all_fields_roundtrip(self):
        original = Listing(
            source=ListingSource.EBAY,
            source_item_id="v1|123|0",
            observed_at=UTC_NOW,
            title="widget",
            condition=Condition.NEW,
            price=Money(amount=Decimal("19.99"), currency="USD"),
            shipping=Money(amount=Decimal("4.99"), currency="USD"),
            category_id="9355",
            brand="Apple",
            model="iPhone 13 Pro",
            seller_id="seller_abc",
            location_country="US",
            url="https://www.ebay.com/itm/123",
        )
        restored = Listing.model_validate_json(original.model_dump_json())
        assert restored == original

    def test_enum_fields_serialize_as_strings(self):
        # both source and condition are string enums 
        
        listing = Listing(
            source=ListingSource.EBAY,
            source_item_id="x",
            observed_at=UTC_NOW,
            title="x",
            condition=Condition.NEW,
            price=Money(amount=Decimal("1"), currency="USD"),
        )
        as_dict = listing.model_dump(mode="json")
        assert as_dict["source"] == "ebay"
        assert as_dict["condition"] == "new"

    def test_timezone_aware_datetime_survives_roundtrip(self):
        # observed_at should still be tz-aware after a roundtrip and should still equal the original moment in time.
        original = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=UTC_NOW,
            title="x",
            price=Money(amount=Decimal("1"), currency="USD"),
        )
        restored = Listing.model_validate_json(original.model_dump_json())
        assert restored.observed_at.tzinfo is not None
        assert restored.observed_at == UTC_NOW

    def test_non_utc_timezone_normalized_and_roundtripped(self):
        # input in UTC+5, should be stored as UTC internally
        tz_plus_5 = timezone(timedelta(hours=5))
        original = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=datetime(2026, 1, 15, 14, 30, tzinfo=tz_plus_5),
            title="x",
            price=Money(amount=Decimal("1"), currency="USD"),
        )
        restored = Listing.model_validate_json(original.model_dump_json())
        assert restored.observed_at == datetime(2026, 1, 15, 9, 30, tzinfo=timezone.utc)

    def test_none_fields_survive_roundtrip(self):
        # optional fields left unset should come back as none
        original = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=UTC_NOW,
            title="x",
            price=Money(amount=Decimal("1"), currency="USD"),
        )
        restored = Listing.model_validate_json(original.model_dump_json())
        assert restored.shipping is None
        assert restored.brand is None
        assert restored.location_country is None


class TestDeadLetterRoundtrip:
    def test_deadletter_with_dict_payload_roundtrips(self):
        original = DeadLetter(
            source=ListingSource.EBAY,
            raw_payload={"itemId": "123", "price": "invalid"},
            error_message="price.amount: input should be a valid decimal",
            failed_at=UTC_NOW,
        )
        restored = DeadLetter.model_validate_json(original.model_dump_json())
        assert restored == original

    def test_deadletter_with_nested_payload_roundtrips(self):
        # ebay payloads often have nested structure
        nested_payload = {
            "itemId": "v1|123|0",
            "price": {"value": "invalid", "currency": "USD"},
            "seller": {"username": "seller_abc", "feedbackScore": 1000},
            "categoryPath": ["Electronics", "Phones", "Smartphones"],
        }
        original = DeadLetter(
            source=ListingSource.EBAY,
            raw_payload=nested_payload,
            error_message="validation failed",
            failed_at=UTC_NOW,
        )
        restored = DeadLetter.model_validate_json(original.model_dump_json())
        assert restored.raw_payload == nested_payload

    def test_empty_payload_roundtrips(self):
        original = DeadLetter(
            source=ListingSource.SYNTHETIC,
            raw_payload={},
            error_message="empty input",
            failed_at=UTC_NOW,
        )
        restored = DeadLetter.model_validate_json(original.model_dump_json())
        assert restored == original


class TestSchemaVersionInSerialization:
    def test_listing_schema_version_appears_in_json(self):
        # schema_version needs to survive serialization or migrations
        
        listing = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=UTC_NOW,
            title="x",
            price=Money(amount=Decimal("1"), currency="USD"),
        )
        as_dict = listing.model_dump(mode="json")
        assert as_dict["schema_version"] == 1

    def test_deadletter_schema_version_appears_in_json(self):
        deadletter = DeadLetter(
            source=ListingSource.SYNTHETIC,
            raw_payload={},
            error_message="x",
            failed_at=UTC_NOW,
        )
        as_dict = deadletter.model_dump(mode="json")
        assert as_dict["schema_version"] == 1