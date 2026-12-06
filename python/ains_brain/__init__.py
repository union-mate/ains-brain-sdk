"""AINS Brain: the Python client (Python 3.11+).

Requests are built by ains_brain_api, which is generated from the gateway's OpenAPI document
(``./generate.sh``); this module is the thin layer on top: retries, idempotency keys and typed errors.

Every call made with the key (except get_request) carries an Idempotency-Key that stays the same across retries, so
a retried call is stored and charged once, even when the first answer was lost on the way back. Errors are typed: catch
BalanceEmptyError to tell your user to top up, AinsBrainError for all.
"""

from __future__ import annotations

import datetime as _dt
import email.utils
import random
import re
import time
import uuid
from collections.abc import Callable, Iterator
from typing import Any

import httpx2

from ains_brain_api import Client as _Client
from ains_brain_api.api.default import correct as _correct
from ains_brain_api.api.default import create_grant as _create_grant
from ains_brain_api.api.default import delete_user as _delete_user
from ains_brain_api.api.default import export_user as _export_user
from ains_brain_api.api.default import health as _health
from ains_brain_api.api.default import history as _history
from ains_brain_api.api.default import list_access as _list_access
from ains_brain_api.api.default import list_facts as _list_facts
from ains_brain_api.api.default import list_grants as _list_grants
from ains_brain_api.api.default import recall as _recall
from ains_brain_api.api.default import request_status as _request_status
from ains_brain_api.api.default import retain as _retain
from ains_brain_api.api.default import revoke_grant as _revoke_grant
from ains_brain_api.api.default import status as _status
from ains_brain_api.models import (CorrectionRequest, CorrectionRequestKind, GrantRequest, GrantRequestScope, RecallRequest,
                                   RetainRequest)
from ains_brain_api.types import UNSET

__all__ = [
    "AinsBrain", "AinsBrainError", "InvalidRequestError", "AuthenticationError", "BalanceEmptyError",
    "ReadOnlyKeyError", "NotFoundError", "ConflictError", "IdempotencyConflictError", "IdempotencyInProgressError", "UnderReviewError", "TooLargeError", "RateLimitError", "UnavailableError", "TemporarilyUnavailableError", "AtCapacityError", "ConnectionError",
    "InvalidResponseError", "NotStoredError", "is_pending", "DEFAULT_BASE_URL", "DEFAULT_WAIT_SECONDS",
]
__version__ = "1.0.0"

Time = str | _dt.datetime  # RFC 3339, e.g. "2026-06-01T09:00:00Z", or an aware datetime

# wait_for_request's default, in seconds: the gateway settles a 202 about pending.settled_after_seconds (300 s) after the call,
# on a sweep every pending.sweep_every_seconds (60 s) (its limits.json, copied to site/truth/gateway_limits.json; a test keeps
# this at least their sum), plus a minute's margin.
DEFAULT_WAIT_SECONDS = 420.0
_now = time.monotonic  # wait_for_request's clock (tests replace it)


class AinsBrainError(Exception):
    """status: the HTTP status (0 when no answer came); code: the API's error code; request_id: the
    gateway's id for the request (X-Request-Id or error.request_id), when the answer had one; idempotency_key: the
    Idempotency-Key the call was sent with. After a connection error or a timeout a write may have been stored:
    resend it only with this same key (a new key could store it twice)."""

    def __init__(self, message: str, status: int, code: str, request_id: str | None = None):
        super().__init__(message)
        self.status, self.code, self.request_id = status, code, request_id
        self.retry_after: float | None = None
        self.idempotency_key: str | None = None

    def __repr__(self):
        return f"{type(self).__name__}(status={self.status}, code={self.code!r}, request_id={self.request_id!r}, message={str(self)!r})"


class InvalidRequestError(AinsBrainError): pass
class AuthenticationError(AinsBrainError): pass
class BalanceEmptyError(AinsBrainError): pass
class ReadOnlyKeyError(AinsBrainError):
    """403 read_only_key: the key can only read."""
class NotFoundError(AinsBrainError): pass
class ConflictError(AinsBrainError): pass
class IdempotencyConflictError(ConflictError):
    """409 idempotency_conflict: the Idempotency-Key was used with a different request, or (IdempotencyInProgressError)
    its first request is still running."""
class IdempotencyInProgressError(IdempotencyConflictError):
    """409 idempotency_conflict because the first request with this key is still running (not a different request).
    Retried with backoff and the same key; raised when it is still running after the retries."""
class UnderReviewError(ConflictError):
    """409 under_review (retain only): the first retain with this Idempotency-Key went to review (its outcome could not be told; a
    person settles it). Not retried. status_url is the first request's status URL, as the API sends it; first_request_id is its id
    for get_request / wait_for_request. Send new work with a new key."""
    status_url: str | None = None
    first_request_id: str | None = None
class TooLargeError(AinsBrainError): pass
class RateLimitError(AinsBrainError): pass
class UnavailableError(AinsBrainError): pass
class TemporarilyUnavailableError(UnavailableError):
    """503 temporarily_unavailable: the balance cannot be checked right now (retried)."""
class AtCapacityError(UnavailableError):
    """503 at_capacity: no room for new end users right now (not retried: it does not clear in seconds)."""
class ConnectionError(AinsBrainError): pass  # noqa: A001 (shadows the builtin inside this module only)
class InvalidResponseError(AinsBrainError):
    """A success status whose body is not the JSON the API promises."""
class NotStoredError(UnavailableError):
    """502 not_stored: the memory could not be written; nothing was stored or charged. Retried with the same key."""


_BY_STATUS = {400: InvalidRequestError, 401: AuthenticationError, 402: BalanceEmptyError, 403: ReadOnlyKeyError, 404: NotFoundError,
              409: ConflictError, 413: TooLargeError, 429: RateLimitError}


_BY_CODE = {"idempotency_conflict": IdempotencyConflictError, "temporarily_unavailable": TemporarilyUnavailableError,
            "at_capacity": AtCapacityError, "not_stored": NotStoredError, "under_review": UnderReviewError}


# The API's public address (config/hosts.json "api"; a test keeps them equal).
DEFAULT_BASE_URL = "https://api-brain.ai-no-te.io"


def is_pending(answer: Any) -> bool:
    """True for a write answered 202: its outcome is not known yet. Read it with get_request or wait_for_request before
    sending it again; answer["idempotency_key"] (added by the SDK) is the key to resend with if it says not_stored."""
    return isinstance(answer, dict) and answer.get("status") == "pending" and isinstance(answer.get("request_id"), str)


# the gateway's two 409 idempotency_conflict answers share a code; only the words tell "still running" apart
_STILL_RUNNING = re.compile(r"still running|is being created", re.I)


def _retryable(e: AinsBrainError) -> bool:
    return ((e.status == 429 or e.status >= 500) and e.code != "at_capacity") or isinstance(e, IdempotencyInProgressError)


class AinsBrain:
    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, max_retries: int = 2,
                 timeout: float = 30.0, max_retry_delay: float = 60.0, sleep: Callable[[float], Any] = time.sleep,
                 write_timeout: float = 300.0):
        """max_retries: retries after the first try, for network errors, 429 and 5xx. timeout: seconds per try for reads.
        write_timeout: seconds per try for writes (retain, correct, delete_user), default 300: the gateway may hold a
        write up to 240 s before it answers 202 (pending). max_retry_delay: the longest wait between tries in seconds,
        Retry-After included."""
        if not api_key:
            raise ValueError("api_key is required: create one in the console.")
        self._key = api_key
        self._base = base_url.rstrip("/")
        self._retries = max_retries
        self._timeout = timeout
        self._write_timeout = write_timeout
        self._max_delay = max_retry_delay
        self._sleep = sleep
        self._api = _Client(base_url=self._base, timeout=httpx2.Timeout(timeout),
                            headers={"accept": "application/json", "user-agent": f"ains-brain-python/{__version__}"})

    def __repr__(self):
        return f"AinsBrain(base_url={self._base!r})"

    def close(self) -> None:
        """Close the connection pool (also done by ``with AinsBrain(...) as brain:``)."""
        self._api.get_httpx_client().close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # --- the API. as_user_id: another of your end users acting on user_id's memory under a live grant (sent as the
    # AINS-As-User header). Every call with the key carries an Idempotency-Key, the same on every retry.
    def retain(self, user_id: str, text: str, occurred_at: Time | None = None, idempotency_key: str | None = None, *,
               as_user_id: str | None = None) -> dict:
        """Store what an end user said. as_user_id needs a read_write grant. A 202 answer (outcome not known yet) is
        returned as a pending dict: see is_pending and wait_for_request."""
        body = RetainRequest(user_id=user_id, text=text, occurred_at=_time("occurred_at", occurred_at))
        return self._send(_retain._get_kwargs(body=body, ains_as_user=_opt(as_user_id), idempotency_key=_key(idempotency_key)), write=True)

    def recall(self, user_id: str, query: str, as_of: Time | None = None, limit: int | None = None,
               idempotency_key: str | None = None, *, as_user_id: str | None = None) -> dict:
        """The facts that answer the query, best first, each with its source text and why. as_of: as things stood then."""
        body = RecallRequest(user_id=user_id, query=query, as_of=_time("as_of", as_of), limit=_opt(limit))
        return self._send(_recall._get_kwargs(body=body, ains_as_user=_opt(as_user_id), idempotency_key=_key(idempotency_key)))

    def correct(self, user_id: str, fact_id: str, kind: str, note: str | None = None, idempotency_key: str | None = None, *,
                as_user_id: str | None = None) -> dict:
        """kind="update": was true, no longer is (as_user_id needs a read_write grant). kind="never_true": never right
        (only on the end user's own correction, never as another user). A 202 answer is returned as a pending dict."""
        body = CorrectionRequest(user_id=user_id, fact_id=fact_id, kind=CorrectionRequestKind(kind), note=_opt(note))
        return self._send(_correct._get_kwargs(body=body, ains_as_user=_opt(as_user_id), idempotency_key=_key(idempotency_key)), write=True)

    def list_facts(self, user_id: str, as_of: Time | None = None, limit: int | None = None, cursor: str | None = None,
                   idempotency_key: str | None = None, *, as_user_id: str | None = None) -> dict:
        """One page of the end user's current facts (as of as_of, default now)."""
        return self._send(_list_facts._get_kwargs(user_id, as_of=_when("as_of", as_of), limit=_opt(limit), cursor=_opt(cursor),
                                                  ains_as_user=_opt(as_user_id), idempotency_key=_key(idempotency_key)))

    def iter_facts(self, user_id: str, as_of: Time | None = None, limit: int | None = None, *,
                   as_user_id: str | None = None) -> Iterator[dict]:
        """Every fact, following pages. All pages are read as of the first page's as_of, so a set that changes
        while you page is never skipped or repeated."""
        cursor = None
        while True:
            page = self.list_facts(user_id, as_of=as_of, limit=limit, cursor=cursor, as_user_id=as_user_id)
            if as_of is None:
                as_of = page["as_of"]
            yield from page["facts"]
            cursor = page.get("next_cursor")
            if not cursor:
                return

    def history(self, user_id: str, fact_id: str, idempotency_key: str | None = None, *, as_user_id: str | None = None) -> dict:
        """The change records of one fact, oldest first."""
        return self._send(_history._get_kwargs(user_id, fact_id=fact_id, ains_as_user=_opt(as_user_id), idempotency_key=_key(idempotency_key)))

    def get_request(self, request_id: str) -> dict:
        """What became of a write answered 202: status pending, stored or not_stored (final), or review (a person settles
        it; never charged twice); and whether it was charged. Sent with no Idempotency-Key: the gateway keeps the first
        answer to a key for 24 h, so a keyed status read would keep answering its first "pending". A NotFoundError
        may be temporary just after the 202 (the outcome is still being recorded): read again, as wait_for_request does;
        never resend the write with a new key."""
        return self._send(_request_status._get_kwargs(request_id))  # no Idempotency-Key: the API ignores one here (every read is current)

    def wait_for_request(self, pending: dict | str, interval: float = 1.0, timeout: float = DEFAULT_WAIT_SECONDS) -> dict:
        """Reads the write's status until it is no longer pending, or until timeout seconds (default 420: the gateway
        settles a 202 in about 5 to 6 minutes); answers the last status read (still "pending" after the timeout). A
        NotFoundError is read again until the timeout (just after a 202 the outcome may not be recorded yet), then raised.
        If it says not_stored, send the write again with pending["idempotency_key"]."""
        request_id = pending if isinstance(pending, str) else pending["request_id"]
        until = _now() + timeout
        while True:
            st = None
            try:
                st = self.get_request(request_id)
            except NotFoundError:
                if _now() >= until:
                    raise
            if (st is not None and st["status"] != "pending") or _now() >= until:
                return st
            self._sleep(min(interval, max(0.0, until - _now())))

    def delete_user(self, user_id: str, idempotency_key: str | None = None) -> dict:
        """Delete everything stored for this end user. Free; never refused for balance. Keep the receipt. Owner only."""
        return self._send(_delete_user._get_kwargs(user_id, idempotency_key=_key(idempotency_key)), write=True)

    def export_user(self, user_id: str, idempotency_key: str | None = None) -> dict:
        """Everything stored for this end user, grants and access record included. Never refused for balance. Owner only."""
        return self._send(_export_user._get_kwargs(user_id, idempotency_key=_key(idempotency_key)))

    def create_grant(self, user_id: str, to_user_id: str, scope: str, expires_at: Time | None = None,
                     idempotency_key: str | None = None) -> dict:
        """Let to_user_id use user_id's memory: scope "read", or "read_write" (read, retain, update corrections). Owner only. Free."""
        body = GrantRequest(to_user_id=to_user_id, scope=GrantRequestScope(scope), expires_at=_time("expires_at", expires_at))
        return self._send(_create_grant._get_kwargs(user_id, body=body, idempotency_key=_key(idempotency_key)))

    def list_grants(self, user_id: str, idempotency_key: str | None = None) -> dict:
        """The grants user_id has made, live or not. Free."""
        return self._send(_list_grants._get_kwargs(user_id, idempotency_key=_key(idempotency_key)))

    def revoke_grant(self, user_id: str, grant_id: str, idempotency_key: str | None = None) -> dict:
        """Revoke a grant; it stops at once. Free."""
        return self._send(_revoke_grant._get_kwargs(user_id, grant_id, idempotency_key=_key(idempotency_key)))

    def list_access(self, user_id: str, limit: int | None = None, idempotency_key: str | None = None) -> dict:
        """Every call other users made under user_id's grants, newest first. Free."""
        return self._send(_list_access._get_kwargs(user_id, limit=_opt(limit), idempotency_key=_key(idempotency_key)))

    def status(self) -> dict:
        """Whether the service can serve memory now: "ok" or "degraded". No key needed."""
        return self._send(_status._get_kwargs(), auth=False)

    def health(self) -> dict:
        return self._send(_health._get_kwargs(), auth=False)

    # --- transport: the same request (and Idempotency-Key) on every try
    def _send(self, kwargs: dict, auth: bool = True, write: bool = False) -> dict:
        # a valid id ([A-Za-z0-9._:-]) never needs encoding and the gateway refuses an encoded one: the generated
        # builder quotes ':' as %3A, so it is put back (nothing else in a valid id is ever quoted)
        kwargs["url"] = kwargs["url"].replace("%3A", ":")
        if auth:
            kwargs.setdefault("headers", {})["authorization"] = "Bearer " + self._key
        client = self._api.get_httpx_client()
        per_try = self._write_timeout if write else self._timeout
        kwargs["timeout"] = httpx2.Timeout(per_try)
        key = kwargs.get("headers", {}).get("Idempotency-Key")

        def with_key(e: AinsBrainError) -> AinsBrainError:
            e.idempotency_key = key
            return e

        last: AinsBrainError | None = None
        for attempt in range(self._retries + 1):
            if attempt:
                self._sleep(self._delay(attempt, last))
            try:
                r = client.request(**kwargs)
            except httpx2.TimeoutException:
                last = with_key(ConnectionError(f"No answer within {per_try} s.", 0, "timeout"))
                continue
            except httpx2.TransportError as e:
                last = with_key(ConnectionError(f"Could not reach the API: {type(e).__name__}.", 0, "connection_error"))
                continue
            rid = r.headers.get("x-request-id")
            if 200 <= r.status_code < 300:
                try:
                    out = r.json()
                    if r.status_code == 202 and is_pending(out):
                        out["idempotency_key"] = kwargs.get("headers", {}).get("Idempotency-Key")
                    return out
                except ValueError:
                    raise with_key(InvalidResponseError(f"The API answered {r.status_code} with a body that is not JSON.",
                                                        r.status_code, "invalid_response", rid)) from None
            last = with_key(_error(r, rid))
            if not _retryable(last):
                raise last
        raise last

    def _delay(self, attempt: int, last: AinsBrainError | None) -> float:
        ra = getattr(last, "retry_after", None)
        if ra is not None:
            return min(ra, self._max_delay)
        return min(self._max_delay, 8.0, 0.5 * 2 ** (attempt - 1)) + random.random() * 0.1


def _error(r: httpx2.Response, rid: str | None) -> AinsBrainError:
    try:
        err = r.json().get("error") or {}
        if not isinstance(err, dict):
            err = {}
    except (ValueError, AttributeError):
        err = {}
    in_progress = err.get("code") == "idempotency_conflict" and bool(_STILL_RUNNING.search(_s(err.get("message")) or ""))
    cls = (IdempotencyInProgressError if in_progress else _BY_CODE.get(err.get("code")) or _BY_STATUS.get(r.status_code)) or (
        UnavailableError if r.status_code >= 500 else AinsBrainError)
    out = cls(_s(err.get("message")) or f"HTTP {r.status_code}", r.status_code, _s(err.get("code")) or f"http_{r.status_code}",
              rid or _s(err.get("request_id")))
    out.retry_after = _retry_after(r.headers.get("retry-after"))
    if isinstance(out, UnderReviewError) and _s(err.get("status_url")):
        out.status_url = err["status_url"]
        m = re.search(r"/v1/requests/([^/?#]+)$", out.status_url)
        out.first_request_id = m.group(1) if m else None
    return out


def _retry_after(h: str | None) -> float | None:
    """Retry-After as seconds or an HTTP date, in seconds."""
    if not h:
        return None
    try:
        return max(0.0, float(h))
    except ValueError:
        pass
    try:
        at = email.utils.parsedate_to_datetime(h)
    except (TypeError, ValueError):
        return None
    return max(0.0, (at - _dt.datetime.now(_dt.timezone.utc)).total_seconds())


def _s(v: Any) -> str | None:
    return v if isinstance(v, str) else None


def _key(k: str | None) -> str:
    return k or "sdk_" + str(uuid.uuid4())


def _opt(v: Any) -> Any:
    return UNSET if v is None else v


def _aware(name: str, t: Time) -> _dt.datetime:
    """t as an aware datetime; a time without a zone is refused here, before any request (the gateway answers 400 to it)."""
    try:
        d = t if isinstance(t, _dt.datetime) else _dt.datetime.fromisoformat(t)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an RFC 3339 time with a time zone, for example 2026-06-01T09:00:00Z "
                         f"(got {t!r}).") from None
    if d.tzinfo is None or d.utcoffset() is None:
        raise ValueError(f"{name} has no time zone: pass an aware datetime (tzinfo set) or a string ending in Z or +hh:mm, "
                         f"for example 2026-06-01T09:00:00Z (got {t!r}).")
    return d


def _time(name: str, t: Time | None) -> Any:
    """A time for a request body: checked for a zone; a string is sent as given."""
    if t is None:
        return UNSET
    d = _aware(name, t)
    return t if isinstance(t, str) else d


def _when(name: str, t: Time | None) -> Any:
    """A time for a query parameter (the generated client sends datetime.isoformat())."""
    if t is None:
        return UNSET
    return _aware(name, t)
