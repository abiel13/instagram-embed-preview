# Technical notes

## Request boundaries

- Uses the documented `GET https://graph.facebook.com/v27.0/instagram_oembed` endpoint.
- Requests the `html` field only, then inserts that field into the preview page for display.
- Accepts only HTTPS Instagram post (`/p/.../`) and Reel (`/reel/.../`) URLs, canonicalized to `www.instagram.com`.
- Disables redirects so the client stays on the fixed API endpoint.
- Bounds the request with a timeout and response-size limit.
- Does not extract or persist post data for analytics.

## Error behavior

The CLI reports malformed URLs, rejected or unavailable embeds, network failures, timeouts, rate limits, and unreadable responses with user-facing messages.

## Verification

Unit tests use mocked responses and make no network requests:

```console
python -m unittest discover -s tests -v
```

The documented sample URL was also used for a tokenless live request on 2026-12-10.

Reference: [Instagram oEmbed documentation](https://developers.facebook.com/documentation/instagram-platform/oembed).
