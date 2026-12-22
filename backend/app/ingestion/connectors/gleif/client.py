
import httpx

from app.ingestion.connectors.errors import ExternalAPIError

GLEIF_API = "https://api.gleif.org/api/v1"


def search_company(company_name: str):
    """
    Search GLEIF for a legal entity by name.
    Returns public legal-entity information.
    """

    url = f"{GLEIF_API}/lei-records"

    params = {
        "filter[entity.legalName]": company_name,
        "page[size]": 10
    }

    try:
        response = httpx.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()
        try:
            data = response.json()
        except ValueError as error:
            raise ExternalAPIError("GLEIF API returned invalid JSON") from error

        results = []

        for item in data.get("data", []):
            attributes = item.get("attributes", {})
            entity = attributes.get("entity", {})
            legal_name = entity.get("legalName", {})

            results.append({
                "lei": item.get("id"),
                "legal_name": legal_name.get("name"),
                "country_code": entity.get("legalAddress", {}).get("country")
            })

        return results

    except httpx.HTTPError as error:
        raise ExternalAPIError(f"GLEIF API request failed: {error}") from error


if __name__ == "__main__":
    results = search_company("Microsoft Corporation")

    for company in results:
        print(company)
