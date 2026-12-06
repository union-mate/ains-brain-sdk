from enum import StrEnum


class CorrectionRequestKind(StrEnum):
    NEVER_TRUE = "never_true"
    UPDATE = "update"

    def __str__(self) -> str:
        return str(self.value)
