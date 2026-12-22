
import httpx

from app.ingestion.connectors.errors import ExternalAPIError

COMTRADE_API = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"


def get_trade_data(reporter_code=156, period=2024):
    """
    Fetch public international trade statistics.
    Default reporter: China (156).
    """

    params = {
        "reporterCode": reporter_code,
        "period": period,
        "flowCode": "M",
        "cmdCode": "854231",
        "partnerCode": "0",
        "partner2Code": "0",
        "motCode": "0",
        "breakdownMode": "classic",
        "includeDesc": "true"
    }

    try:
        response = httpx.get(
            COMTRADE_API,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        try:
            data = response.json()
        except ValueError as error:
            raise ExternalAPIError(
                "UN Comtrade API returned invalid JSON"
            ) from error

        return data.get("data", [])

    except httpx.HTTPError as error:
        raise ExternalAPIError(
            f"UN Comtrade API request failed: {error}"
        ) from error


if __name__ == "__main__":
    records = get_trade_data()

    print("Trade records retrieved:", len(records))

    for record in records[:5]:
        print(record)
