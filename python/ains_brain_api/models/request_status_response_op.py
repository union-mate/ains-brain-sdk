from enum import StrEnum


class RequestStatusResponseOp(StrEnum):
    CORRECT = "correct"
    RETAIN = "retain"

    def __str__(self) -> str:
        return str(self.value)
