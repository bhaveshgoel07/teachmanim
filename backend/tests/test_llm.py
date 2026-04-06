import io
import json
import socket
import unittest
from urllib import error
from unittest.mock import patch

from services import llm


class _FakeResponse:
    def __init__(self, payload: dict[str, object]):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")


class LLMRetryTests(unittest.TestCase):
    def test_retries_timeout_then_succeeds(self):
        payload = {"choices": [{"message": {"content": "ok"}}]}
        calls = {"count": 0}

        def fake_urlopen(req, timeout):
            del req, timeout
            calls["count"] += 1
            if calls["count"] == 1:
                raise socket.timeout("The read operation timed out")
            return _FakeResponse(payload)

        with (
            patch("services.llm.request.urlopen", side_effect=fake_urlopen),
            patch("services.llm.time.sleep") as sleep_mock,
        ):
            text = llm._post_chat_completion(
                {"model": "test", "messages": []},
                timeout_seconds=120,
                max_retries=2,
                retry_backoff_seconds=0.1,
            )

        self.assertEqual(text, "ok")
        self.assertEqual(calls["count"], 2)
        sleep_mock.assert_called_once_with(0.1)

    def test_raises_after_retryable_timeout_exhausted(self):
        def fake_urlopen(req, timeout):
            del req, timeout
            raise error.URLError(socket.timeout("The read operation timed out"))

        with (
            patch("services.llm.request.urlopen", side_effect=fake_urlopen),
            patch("services.llm.time.sleep"),
        ):
            with self.assertRaises(RuntimeError) as ctx:
                llm._post_chat_completion(
                    {"model": "test", "messages": []},
                    timeout_seconds=120,
                    max_retries=1,
                    retry_backoff_seconds=0.1,
                )

        self.assertIn("timed out", str(ctx.exception).lower())

    def test_retries_http_429_then_succeeds(self):
        payload = {"choices": [{"message": {"content": "ok"}}]}
        calls = {"count": 0}

        def fake_urlopen(req, timeout):
            del req, timeout
            calls["count"] += 1
            if calls["count"] == 1:
                raise error.HTTPError(
                    url="https://example.com",
                    code=429,
                    msg="Too Many Requests",
                    hdrs=None,
                    fp=io.BytesIO(b'{"error":"rate_limited"}'),
                )
            return _FakeResponse(payload)

        with (
            patch("services.llm.request.urlopen", side_effect=fake_urlopen),
            patch("services.llm.time.sleep") as sleep_mock,
        ):
            text = llm._post_chat_completion(
                {"model": "test", "messages": []},
                timeout_seconds=120,
                max_retries=2,
                retry_backoff_seconds=0.1,
            )

        self.assertEqual(text, "ok")
        self.assertEqual(calls["count"], 2)
        sleep_mock.assert_called_once_with(0.1)
