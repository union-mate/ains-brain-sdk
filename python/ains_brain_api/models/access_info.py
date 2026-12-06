from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_info_op import AccessInfoOp

T = TypeVar("T", bound="AccessInfo")


@_attrs_define
class AccessInfo:
    """
    Attributes:
        at (datetime.datetime):
        by_user_id (str):
        grant_id (str):
        op (AccessInfoOp):
    """

    at: datetime.datetime
    by_user_id: str
    grant_id: str
    op: AccessInfoOp
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        by_user_id = self.by_user_id

        grant_id = self.grant_id

        op = self.op.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "by_user_id": by_user_id,
                "grant_id": grant_id,
                "op": op,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        by_user_id = d.pop("by_user_id")

        grant_id = d.pop("grant_id")

        op = AccessInfoOp(d.pop("op"))

        access_info = cls(
            at=at,
            by_user_id=by_user_id,
            grant_id=grant_id,
            op=op,
        )

        access_info.additional_properties = d
        return access_info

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
