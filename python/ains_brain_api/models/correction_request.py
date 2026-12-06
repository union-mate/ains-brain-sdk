from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define

from ..models.correction_request_kind import CorrectionRequestKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CorrectionRequest")


@_attrs_define
class CorrectionRequest:
    """
    Attributes:
        fact_id (str): The id of the fact to correct.
        kind (CorrectionRequestKind): update: the fact was true but no longer is (kept in history). never_true: the end
            user says it was never true; send it only on the end user's own correction.
        user_id (str): Your own opaque id for the end user.
        note (None | str | Unset): Why, in the end user's words. At most 2,000 bytes.
    """

    fact_id: str
    kind: CorrectionRequestKind
    user_id: str
    note: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        fact_id = self.fact_id

        kind = self.kind.value

        user_id = self.user_id

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fact_id": fact_id,
                "kind": kind,
                "user_id": user_id,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        fact_id = d.pop("fact_id")

        kind = CorrectionRequestKind(d.pop("kind"))

        user_id = d.pop("user_id")

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        correction_request = cls(
            fact_id=fact_id,
            kind=kind,
            user_id=user_id,
            note=note,
        )

        return correction_request
