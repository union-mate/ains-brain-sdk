from enum import StrEnum


class PendingResponseStatus(StrEnum):
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
