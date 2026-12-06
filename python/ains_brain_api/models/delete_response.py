from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeleteResponse")


@_attrs_define
class DeleteResponse:
    """
    Attributes:
        deleted (bool): false when there was nothing stored for this user.
        deleted_at (datetime.datetime):
        note (str):
        receipt_id (str): Keep this as your record of the deletion.
        user_id (str):
    """

    deleted: bool
    deleted_at: datetime.datetime
    note: str
    receipt_id: str
    user_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deleted = self.deleted

        deleted_at = self.deleted_at.isoformat()

        note = self.note

        receipt_id = self.receipt_id

        user_id = self.user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "deleted": deleted,
                "deleted_at": deleted_at,
                "note": note,
                "receipt_id": receipt_id,
                "user_id": user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        deleted = d.pop("deleted")

        deleted_at = datetime.datetime.fromisoformat(d.pop("deleted_at"))

        note = d.pop("note")

        receipt_id = d.pop("receipt_id")

        user_id = d.pop("user_id")

        delete_response = cls(
            deleted=deleted,
            deleted_at=deleted_at,
            note=note,
            receipt_id=receipt_id,
            user_id=user_id,
        )

        delete_response.additional_properties = d
        return delete_response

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
