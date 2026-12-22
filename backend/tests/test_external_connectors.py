import httpx
import pytest

from app.ingestion.connectors import errors
from app.ingestion.connectors.comtrade import client as comtrade
from app.ingestion.connectors.gleif import client as gleif


@pytest.mark.parametrize(
    ("client", "call", "url", "payload", "expected"),
    [
        (
            gleif,
            lambda: gleif.search_company("Example Ltd"),
            "https://api.gleif.org/api/v1/lei-records",
            {
                "data": [
                    {
                        "id": "LEI123",
                        "attributes": {
                            "entity": {
                                "legalName": {"name": "Example Ltd"},
                                "legalAddress": {"country": "GB"},
                            }
                        },
                    }
                ]
            },
            [
                {
                    "lei": "LEI123",
                    "legal_name": "Example Ltd",
                    "country_code": "GB",
                }
            ],
        ),
        (
            comtrade,
            lambda: comtrade.get_trade_data(),
            "https://comtradeapi.un.org/public/v1/preview/C/A/HS",
            {"data": [{"reporterCode": 156, "primaryValue": 123}]},
            [{"reporterCode": 156, "primaryValue": 123}],
        ),
    ],
)
def test_connectors_preserve_success_response_format(
    monkeypatch, client, call, url, payload, expected
):
    def fake_get(requested_url, **kwargs):
        assert requested_url == url
        return httpx.Response(
            200,
            json=payload,
            request=httpx.Request("GET", requested_url),
        )

    monkeypatch.setattr(client.httpx, "get", fake_get)

    assert call() == expected


@pytest.mark.parametrize(
    ("client", "call"),
    [
        (gleif, lambda: gleif.search_company("Example Ltd")),
        (comtrade, lambda: comtrade.get_trade_data()),
    ],
)
@pytest.mark.parametrize(
    "payload",
    [
        {"data": []},
        {},
    ],
)
def test_connectors_preserve_successful_empty_response(
    monkeypatch, client, call, payload
):
    monkeypatch.setattr(
        client.httpx,
        "get",
        lambda url, **kwargs: httpx.Response(
            200,
            json=payload,
            request=httpx.Request("GET", url),
        ),
    )

    assert call() == []


@pytest.mark.parametrize(
    ("client", "call", "service_name"),
    [
        (gleif, lambda: gleif.search_company("Example Ltd"), "GLEIF"),
        (comtrade, lambda: comtrade.get_trade_data(), "UN Comtrade"),
    ],
)
@pytest.mark.parametrize(
    "failure",
    [
        httpx.ConnectError("connection refused"),
        httpx.ReadTimeout("request timed out"),
        httpx.HTTPStatusError(
            "503 Service Unavailable",
            request=httpx.Request("GET", "https://example.test"),
            response=httpx.Response(503),
        ),
    ],
)
def test_connectors_raise_clear_error_on_request_failure(
    monkeypatch, client, call, service_name, failure
):
    def fail_get(*args, **kwargs):
        raise failure

    monkeypatch.setattr(client.httpx, "get", fail_get)

    with pytest.raises(errors.ExternalAPIError, match=service_name) as exc_info:
        call()

    assert exc_info.value.__cause__ is failure


@pytest.mark.parametrize(
    ("client", "call", "service_name", "url"),
    [
        (
            gleif,
            lambda: gleif.search_company("Example Ltd"),
            "GLEIF",
            "https://api.gleif.org/api/v1/lei-records",
        ),
        (
            comtrade,
            lambda: comtrade.get_trade_data(),
            "UN Comtrade",
            "https://comtradeapi.un.org/public/v1/preview/C/A/HS",
        ),
    ],
)
def test_connectors_raise_clear_error_for_invalid_json(
    monkeypatch, client, call, service_name, url
):
    monkeypatch.setattr(
        client.httpx,
        "get",
        lambda *args, **kwargs: httpx.Response(
            200,
            content=b"not JSON",
            request=httpx.Request("GET", url),
        ),
    )

    with pytest.raises(errors.ExternalAPIError, match=service_name):
        call()
