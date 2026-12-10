import io
import json
import socket
import unittest
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from embed_preview.client import (
    API_ENDPOINT,
    PreviewError,
    fetch_embed_html,
    normalize_post_url,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size=-1):
        return self.payload


class NormalizeUrlTests(unittest.TestCase):
    def test_accepts_post_and_reel_urls(self):
        cases = (
            (
                "https://www.instagram.com/p/ABC_123/",
                "https://www.instagram.com/p/ABC_123/",
            ),
            (
                "https://instagram.com/reel/XYZ-789?igsh=share",
                "https://www.instagram.com/reel/XYZ-789",
            ),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(normalize_post_url(value), expected)

    def test_rejects_malformed_and_non_post_urls(self):
        values = (
            "",
            "not a URL",
            "http://www.instagram.com/p/ABC/",
            "https://instagram.com/creator/",
            "https://instagram.com/p/",
            "https://instagram.com.evil.example/p/ABC/",
            "https://user@instagram.com/p/ABC/",
            "https://instagram.com:8443/p/ABC/",
            "https://instagram.com/p/ABC/#fragment",
        )
        for value in values:
            with self.subTest(value=value), self.assertRaises(PreviewError):
                normalize_post_url(value)


class FetchEmbedTests(unittest.TestCase):
    @patch("embed_preview.client._open_api_request")
    def test_requests_fixed_official_endpoint_and_returns_only_html(self, open_request):
        expected_html = '<blockquote class="instagram-media">embed</blockquote>'
        open_request.return_value = FakeResponse(
            json.dumps(
                {
                    "html": expected_html,
                    "provider_name": "Instagram",
                    "author_name": "not used",
                }
            ).encode()
        )

        result = fetch_embed_html("https://www.instagram.com/p/ABC/")

        self.assertEqual(result, expected_html)
        request, timeout = open_request.call_args.args
        parsed_request = urlsplit(request.full_url)
        self.assertEqual(f"{parsed_request.scheme}://{parsed_request.netloc}{parsed_request.path}", API_ENDPOINT)
        self.assertEqual(
            parse_qs(parsed_request.query),
            {
                "url": ["https://www.instagram.com/p/ABC/"],
                "fields": ["html"],
            },
        )
        self.assertEqual(timeout, 15)
        self.assertEqual(request.method, "GET")

    @patch("embed_preview.client._open_api_request")
    def test_reports_rate_limit(self, open_request):
        open_request.side_effect = HTTPError(
            API_ENDPOINT, 429, "Too Many Requests", {}, io.BytesIO(b"{}")
        )
        with self.assertRaisesRegex(PreviewError, "rate limit"):
            fetch_embed_html("https://www.instagram.com/p/ABC/")

    @patch("embed_preview.client._open_api_request")
    def test_reports_rejected_or_unavailable_embed(self, open_request):
        open_request.side_effect = HTTPError(
            API_ENDPOINT, 400, "Bad Request", {}, io.BytesIO(b"{}")
        )
        with self.assertRaisesRegex(PreviewError, "rejected.*unavailable"):
            fetch_embed_html("https://www.instagram.com/p/ABC/")

    @patch("embed_preview.client._open_api_request")
    def test_reports_api_error_payload(self, open_request):
        open_request.return_value = FakeResponse(
            b'{"error":{"message":"Unsupported post","code":100}}'
        )
        with self.assertRaisesRegex(PreviewError, "rejected.*unavailable"):
            fetch_embed_html("https://www.instagram.com/p/ABC/")

    @patch("embed_preview.client._open_api_request")
    def test_reports_rate_limit_error_payload(self, open_request):
        open_request.return_value = FakeResponse(b'{"error":{"code":4}}')
        with self.assertRaisesRegex(PreviewError, "rate limit"):
            fetch_embed_html("https://www.instagram.com/p/ABC/")

    @patch("embed_preview.client._open_api_request")
    def test_reports_timeout(self, open_request):
        open_request.side_effect = URLError(socket.timeout())
        with self.assertRaisesRegex(PreviewError, "timed out"):
            fetch_embed_html("https://www.instagram.com/p/ABC/")


if __name__ == "__main__":
    unittest.main()
