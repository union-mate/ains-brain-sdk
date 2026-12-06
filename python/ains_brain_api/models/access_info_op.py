from enum import StrEnum


class AccessInfoOp(StrEnum):
    CORRECT = "correct"
    HISTORY = "history"
    LIST = "list"
    RECALL = "recall"
    RETAIN = "retain"

    def __str__(self) -> str:
        return str(self.value)
