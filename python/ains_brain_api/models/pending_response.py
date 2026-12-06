from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pending_response_status import PendingResponseStatus

T = TypeVar("T", bound="PendingResponse")


@_attrs_define
class PendingResponse:
    """
    Attributes:
        message (str):
        request_id (str):
        status (PendingResponseStatus):
        status_url (str): GET it to learn whether the write was stored and charged. Resend only if it says not_stored.
            An absolute URL; where the service has no public URL set, a path on the API's host.
    """

    message: str
    request_id: str
    status: PendingResponseStatus
    status_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        request_id = self.request_id

        status = self.status.value

        status_url = self.status_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "message": message,
                "request_id": request_id,
                "status": status,
                "status_url": status_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        message = d.pop("message")

        request_id = d.pop("request_id")

        status = PendingResponseStatus(d.pop("status"))

        status_url = d.pop("status_url")

        pending_response = cls(
            message=message,
            request_id=request_id,
            status=status,
            status_url=status_url,
        )

        pending_response.additional_properties = d
        return pending_response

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
