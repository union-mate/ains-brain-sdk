from enum import StrEnum


class RequestStatusResponseStatus(StrEnum):
    NOT_STORED = "not_stored"
    PENDING = "pending"
    REVIEW = "review"
    STORED = "stored"

    def __str__(self) -> str:
        return str(self.value)
