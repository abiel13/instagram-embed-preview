"""Small client for Instagram's official oEmbed endpoint."""

from __future__ import annotations

import json
import re
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

API_ENDPOINT = "https://graph.facebook.com/v27.0/instagram_oembed"
REQUEST_TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 1_048_576
_INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com"}
_POST_PATH = re.compile(r"/(?:p|reel)/[A-Za-z0-9_-]+/?\Z")
_RATE_LIMIT_CODES = {4, 17, 32, 613, 80004}


class PreviewError(Exception):
    """An expected error that can be shown directly to the CLI user."""


def normalize_post_url(value: str) -> str:
    """Validate and canonicalize an HTTPS Instagram post or Reel URL."""
    if not isinstance(value, str) or not value.strip():
        raise PreviewError("Provide an HTTPS Instagram post or Reel URL.")

    try:
        parsed = urlsplit(value.strip())
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise PreviewError("That Instagram URL is malformed.") from exc

    if (
        parsed.scheme.lower() != "https"
        or host is None
        or host.lower() not in _INSTAGRAM_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.fragment
        or not _POST_PATH.fullmatch(parsed.path)
    ):
        raise PreviewError(
            "Use an HTTPS Instagram post URL (/p/…) or Reel URL (/reel/…)."
        )

    # Query strings on share URLs are not needed by oEmbed; omit them from the
    # API request and keep only the canonical Instagram post path.
    return urlunsplit(("https", "www.instagram.com", parsed.path, "", ""))


class _NoRedirectHandler(HTTPRedirectHandler):
    """Keep the client on the single documented API endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def _open_api_request(request: Request, timeout: int):
    opener = build_opener(_NoRedirectHandler())
    return opener.open(request, timeout=timeout)


def _raise_http_error(error: HTTPError) -> None:
    if error.code == 429:
        raise PreviewError(
            "Instagram's oEmbed API rate limit was reached. Try again later."
        ) from error
    if error.code in {400, 401, 403, 404, 410}:
        raise PreviewError(
            "Instagram rejected this embed or the post is unavailable."
        ) from error
    raise PreviewError(
        f"Instagram's oEmbed API is unavailable (HTTP {error.code}). Try again later."
    ) from error


def _raise_api_error(payload: object) -> None:
    if not isinstance(payload, dict) or "error" not in payload:
        return

    error = payload["error"]
    code = error.get("code") if isinstance(error, dict) else None
    if code in _RATE_LIMIT_CODES:
        raise PreviewError(
            "Instagram's oEmbed API rate limit was reached. Try again later."
        )
    raise PreviewError("Instagram rejected this embed or the post is unavailable.")


def fetch_embed_html(post_url: str) -> str:
    """Fetch only the embed HTML needed to render a public post or Reel."""
    canonical_url = normalize_post_url(post_url)
    request_url = f"{API_ENDPOINT}?{urlencode({'url': canonical_url, 'fields': 'html'})}"
    request = Request(
        request_url,
        headers={
            "Accept": "application/json",
            "User-Agent": "instagram-embed-preview/0.1.0",
        },
        method="GET",
    )

    try:
        with _open_api_request(request, REQUEST_TIMEOUT_SECONDS) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        _raise_http_error(exc)
    except (TimeoutError, socket.timeout) as exc:
        raise PreviewError("The request to Instagram timed out. Try again.") from exc
    except URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise PreviewError("The request to Instagram timed out. Try again.") from exc
        raise PreviewError(
            "Could not reach Instagram's oEmbed API. Check your connection and try again."
        ) from exc
    except OSError as exc:
        raise PreviewError(
            "Could not reach Instagram's oEmbed API. Check your connection and try again."
        ) from exc

    if len(body) > MAX_RESPONSE_BYTES:
        raise PreviewError("Instagram returned an unexpectedly large oEmbed response.")

    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PreviewError("Instagram returned an unreadable oEmbed response.") from exc

    _raise_api_error(payload)
    if not isinstance(payload, dict):
        raise PreviewError("Instagram returned an unreadable oEmbed response.")

    embed_html = payload.get("html")
    if not isinstance(embed_html, str) or not embed_html.strip():
        raise PreviewError(
            "Instagram did not return embed HTML; the post may be unavailable."
        )
    return embed_html
