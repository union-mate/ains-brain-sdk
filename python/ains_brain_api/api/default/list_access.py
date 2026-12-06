from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.access_response import AccessResponse
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    user_id: str,
    *,
    limit: int | Unset = UNSET,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(ains_as_user, Unset):
        headers["AINS-As-User"] = ains_as_user

    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = idempotency_key

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/users/{user_id}/access".format(
            user_id=quote(str(user_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AccessResponse | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = AccessResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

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

    if response.status_code == 503:
        response_503 = ErrorResponse.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AccessResponse | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient,
    limit: int | Unset = UNSET,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> Response[AccessResponse | ErrorResponse]:
    """Every call other users made under this user's grants, newest first. Free.

    Args:
        user_id (str):
        limit (int | Unset):
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccessResponse | ErrorResponse]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        limit=limit,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    user_id: str,
    *,
    client: AuthenticatedClient,
    limit: int | Unset = UNSET,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> AccessResponse | ErrorResponse | None:
    """Every call other users made under this user's grants, newest first. Free.

    Args:
        user_id (str):
        limit (int | Unset):
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccessResponse | ErrorResponse
    """

    return sync_detailed(
        user_id=user_id,
        client=client,
        limit=limit,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient,
    limit: int | Unset = UNSET,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> Response[AccessResponse | ErrorResponse]:
    """Every call other users made under this user's grants, newest first. Free.

    Args:
        user_id (str):
        limit (int | Unset):
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccessResponse | ErrorResponse]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        limit=limit,
        ains_as_user=ains_as_user,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    user_id: str,
    *,
    client: AuthenticatedClient,
    limit: int | Unset = UNSET,
    ains_as_user: str | Unset = UNSET,
    idempotency_key: str | Unset = UNSET,
) -> AccessResponse | ErrorResponse | None:
    """Every call other users made under this user's grants, newest first. Free.

    Args:
        user_id (str):
        limit (int | Unset):
        ains_as_user (str | Unset):
        idempotency_key (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccessResponse | ErrorResponse
    """

    return (
        await asyncio_detailed(
            user_id=user_id,
            client=client,
            limit=limit,
            ains_as_user=ains_as_user,
            idempotency_key=idempotency_key,
        )
    ).parsed
