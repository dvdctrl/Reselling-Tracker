from datetime import datetime, timezone
from typing import Any, Callable

from pydantic import ValidationError

from .enums import ListingSource
from .models import DeadLetter, Listing, NormalizationResult


# it takes a raw dict from the source and returns a validated Listing or raises ValidationError.
ListingBuilder = Callable[[dict[str, Any]], Listing]


def try_normalize(
    source: ListingSource,
    raw: dict[str, Any],
    build_listing: ListingBuilder,
) -> Listing | DeadLetter:
    
    # attempt to build a Listing from a raw payload
    # on validation failure, wrap the error as a DeadLetter instead of raising

    try:
        return build_listing(raw)
    except ValidationError as e:
        return DeadLetter(
            source=source,
            raw_payload=raw,
            error_message=str(e),
            failed_at=datetime.now(timezone.utc),
        )


def normalize_batch(
    source: ListingSource,
    raws: list[dict[str, Any]],
    build_listing: ListingBuilder,
) -> NormalizationResult:
    
    #apply try_normalize across a batch, partitioning the outcomes
    
    result = NormalizationResult()
    for raw in raws:
        outcome = try_normalize(source, raw, build_listing)
        if isinstance(outcome, Listing):
            result.ok.append(outcome)
        else:
            result.failed.append(outcome)
    return result