from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.request_status_response_op import RequestStatusResponseOp
from ..models.request_status_response_status import RequestStatusResponseStatus

T = TypeVar("T", bound="RequestStatusResponse")


@_attrs_define
class RequestStatusResponse:
    """
    Attributes:
        at (datetime.datetime):
        charged (bool): false with stored when the text was already stored by an earlier write: nothing new was written.
        op (RequestStatusResponseOp):
        request_id (str):
        status (RequestStatusResponseStatus): pending: still being settled; stored or not_stored: final; review: we
            could not tell and a person will settle it (never charged twice).
    """

    at: datetime.datetime
    charged: bool
    op: RequestStatusResponseOp
    request_id: str
    status: RequestStatusResponseStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        charged = self.charged

        op = self.op.value

        request_id = self.request_id

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "charged": charged,
                "op": op,
                "request_id": request_id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        charged = d.pop("charged")

        op = RequestStatusResponseOp(d.pop("op"))

        request_id = d.pop("request_id")

        status = RequestStatusResponseStatus(d.pop("status"))

        request_status_response = cls(
            at=at,
            charged=charged,
            op=op,
            request_id=request_id,
            status=status,
        )

        request_status_response.additional_properties = d
        return request_status_response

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
