from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CorrectionResponse")


@_attrs_define
class CorrectionResponse:
    """
    Attributes:
        at (datetime.datetime): When the correction was recorded.
        fact (str): The fact as it was.
        fact_id (str):
        kind (str):
        user_id (str):
        note (None | str | Unset):
    """

    at: datetime.datetime
    fact: str
    fact_id: str
    kind: str
    user_id: str
    note: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        fact = self.fact

        fact_id = self.fact_id

        kind = self.kind

        user_id = self.user_id

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "fact": fact,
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
        at = datetime.datetime.fromisoformat(d.pop("at"))

        fact = d.pop("fact")

        fact_id = d.pop("fact_id")

        kind = d.pop("kind")

        user_id = d.pop("user_id")

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        correction_response = cls(
            at=at,
            fact=fact,
            fact_id=fact_id,
            kind=kind,
            user_id=user_id,
            note=note,
        )

        correction_response.additional_properties = d
        return correction_response

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
