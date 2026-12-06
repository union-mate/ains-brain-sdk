from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.recalled_fact import RecalledFact


T = TypeVar("T", bound="RecallResponse")


@_attrs_define
class RecallResponse:
    """
    Attributes:
        facts (list[RecalledFact]): Ranked, best first.
        units (int): Units charged: one per 4 bytes of query, rounded up.
        user_id (str):
    """

    facts: list[RecalledFact]
    units: int
    user_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        facts = []
        for facts_item_data in self.facts:
            facts_item = facts_item_data.to_dict()
            facts.append(facts_item)

        units = self.units

        user_id = self.user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "facts": facts,
                "units": units,
                "user_id": user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.recalled_fact import RecalledFact

        d = dict(src_dict)
        facts = []
        _facts = d.pop("facts")
        for facts_item_data in _facts:
            facts_item = RecalledFact.from_dict(facts_item_data)

            facts.append(facts_item)

        units = d.pop("units")

        user_id = d.pop("user_id")

        recall_response = cls(
            facts=facts,
            units=units,
            user_id=user_id,
        )

        recall_response.additional_properties = d
        return recall_response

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
