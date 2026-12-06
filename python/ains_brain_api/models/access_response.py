from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.access_info import AccessInfo


T = TypeVar("T", bound="AccessResponse")


@_attrs_define
class AccessResponse:
    """
    Attributes:
        access (list[AccessInfo]): Calls other users made under this user's grants, newest first.
        user_id (str):
    """

    access: list[AccessInfo]
    user_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access = []
        for access_item_data in self.access:
            access_item = access_item_data.to_dict()
            access.append(access_item)

        user_id = self.user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "access": access,
                "user_id": user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.access_info import AccessInfo

        d = dict(src_dict)
        access = []
        _access = d.pop("access")
        for access_item_data in _access:
            access_item = AccessInfo.from_dict(access_item_data)

            access.append(access_item)

        user_id = d.pop("user_id")

        access_response = cls(
            access=access,
            user_id=user_id,
        )

        access_response.additional_properties = d
        return access_response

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
