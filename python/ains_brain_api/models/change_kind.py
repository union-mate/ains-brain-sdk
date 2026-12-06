from enum import StrEnum


class ChangeKind(StrEnum):
    CLOSED = "closed"
    NEVER_TRUE = "never_true"
    RECORDED = "recorded"
    REMOVED = "removed"
    SUPERSEDED = "superseded"
    UPDATE = "update"

    def __str__(self) -> str:
        return str(self.value)
