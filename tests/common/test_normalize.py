from datetime import datetime, timezone
from decimal import Decimal

import pytest

from common import (
    DeadLetter,
    Listing,
    ListingSource,
    Money,
    NormalizationResult,
    normalize_batch,
    try_normalize,
)


# reusable values scoped to this test file. promoted to conftest.py
# fixtures later if reused across multiple test files.

UTC_NOW = datetime(2026, 1, 15, 14, 30, tzinfo=timezone.utc)
VALID_MONEY = Money(amount=Decimal("19.99"), currency="USD")


def _good_builder(raw: dict) -> Listing:
    """a builder that always produces a valid Listing. used for testing
    the happy path of try_normalize and normalize_batch."""
    return Listing(
        source=ListingSource.SYNTHETIC,
        source_item_id=str(raw["id"]),
        observed_at=UTC_NOW,
        title="ok",
        price=VALID_MONEY,
    )


def _bad_builder(raw: dict) -> Listing:
    """a builder that always produces a ValidationError (empty title
    violates min_length=1). used for testing the quarantine path."""
    return Listing(
        source=ListingSource.SYNTHETIC,
        source_item_id=str(raw["id"]),
        observed_at=UTC_NOW,
        title="",
        price=VALID_MONEY,
    )


def _half_bad_builder(raw: dict) -> Listing:
    """a builder that produces valid Listings for even ids and
    ValidationErrors for odd ids. used for testing batch partitioning."""
    title = "ok" if raw["id"] % 2 == 0 else ""
    return Listing(
        source=ListingSource.SYNTHETIC,
        source_item_id=str(raw["id"]),
        observed_at=UTC_NOW,
        title=title,
        price=VALID_MONEY,
    )


def _buggy_builder(raw: dict) -> Listing:
    """a builder that raises KeyError, not ValidationError. used to
    confirm that non-validation errors are propagated rather than
    swallowed as deadletters."""
    return raw["nonexistent_key"]


class TestTryNormalize:
    def test_returns_listing_on_valid_input(self):
        outcome = try_normalize(ListingSource.SYNTHETIC, {"id": 1}, _good_builder)
        assert isinstance(outcome, Listing)
        assert outcome.source_item_id == "1"

    def test_returns_deadletter_on_validation_error(self):
        outcome = try_normalize(ListingSource.EBAY, {"id": 1}, _bad_builder)
        assert isinstance(outcome, DeadLetter)

    def test_deadletter_records_the_source(self):
        outcome = try_normalize(ListingSource.EBAY, {"id": 1}, _bad_builder)
        assert isinstance(outcome, DeadLetter)
        assert outcome.source == ListingSource.EBAY

    def test_deadletter_preserves_raw_payload(self):
        raw = {"id": 1, "extra": "data", "nested": {"key": "value"}}
        outcome = try_normalize(ListingSource.EBAY, raw, _bad_builder)
        assert isinstance(outcome, DeadLetter)
        assert outcome.raw_payload == raw

    def test_deadletter_includes_error_message(self):
        outcome = try_normalize(ListingSource.EBAY, {"id": 1}, _bad_builder)
        assert isinstance(outcome, DeadLetter)
        assert len(outcome.error_message) > 0
        # empty title is what should have failed
        assert "title" in outcome.error_message

    def test_deadletter_failed_at_is_utc(self):
        outcome = try_normalize(ListingSource.EBAY, {"id": 1}, _bad_builder)
        assert isinstance(outcome, DeadLetter)
        assert outcome.failed_at.tzinfo == timezone.utc

    def test_propagates_non_validation_errors(self):
        # try_normalize must not catch arbitrary exceptions, only ValidationError
        with pytest.raises(KeyError):
            try_normalize(ListingSource.SYNTHETIC, {}, _buggy_builder)


class TestNormalizeBatch:
    def test_empty_batch_returns_empty_result(self):
        result = normalize_batch(ListingSource.SYNTHETIC, [], _good_builder)
        assert isinstance(result, NormalizationResult)
        assert result.total == 0
        assert len(result.ok) == 0
        assert len(result.failed) == 0

    def test_all_valid_batch_all_in_ok(self):
        raws = [{"id": i} for i in range(5)]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _good_builder)
        assert len(result.ok) == 5
        assert len(result.failed) == 0
        assert result.failure_rate == 0.0

    def test_all_invalid_batch_all_in_failed(self):
        raws = [{"id": i} for i in range(5)]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _bad_builder)
        assert len(result.ok) == 0
        assert len(result.failed) == 5
        assert result.failure_rate == 1.0

    def test_mixed_batch_is_partitioned_correctly(self):
        # ids 1..5, odd ones fail, even ones succeed. so 2 ok, 3 failed.
        raws = [{"id": i} for i in range(1, 6)]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _half_bad_builder)
        assert len(result.ok) == 2
        assert len(result.failed) == 3
        assert result.total == 5

    def test_failure_rate_is_computed_correctly(self):
        raws = [{"id": i} for i in range(1, 6)]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _half_bad_builder)
        assert result.failure_rate == pytest.approx(3 / 5)

    def test_preserves_input_order_in_ok(self):
        # ids 2, 4, 6, 8 all succeed, and should appear in that order.
        raws = [{"id": i} for i in [2, 4, 6, 8]]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _good_builder)
        assert [listing.source_item_id for listing in result.ok] == ["2", "4", "6", "8"]

    def test_ok_listings_are_valid_listing_instances(self):
        raws = [{"id": 2}]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _good_builder)
        assert all(isinstance(item, Listing) for item in result.ok)

    def test_failed_records_are_deadletter_instances(self):
        raws = [{"id": 1}]
        result = normalize_batch(ListingSource.SYNTHETIC, raws, _bad_builder)
        assert all(isinstance(item, DeadLetter) for item in result.failed)