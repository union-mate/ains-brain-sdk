from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.recalled_fact_status import RecalledFactStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="RecalledFact")


@_attrs_define
class RecalledFact:
    """
    Attributes:
        fact (str): The fact as stored.
        id (str):
        recorded_at (datetime.datetime):
        said_at (datetime.datetime): When it was said.
        status (RecalledFactStatus): current; scheduled (stated, not yet in effect); standing (a rule for every reply).
        why (str): In plain words: where the fact came from and when.
        effective_from (None | str | Unset): When it takes or took effect, if known.
        source_text (None | str | Unset): The text the fact came from.
        valid_from (None | str | Unset):
        valid_to (None | str | Unset):
    """

    fact: str
    id: str
    recorded_at: datetime.datetime
    said_at: datetime.datetime
    status: RecalledFactStatus
    why: str
    effective_from: None | str | Unset = UNSET
    source_text: None | str | Unset = UNSET
    valid_from: None | str | Unset = UNSET
    valid_to: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fact = self.fact

        id = self.id

        recorded_at = self.recorded_at.isoformat()

        said_at = self.said_at.isoformat()

        status = self.status.value

        why = self.why

        effective_from: None | str | Unset
        if isinstance(self.effective_from, Unset):
            effective_from = UNSET
        else:
            effective_from = self.effective_from

        source_text: None | str | Unset
        if isinstance(self.source_text, Unset):
            source_text = UNSET
        else:
            source_text = self.source_text

        valid_from: None | str | Unset
        if isinstance(self.valid_from, Unset):
            valid_from = UNSET
        else:
            valid_from = self.valid_from

        valid_to: None | str | Unset
        if isinstance(self.valid_to, Unset):
            valid_to = UNSET
        else:
            valid_to = self.valid_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fact": fact,
                "id": id,
                "recorded_at": recorded_at,
                "said_at": said_at,
                "status": status,
                "why": why,
            }
        )
        if effective_from is not UNSET:
            field_dict["effective_from"] = effective_from
        if source_text is not UNSET:
            field_dict["source_text"] = source_text
        if valid_from is not UNSET:
            field_dict["valid_from"] = valid_from
        if valid_to is not UNSET:
            field_dict["valid_to"] = valid_to

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        fact = d.pop("fact")

        id = d.pop("id")

        recorded_at = datetime.datetime.fromisoformat(d.pop("recorded_at"))

        said_at = datetime.datetime.fromisoformat(d.pop("said_at"))

        status = RecalledFactStatus(d.pop("status"))

        why = d.pop("why")

        def _parse_effective_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        effective_from = _parse_effective_from(d.pop("effective_from", UNSET))

        def _parse_source_text(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        source_text = _parse_source_text(d.pop("source_text", UNSET))

        def _parse_valid_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        valid_from = _parse_valid_from(d.pop("valid_from", UNSET))

        def _parse_valid_to(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        valid_to = _parse_valid_to(d.pop("valid_to", UNSET))

        recalled_fact = cls(
            fact=fact,
            id=id,
            recorded_at=recorded_at,
            said_at=said_at,
            status=status,
            why=why,
            effective_from=effective_from,
            source_text=source_text,
            valid_from=valid_from,
            valid_to=valid_to,
        )

        recalled_fact.additional_properties = d
        return recalled_fact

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
