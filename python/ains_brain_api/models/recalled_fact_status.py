from enum import StrEnum


class RecalledFactStatus(StrEnum):
    CURRENT = "current"
    SCHEDULED = "scheduled"
    STANDING = "standing"

    def __str__(self) -> str:
        return str(self.value)
