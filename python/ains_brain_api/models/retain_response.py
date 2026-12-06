from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.fact import Fact
    from ..models.superseded_fact import SupersededFact


T = TypeVar("T", bound="RetainResponse")


@_attrs_define
class RetainResponse:
    """
    Attributes:
        already_stored (bool): true: this text was already stored for this user; its facts are listed and nothing is
            charged.
        facts (list[Fact]): The facts stored from this text.
        superseded (list[SupersededFact]): Earlier facts these replaced.
        units (int): Units charged: one per 4 bytes of text, rounded up; 0 when already_stored.
        user_id (str):
    """

    already_stored: bool
    facts: list[Fact]
    superseded: list[SupersededFact]
    units: int
    user_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        already_stored = self.already_stored

        facts = []
        for facts_item_data in self.facts:
            facts_item = facts_item_data.to_dict()
            facts.append(facts_item)

        superseded = []
        for superseded_item_data in self.superseded:
            superseded_item = superseded_item_data.to_dict()
            superseded.append(superseded_item)

        units = self.units

        user_id = self.user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "already_stored": already_stored,
                "facts": facts,
                "superseded": superseded,
                "units": units,
                "user_id": user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.fact import Fact
        from ..models.superseded_fact import SupersededFact

        d = dict(src_dict)
        already_stored = d.pop("already_stored")

        facts = []
        _facts = d.pop("facts")
        for facts_item_data in _facts:
            facts_item = Fact.from_dict(facts_item_data)

            facts.append(facts_item)

        superseded = []
        _superseded = d.pop("superseded")
        for superseded_item_data in _superseded:
            superseded_item = SupersededFact.from_dict(superseded_item_data)

            superseded.append(superseded_item)

        units = d.pop("units")

        user_id = d.pop("user_id")

        retain_response = cls(
            already_stored=already_stored,
            facts=facts,
            superseded=superseded,
            units=units,
            user_id=user_id,
        )

        retain_response.additional_properties = d
        return retain_response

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
