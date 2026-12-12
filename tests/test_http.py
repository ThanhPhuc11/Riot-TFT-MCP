"""HTTP client tests. No live Riot call."""

import io
import unittest
import urllib.error
from email.message import EmailMessage
from unittest import mock

from riot_tft_mcp import riot


def _ok(raw: bytes):
    class Response:
        def __init__(self):
            self._raw = io.BytesIO(raw)

        def read(self, *args):
            return self._raw.read(*args)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    return Response()


def _http_error(url: str, code: int, body: bytes, retry_after: str | None = None):
    headers = EmailMessage()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError(url, code, "error", headers, io.BytesIO(body))


class HttpClientTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict("os.environ", {"RIOT_API_KEY": "RGAPI-test"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_status_request_carries_user_agent_and_key(self):
        seen = {}

        def fake(request, timeout=20):
            seen["request"] = request
            return _ok(b'{"id":"NA1","name":"North America"}')

        with mock.patch("riot_tft_mcp.riot.urllib.request.urlopen", fake):
            payload = riot.platform_status("na1")

        request = seen["request"]
        self.assertEqual(payload["id"], "NA1")
        self.assertEqual(
            request.full_url,
            "https://na1.api.riotgames.com/tft/status/v1/platform-data",
        )
        self.assertIn("riot-tft-mcp", request.get_header("User-agent"))
        self.assertEqual(request.get_header("X-riot-token"), "RGAPI-test")

    def test_data_dragon_request_has_no_key(self):
        seen = {}

        def fake(request, timeout=20):
            seen["request"] = request
            return _ok(b"{}")

        with mock.patch("riot_tft_mcp.riot.urllib.request.urlopen", fake):
            riot._public_get("https://example.test/dragon")

        request = seen["request"]
        self.assertIn("riot-tft-mcp", request.get_header("User-agent"))
        self.assertIsNone(request.get_header("X-riot-token"))

    def test_account_for_na_uses_americas(self):
        with mock.patch.object(riot, "_get", return_value={"puuid": "p"}) as get:
            riot.account_by_riot_id("superp0m", "NA1", "na1")
        url = get.call_args.args[0]
        self.assertEqual(
            url,
            "https://americas.api.riotgames.com/riot/account/v1/accounts/by-riot-id/superp0m/NA1",
        )

    def test_missing_key(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(riot.RiotError) as caught:
                riot.api_key()
        self.assertIn("RIOT_API_KEY", str(caught.exception))

    def test_404_becomes_not_found(self):
        def fake(request, timeout=20):
            raise _http_error(request.full_url, 404, b"missing")

        with mock.patch("riot_tft_mcp.riot.urllib.request.urlopen", fake):
            with self.assertRaises(riot.RiotError) as caught:
                riot.platform_status("na1")
        self.assertEqual(caught.exception.status, 404)

    def test_429_retries_once(self):
        calls = {"n": 0}

        def fake(request, timeout=20):
            calls["n"] += 1
            if calls["n"] == 1:
                raise _http_error(request.full_url, 429, b"slow", retry_after="0")
            return _ok(b'{"id":"NA1"}')

        with mock.patch("riot_tft_mcp.riot.urllib.request.urlopen", fake):
            with mock.patch("riot_tft_mcp.riot.time.sleep") as sleep:
                payload = riot.platform_status("na1")
        self.assertEqual(payload["id"], "NA1")
        self.assertEqual(calls["n"], 2)
        sleep.assert_called_once_with(0.0)


if __name__ == "__main__":
    unittest.main()
