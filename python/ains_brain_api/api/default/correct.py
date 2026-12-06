from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.correction_request import CorrectionRequest
from ...models.correction_response import CorrectionResponse
from ...models.error_response import ErrorResponse
from ...models.pending_response import PendingResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CorrectionRequest,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(ains_as_user, Unset):
        headers["AINS-As-User"] = ains_as_user

    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = idempotency_key

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/corrections",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CorrectionResponse | ErrorResponse | PendingResponse | None:
    if response.status_code == 200:
        response_200 = CorrectionResponse.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = PendingResponse.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = ErrorResponse.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = ErrorResponse.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = ErrorResponse.from_dict(response.json())

        return response_413

    if response.status_code == 429:
        response_429 = ErrorResponse.from_dict(response.json())

        return response_429

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if response.status_code == 502:
        response_502 = ErrorResponse.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = ErrorResponse.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[CorrectionResponse | ErrorResponse | PendingResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CorrectionRequest,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> Response[CorrectionResponse | ErrorResponse | PendingResponse]:
    """Correct a fact: no longer true, or never true.

    Args:
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):
        body (CorrectionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CorrectionResponse | ErrorResponse | PendingResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: CorrectionRequest,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> CorrectionResponse | ErrorResponse | PendingResponse | None:
    """Correct a fact: no longer true, or never true.

    Args:
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):
        body (CorrectionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CorrectionResponse | ErrorResponse | PendingResponse
    """

    return sync_detailed(
        client=client,
        body=body,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CorrectionRequest,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> Response[CorrectionResponse | ErrorResponse | PendingResponse]:
    """Correct a fact: no longer true, or never true.

    Args:
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):
        body (CorrectionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CorrectionResponse | ErrorResponse | PendingResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CorrectionRequest,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> CorrectionResponse | ErrorResponse | PendingResponse | None:
    """Correct a fact: no longer true, or never true.

    Args:
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):
        body (CorrectionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CorrectionResponse | ErrorResponse | PendingResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            ains_as_user=ains_as_user,
            idempotency_key=idempotency_key,
        )
    ).parsed
