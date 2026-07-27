from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .enums import Condition, ListingSource

SCHEMA_VERSION = 1


class Money(BaseModel):
    # amount is a Decimal because floats cannot exactly represent base-10 fractions and accumulate errors over aggregations

    model_config = ConfigDict(frozen=True)

    amount: Decimal = Field(..., ge=0)
    currency: str = Field(..., min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def currency_must_be_uppercase_alpha(cls, v: str) -> str:
        if not v.isalpha() or not v.isupper():
            raise ValueError("currency must be 3 uppercase letters")
        return v


class Listing(BaseModel):
    # single price observation. everything downstream (storage, api, analysis) trusts this schema and never re-validates

    # natural key. uniquely identifies an observation without a surrogate id.
    source: ListingSource
    source_item_id: str = Field(..., min_length=1)
    observed_at: datetime

    # core content
    title: str = Field(..., min_length=1)
    condition: Condition = Condition.UNKNOWN
    price: Money
    shipping: Money | None = None

    # categorization, all optional because sources may not provide them
    category_id: str | None = None
    brand: str | None = None
    model: str | None = None

    # metadata
    seller_id: str | None = None
    location_country: str | None = Field(default=None, min_length=2, max_length=2)
    url: str | None = None

    schema_version: int = SCHEMA_VERSION

    @field_validator("observed_at")
    @classmethod
    def must_be_timezone_aware(cls, v: datetime) -> datetime:
        # naive datetimes are ambiguous in a multi-region system
        if v.tzinfo is None or v.tzinfo.utcoffset(v) is None:
            raise ValueError(
                "observed_at must be timezone-aware"
            )
        return v.astimezone(timezone.utc)

    @field_validator("location_country")
    @classmethod
    def country_must_be_uppercase(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not v.isalpha() or not v.isupper():
            raise ValueError(
                "location_country must be uppercase"
            )
        return v


class DeadLetter(BaseModel):
    """a raw payload that failed to normalize into a Listing. captured
    for later inspection instead of dropped silently. the raw_payload
    field preserves the exact input so we can reproduce failures and
    detect upstream schema drift."""

    source: ListingSource
    raw_payload: dict[str, Any]
    error_message: str
    failed_at: datetime
    schema_version: int = SCHEMA_VERSION

    @field_validator("failed_at")
    @classmethod
    def must_be_timezone_aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.tzinfo.utcoffset(v) is None:
            raise ValueError("failed_at must be timezone-aware")
        return v.astimezone(timezone.utc)


class NormalizationResult(BaseModel):
    """outcome of normalizing a batch of raw records. ingesters return
    this so callers can handle successes and failures explicitly rather
    than through exceptions."""

    ok: list[Listing] = Field(default_factory=list)
    failed: list[DeadLetter] = Field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.ok) + len(self.failed)

    @property
    def failure_rate(self) -> float:
        # useful signal for alerting later: a sudden spike in failure_rate
        # usually means the upstream source changed its schema.
        if self.total == 0:
            return 0.0
        return len(self.failed) / self.total