"""Hub API helpers for local YouTrack admin recovery flows.

Responsibility: Encapsulate Hub REST requests and identifier extraction helpers.
Usage: Import `HubApi` and helper constants/functions from recovery flows.
Boundary: Network I/O against the local Hub API only; no repo env or file handling.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

from di_effect_tooling.work_tracking.env_contract import YOUTRACK_URL_ENV

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CORE_AUTH_MODULE_TYPE',
    'EMAIL_DETAIL_TOKEN',
    'HubApi',
    'HubRequestError',
    'LOGIN_DETAIL_TOKEN',
    'detail_identifier',
    'detail_type_matches',
    'extract_profile_email',
]

# ============================================================================
# Types and Constants
# ============================================================================

_USER_FIELDS = (
    'id,login,name,profile(email(email,verified)),'
    'details(id,login,email(email),authModule(id,name,type),type)'
)
_AUTH_MODULE_FIELDS = 'id,name,type,isDefault,disabled'
_RESOLVE_FIELDS = 'id,authModuleName,user(id,login),login'

LOGIN_DETAIL_TOKEN = 'loginuserdetails'  # noqa: S105
EMAIL_DETAIL_TOKEN = 'emailuserdetails'  # noqa: S105
CORE_AUTH_MODULE_TYPE = 'coreauthmodule'
_LOGIN_DETAIL_JSON_TYPE = 'LoginuserdetailsJSON'
_PLAIN_PASSWORD_JSON_TYPE = 'PlainpasswordJSON'  # noqa: S105
_CREATE_DETAIL_AUTH_MODULE_TYPE = 'coreauthmodule'
_CREATE_DETAIL_USER_TYPE = 'user'
_HTTP_NOT_FOUND = 404


class HubRequestError(RuntimeError):
    """Represent one failed Hub REST request with optional HTTP status."""

    def __init__(
        self,
        *,
        method: str,
        path: str,
        status: Optional[int] = None,
        detail: str = '',
        reason: str = '',
    ) -> None:
        """Initialize one Hub request error with normalized request context.

        Args:
            method (str): HTTP method used for the request.
            path (str): Hub REST path used for the request.
            status (Optional[int]): Optional HTTP status code.
            detail (str): Optional decoded response body or error detail.
            reason (str): Optional transport-level failure reason.
        """
        self.method = str(method)
        self.path = str(path)
        self.status = status
        self.detail = str(detail or '').strip()
        self.reason = str(reason or '').strip()
        if status is not None:
            message = 'Hub request failed: method={0} path={1} status={2}'.format(
                self.method,
                self.path,
                int(status),
            )
            if self.detail:
                message = '{0} detail={1}'.format(message, self.detail)
        else:
            message = 'Hub request failed: method={0} path={1}'.format(self.method, self.path)
            if self.reason:
                message = '{0} reason={1}'.format(message, self.reason)
        super().__init__(message)


class HubApi(object):
    """Minimal Hub REST client for local YouTrack admin recovery flows."""

    def __init__(self, *, base_url: str, token: str, timeout_seconds: int) -> None:
        """Initialize one Hub client from normalized runtime settings.

        Args:
            base_url (str): Base YouTrack or Hub URL.
            token (str): Permanent token used for Hub API requests.
            timeout_seconds (int): Per-request timeout in seconds.
        """
        self.base_url = _normalize_youtrack_base_url(base_url).rstrip('/')
        self.api_base = '{0}/hub/api/rest'.format(self.base_url)
        self.token = str(token or '').strip()
        self.timeout_seconds = int(timeout_seconds)

    def search_users(self, query: str) -> List[Dict[str, object]]:
        """Search users via Hub query syntax.

        Args:
            query (str): Hub query expression.

        Returns:
            List[Dict[str, object]]: Matching user payloads.
        """
        payload = self._request(
            method='GET',
            path='users',
            query={
                'fields': _USER_FIELDS,
                'query': str(query or ''),
            },
        )
        return _coerce_dict_items(_coerce_dict(payload).get('users'))

    def get_user(self, user_id: str) -> Dict[str, object]:
        """Fetch one Hub user by id.

        Args:
            user_id (str): Hub user id.

        Returns:
            Dict[str, object]: Hub user payload.

        Raises:
            TypeError: If the Hub response is not a JSON object payload.
        """
        payload = self._request(
            method='GET',
            path='users/{0}'.format(str(user_id or '').strip()),
            query={'fields': _USER_FIELDS},
        )
        if not isinstance(payload, dict):
            raise TypeError('Hub user payload is not a JSON object')
        return _coerce_dict(payload)

    def list_user_details(self) -> List[Dict[str, object]]:
        """List user details across Hub.

        Returns:
            List[Dict[str, object]]: Hub user detail payloads.
        """
        payload = self._request(
            method='GET',
            path='userdetails',
            query={
                'fields': 'id,login,email(email),authModule(id,name,type),user(id,login),type',
            },
        )
        return _coerce_dict_items(_coerce_dict(payload).get('userdetails'))

    def list_auth_modules(self) -> List[Dict[str, object]]:
        """List configured Hub auth modules.

        Returns:
            List[Dict[str, object]]: Configured Hub auth-module payloads.
        """
        payload = self._request(
            method='GET',
            path='authmodules',
            query={'fields': _AUTH_MODULE_FIELDS},
        )
        return _coerce_dict_items(_coerce_dict(payload).get('authmodules'))

    def update_user(self, *, user_id: str, body: Mapping[str, object]) -> Dict[str, object]:
        """Patch one Hub user object.

        Args:
            user_id (str): Hub user id to update.
            body (Mapping[str, object]): Partial Hub user payload to apply.

        Returns:
            Dict[str, object]: Updated Hub user payload when returned.
        """
        payload = self._request(
            method='POST',
            path='users/{0}'.format(str(user_id or '').strip()),
            body=body,
        )
        if not isinstance(payload, dict):
            return {}
        return _coerce_dict(payload)

    def delete_user_detail(self, *, user_id: str, detail_id: str) -> None:
        """Delete one detail from one Hub user.

        Args:
            user_id (str): Hub user id that owns the detail.
            detail_id (str): Hub user-detail id to delete.
        """
        self._request(
            method='DELETE',
            path='users/{0}/userdetails/{1}'.format(
                str(user_id or '').strip(),
                str(detail_id or '').strip(),
            ),
        )

    def create_login_detail(
        self,
        *,
        user_id: str,
        auth_module_id: str,
        login: str,
        password: str,
    ) -> Dict[str, object]:
        """Create one core login detail for one Hub user.

        Args:
            user_id (str): Hub user id that will own the detail.
            auth_module_id (str): Core auth-module id for the new detail.
            login (str): Login identifier to create.
            password (str): Password for the new login detail.

        Returns:
            Dict[str, object]: Created Hub login-detail payload.

        Raises:
            TypeError: If Hub does not return a JSON object payload.
        """
        payload = self._request(
            method='POST',
            path='userdetails',
            body={
                'type': _LOGIN_DETAIL_JSON_TYPE,
                'login': str(login or '').strip(),
                'password': {
                    'type': _PLAIN_PASSWORD_JSON_TYPE,
                    'value': str(password or ''),
                },
                'authModule': {
                    'id': str(auth_module_id or '').strip(),
                    'type': _CREATE_DETAIL_AUTH_MODULE_TYPE,
                },
                'user': {
                    'id': str(user_id or '').strip(),
                    'type': _CREATE_DETAIL_USER_TYPE,
                },
            },
        )
        if not isinstance(payload, dict):
            raise TypeError('Hub login detail creation did not return a JSON object')
        return _coerce_dict(payload)

    def resolve_credentials(
        self,
        *,
        auth_module_id: str,
        username: str,
        password: str,
    ) -> Optional[Dict[str, object]]:
        """Resolve one credential pair to a Hub detail payload when valid.

        Args:
            auth_module_id (str): Hub auth-module id used for resolution.
            username (str): Username or login identifier to resolve.
            password (str): Password paired with the username.

        Returns:
            Optional[Dict[str, object]]: Resolved detail payload, empty payload, or ``None`` when
                the auth module is missing.

        Raises:
            HubRequestError: If Hub returns a non-404 request failure.
        """
        try:
            payload = self._request(
                method='POST',
                path='authmodules/{0}/resolve'.format(str(auth_module_id or '').strip()),
                query={'fields': _RESOLVE_FIELDS},
                body={
                    'username': str(username or '').strip(),
                    'password': str(password or ''),
                },
            )
        except HubRequestError as exc:
            if exc.status == _HTTP_NOT_FOUND:
                return None
            raise
        if not isinstance(payload, dict):
            return {}
        return _coerce_dict(payload)

    def _request(
        self,
        *,
        method: str,
        path: str,
        query: Optional[Mapping[str, str]] = None,
        body: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Execute one Hub REST request and decode JSON responses.

        Args:
            method (str): HTTP method to execute.
            path (str): Hub REST path relative to ``/hub/api/rest``.
            query (Optional[Mapping[str, str]]): Optional query-string parameters.
            body (Optional[Mapping[str, object]]): Optional JSON request body.

        Returns:
            object: Decoded JSON response payload, or an empty mapping for empty responses.

        Raises:
            HubRequestError: If Hub returns an HTTP or transport-level request failure.
            RuntimeError: If Hub returns a non-JSON response body.
        """
        url = '{0}/{1}'.format(self.api_base, str(path or '').lstrip('/'))
        if query:
            url = '{0}?{1}'.format(url, urlencode(query))
        payload = None
        if body is not None:
            payload = json.dumps(body, ensure_ascii=True).encode('utf-8')
        headers = {
            'Authorization': 'Bearer {0}'.format(self.token),
            'Accept': 'application/json',
        }
        if payload is not None:
            headers['Content-Type'] = 'application/json'
        request = Request(url, data=payload, headers=headers, method=str(method or 'GET'))  # noqa: S310
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                text = response.read().decode('utf-8', errors='replace')
        except HTTPError as exc:
            detail = exc.read().decode('utf-8', errors='replace')
            raise HubRequestError(
                method=method,
                path=path,
                status=exc.code,
                detail=detail,
            ) from exc
        except URLError as exc:
            raise HubRequestError(
                method=method,
                path=path,
                reason=str(exc.reason),
            ) from exc
        if not text.strip():
            return {}
        try:
            return json.loads(text)
        except ValueError as exc:
            message = 'Hub response is not valid JSON: method={0} path={1}'.format(
                method,
                path,
            )
            raise RuntimeError(message) from exc


def detail_type_matches(detail: Mapping[str, object], token: str) -> bool:
    """Return whether one Hub detail payload matches one logical detail token.

    Args:
        detail (Mapping[str, object]): Hub detail payload.
        token (str): Logical detail token to match.

    Returns:
        bool: True when the detail type contains the requested token.
    """
    return str(detail.get('type', '') or '').strip().lower().find(str(token or '').lower()) >= 0


def detail_identifier(detail: Mapping[str, object]) -> str:
    """Extract one human login/email identifier from one Hub detail payload.

    Args:
        detail (Mapping[str, object]): Hub detail payload.

    Returns:
        str: Human-readable login or email identifier.
    """
    login = str(detail.get('login', '') or '').strip()
    if login:
        return login
    return str(_coerce_dict(detail.get('email')).get('email', '') or '').strip()


def extract_profile_email(user: Mapping[str, object]) -> str:
    """Extract one profile email value from one Hub user payload.

    Args:
        user (Mapping[str, object]): Hub user payload.

    Returns:
        str: Profile email value when present.
    """
    profile = user.get('profile')
    if not isinstance(profile, dict):
        return ''
    email = profile.get('email')
    if not isinstance(email, dict):
        return ''
    return str(email.get('email', '') or '').strip()


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_youtrack_base_url(raw: str) -> str:
    """Normalize one YouTrack base URL to a host root without Hub path suffixes.

    Args:
        raw (str): Raw YouTrack URL value.

    Returns:
        str: Normalized base URL without Hub API suffixes.

    Raises:
        RuntimeError: If the configured URL is not a valid HTTP(S) base URL.
    """
    text = str(raw or '').strip().rstrip('/')
    if text.endswith('/hub/api/rest'):
        text = text[: -len('/hub/api/rest')]
    elif text.endswith('/hub'):
        text = text[: -len('/hub')]
    parsed = urlparse(text)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        message = 'Invalid {0} value: {1}'.format(YOUTRACK_URL_ENV, raw)
        raise RuntimeError(message)
    return '{0}://{1}'.format(parsed.scheme, parsed.netloc)


def _coerce_dict(raw: object) -> Dict[str, object]:
    """Normalize one arbitrary JSON object payload to a typed dict.

    Args:
        raw (object): Arbitrary payload expected to be a JSON object.

    Returns:
        Dict[str, object]: Typed dictionary payload, or an empty mapping when invalid.
    """
    if not isinstance(raw, dict):
        return {}
    return cast(Dict[str, object], raw)


def _coerce_dict_items(raw: object) -> List[Dict[str, object]]:
    """Normalize one arbitrary collection payload to a list of JSON objects.

    Args:
        raw (object): Arbitrary payload expected to contain list items.

    Returns:
        List[Dict[str, object]]: Dictionary items extracted from the input list.
    """
    if not isinstance(raw, list):
        return []
    items: List[Dict[str, object]] = []
    for item in raw:
        if isinstance(item, dict):
            items.append(cast(Dict[str, object], item))
    return items
