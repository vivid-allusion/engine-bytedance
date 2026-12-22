import ssl
import sys
import types
from unittest import mock

from engine_bytedance import transport


class _Response:
    def __init__(self, body):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


def _client(monkeypatch):
    fake = types.ModuleType("certifi")
    fake.where = lambda: "ca.pem"
    monkeypatch.setitem(sys.modules, "certifi", fake)
    with mock.patch.object(ssl, "create_default_context", return_value="ctx") as made:
        client = transport.Client("k")
    made.assert_called_once_with(cafile="ca.pem")
    return client


def test_download_passes_certifi_context(monkeypatch):
    client = _client(monkeypatch)
    with mock.patch.object(transport.urllib.request, "urlopen", return_value=_Response(b"x")) as urlopen:
        assert client.download("https://example.test/a.mp4") == b"x"
    assert urlopen.call_args.kwargs["context"] == "ctx"


def test_json_request_passes_certifi_context(monkeypatch):
    client = _client(monkeypatch)
    with mock.patch.object(transport.urllib.request, "urlopen", return_value=_Response(b"{}")) as urlopen:
        client.request_json("GET", "x")
    assert urlopen.call_args.kwargs["context"] == "ctx"
