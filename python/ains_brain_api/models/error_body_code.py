from enum import StrEnum


class ErrorBodyCode(StrEnum):
    AT_CAPACITY = "at_capacity"
    BALANCE_EMPTY = "balance_empty"
    BRAIN_UNAVAILABLE = "brain_unavailable"
    CONFLICT = "conflict"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    INTERNAL = "internal"
    INVALID_KEY = "invalid_key"
    INVALID_REQUEST = "invalid_request"
    NOT_CONFIRMED = "not_confirmed"
    NOT_FOUND = "not_found"
    NOT_STORED = "not_stored"
    RATE_LIMITED = "rate_limited"
    READ_ONLY_KEY = "read_only_key"
    TEMPORARILY_UNAVAILABLE = "temporarily_unavailable"
    TOO_LARGE = "too_large"
    UNDER_REVIEW = "under_review"

    def __str__(self) -> str:
        return str(self.value)
