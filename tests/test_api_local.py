"""Regression tests for local-endpoint proxy bypass and status handling."""

import pytest

from clash_controller.api import ClashAPI, interpret_api_result


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8963",
        "http://127.0.0.2:8963",
        "http://[::1]:8963",
        "http://localhost:8963",
        "http://192.168.1.122:8963",
        "http://10.0.0.5:8963",
        "http://172.16.0.1:8963",
        "http://169.254.1.1:8963",
        "http://[fe80::1]:8963",
        "http://[fc00::1]:8963",
        "http://nas.local:8963",
        "http://host.home.arpa:8963",
        "http+unix://%2Ftmp%2Fmihomo.sock",
    ],
)
def test_local_endpoints_bypass_env_proxy(url):
    api = ClashAPI(url, secret="secret")
    assert api._is_local() is True
    assert api.session.trust_env is False


@pytest.mark.parametrize(
    "url",
    [
        "https://mi.jiahui.cafe",
        "http://1.1.1.1:8963",
        "http://8.8.8.8:8963",
        "http://localhost.example.com:8963",
    ],
)
def test_remote_endpoints_keep_env_proxy(url):
    api = ClashAPI(url, secret="secret")
    assert api._is_local() is False
    assert api.session.trust_env is True


class FakeResponse:
    status_code = 502
    content = b""
    headers = {}


def test_empty_502_is_not_reported_as_success(monkeypatch):
    api = ClashAPI("http://127.0.0.1:8963", secret="secret")
    monkeypatch.setattr(api.session, "request", lambda *a, **k: FakeResponse())

    result, error = api._request("GET", "/version")
    assert error is None
    assert result == {"status": "error", "status_code": 502}

    message, severity = interpret_api_result("切换模式", result, error)
    assert severity == "err"
    assert "502" in message


@pytest.mark.parametrize("code", [200, 201, 202, 204])
def test_success_codes_are_ok(code):
    message, severity = interpret_api_result(
        "切换模式", {"status": "success", "status_code": code}, None
    )
    assert severity == "ok"
    assert "成功" in message
