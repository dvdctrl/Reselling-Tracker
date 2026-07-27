from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from common import Condition, Listing, ListingSource, Money


# helper values reused across tests. small enough to redefine per-file;
# will be promoted to conftest.py fixtures if reuse spreads.

UTC_NOW = datetime(2026, 1, 15, 14, 30, tzinfo=timezone.utc)
VALID_MONEY = Money(amount=Decimal("19.99"), currency="USD")


class TestMoney:
    def test_constructs_with_valid_input(self):
        m = Money(amount=Decimal("19.99"), currency="USD")
        assert m.amount == Decimal("19.99")
        assert m.currency == "USD"

    def test_rejects_negative_amount(self):
        with pytest.raises(ValidationError):
            Money(amount=Decimal("-1"), currency="USD")

    def test_accepts_zero_amount(self):
        # free items and free shipping are legal
        m = Money(amount=Decimal("0"), currency="USD")
        assert m.amount == Decimal("0")

    @pytest.mark.parametrize("bad_currency", ["usd", "US", "USDX", "US1", ""])
    def test_rejects_malformed_currencies(self, bad_currency):
        with pytest.raises(ValidationError):
            Money(amount=Decimal("1"), currency=bad_currency)

    def test_is_frozen(self):
        m = Money(amount=Decimal("1"), currency="USD")
        with pytest.raises(ValidationError):
            m.amount = Decimal("2")


class TestListing:
    def test_constructs_with_minimum_required_fields(self):
        listing = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="test-1",
            observed_at=UTC_NOW,
            title="test item",
            price=VALID_MONEY,
        )
        assert listing.source == ListingSource.SYNTHETIC
        assert listing.title == "test item"

    def test_defaults_are_applied(self):
        listing = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=UTC_NOW,
            title="x",
            price=VALID_MONEY,
        )
        assert listing.condition == Condition.UNKNOWN
        assert listing.shipping is None
        assert listing.schema_version == 1

    def test_rejects_naive_datetime(self):
        with pytest.raises(ValidationError):
            Listing(
                source=ListingSource.SYNTHETIC,
                source_item_id="x",
                observed_at=datetime(2026, 1, 15, 14, 30),  # no tzinfo
                title="x",
                price=VALID_MONEY,
            )

    def test_normalizes_observed_at_to_utc(self):
        # 14:30 in UTC+5 is 09:30 UTC
        tz_plus_5 = timezone(timedelta(hours=5))
        listing = Listing(
            source=ListingSource.SYNTHETIC,
            source_item_id="x",
            observed_at=datetime(2026, 1, 15, 14, 30, tzinfo=tz_plus_5),
            title="x",
            price=VALID_MONEY,
        )
        assert listing.observed_at == datetime(2026, 1, 15, 9, 30, tzinfo=timezone.utc)

    def test_rejects_empty_title(self):
        with pytest.raises(ValidationError):
            Listing(
                source=ListingSource.SYNTHETIC,
                source_item_id="x",
                observed_at=UTC_NOW,
                title="",
                price=VALID_MONEY,
            )

    def test_rejects_empty_source_item_id(self):
        with pytest.raises(ValidationError):
            Listing(
                source=ListingSource.SYNTHETIC,
                source_item_id="",
                observed_at=UTC_NOW,
                title="x",
                price=VALID_MONEY,
            )

    @pytest.mark.parametrize("bad_country", ["us", "USA", "U1", "U"])
    def test_rejects_malformed_country_code(self, bad_country):
        with pytest.raises(ValidationError):
            Listing(
                source=ListingSource.SYNTHETIC,
                source_item_id="x",
                observed_at=UTC_NOW,
                title="x",
                price=VALID_MONEY,
                location_country=bad_country,
            )