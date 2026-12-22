# LINKWISE — Supply Chain Intelligence Platform

LINKWISE is an industry-independent supply-chain intelligence prototype. It is
designed to help manufacturers explore supply-chain facilities, understand
aggregate trade dependencies, and investigate potential areas of exposure.
Electronics is the initial target industry.

## 1. Project Overview

LINKWISE combines a browser-based dashboard, a FastAPI backend, and a local
SQLite database. The dashboard presents facility records and trade indicators
alongside clearly identified illustrative network and shipment scenarios.

The project is a working prototype, not a production service or a complete
representation of global supply chains.

## 2. Problem Statement

Manufacturers can have limited visibility into facilities and trade patterns
that may affect their supply chains. Data is spread across different sources,
and aggregate trade statistics do not show which companies have direct
commercial relationships.

LINKWISE explores how public facility and trade data can help users investigate
potential dependencies while making the limits of that data visible.

## 3. Proposed Solution

LINKWISE provides a dashboard for viewing sourced facility records, exploring
aggregate trade indicators, and reviewing illustrative scenarios. Its backend
serves facility, trade, and preliminary risk-indicator APIs from a local
database.

The platform keeps sourced records separate from simulated content. It does
not infer or verify direct supplier relationships from aggregate trade data.

## 4. How LINKWISE Works

1. A local Open Supply Hub CSV can be imported into SQLite as facility records.
2. The GLEIF connector can search company names and enrich matching company
   identities.
3. The UN Comtrade connector can retrieve aggregate trade statistics.
4. FastAPI exposes facility, trade, and risk-indicator endpoints.
5. The HTML dashboard calls the backend and displays API data alongside
   clearly labelled demo content.

The API reads the local database. Data availability depends on the local
database and the imports that have been run.

## 5. System Architecture

```text
Browser dashboard (HTML, CSS, JavaScript)
                 |
                 | HTTP / JSON
                 v
       FastAPI application
                 |
             SQLAlchemy
                 |
                 v
       Local SQLite database
          ^           ^
          |           |
   CSV / API imports  External data sources
```

For local development, the backend allows browser requests from
`http://127.0.0.1:5500` and `http://localhost:5500`.

The frontend loads Tailwind CSS, Leaflet, MapLibre, and Google Fonts from
external CDN services. The ETA map uses OpenFreeMap styles and tiles. Internet
access is required for these external resources; without it, the dashboard may
not load all styles, fonts, map libraries, or map tiles.

## 6. Technology Stack

- **Frontend:** HTML, CSS, JavaScript, Tailwind CSS, and Leaflet.
- **Backend:** Python 3.11, FastAPI, and SQLAlchemy.
- **Database:** SQLite.
- **Testing:** pytest.
- **Data sources:** Open Supply Hub, GLEIF, and UN Comtrade.

## 7. Current Features

- Dashboard views for Overview, Living Network, Shipment Tracking, ETA
  Intelligence, Multi-Tier Risk, Disruption Simulator, Alternative Suppliers,
  and Alerts Centre.
- An interactive network view with sourced facility records and separate
  illustrative demo nodes and relationships.
- A Leaflet map in ETA Intelligence.
- API endpoints for facilities, trade flows, and preliminary aggregate-trade
  indicators.
- Local import pipelines for facility, company-identity, and trade data.

Several dashboard modules use simulated or demo data. Shipment locations and
milestones, routes, ETAs, supplier relationships, alerts, disruptions, and
alternative suppliers are not verified live operational data unless explicitly
returned by a named source API. Demo relationships do not establish actual
supplier links.

## 8. Data Sources

### Open Supply Hub

The facility importer reads a local CSV at
`backend/data/raw/opensupplyhub/facilities.csv`. These are records sourced from
Open Supply Hub. A facility record is not necessarily a verified manufacturer,
active supplier, or confirmed company relationship.

The CSV and SQLite database are local files and may not be present in a fresh
checkout. Obtain the source dataset through the appropriate data provider and
place it at the expected path before running the facility import.

### GLEIF

The GLEIF connector searches legal-entity records to enrich company identity.
This is identity enrichment; it does not prove that a company supplies a
particular facility or manufacturer. Company enrichment is performed by a
pipeline; there is currently no dedicated company API endpoint.

### UN Comtrade

UN Comtrade supplies aggregate trade statistics. The current local trade data
is limited to one aggregate trade record. Aggregate trade flows describe
country/product-level activity and do not prove direct company-to-company
supplier relationships.

## 9. Backend API Endpoints

| Method and path | Description | Response contents |
|---|---|---|
| `GET /` | Basic API status. | `message` and `status` |
| `GET /health` | Basic health response; it does not check database readiness. | `status` |
| `GET /api/facilities/` | Returns facility records. Supports `skip` and `limit` query parameters; the limit is capped at 500. | `total_returned` and `facilities` |
| `GET /api/trade/` | Returns trade-flow records. Supports `skip` and `limit` query parameters; the limit is capped at 500. | `total_returned` and `trade_flows` |
| `GET /api/risk/trade-dependencies` | Returns preliminary indicators derived from aggregate trade value. | `total_insights` and `insights` |

Interactive API documentation is available at `/docs`; the OpenAPI definition
is available at `/openapi.json`.

The risk indicator is preliminary and based on aggregate trade value. It is not
a complete supply-chain risk score, a verified supplier relationship, or a
prediction of disruption.

## 10. Project Structure

Representative project structure:

```text
LINKWISE/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── engine/
│   │   ├── ingestion/
│   │   │   ├── connectors/
│   │   │   │   ├── comtrade/
│   │   │   │   ├── gleif/
│   │   │   │   └── opensupplyhub/
│   │   │   └── pipelines/
│   │   ├── models/
│   │   ├── normalization/
│   │   ├── schemas/
│   │   └── services/
│   ├── data/
│   │   ├── development/
│   │   ├── raw/opensupplyhub/   # Local source data, if obtained
│   │   └── linkwise.db          # Local SQLite database, not committed
│   ├── tests/
│   ├── .env.example
│   ├── main.py
│   └── requirements.txt
├── docs/
├── frontend/
│   ├── code.html
│   └── code copy.html           # Backup
├── old_project_backup/
├── .gitignore
├── structure.py
└── README.md
```

## 11. Installation and Setup

### Requirements

- Windows with PowerShell.
- Python 3.11.
- Git.
- For facility imports, the Open Supply Hub CSV at the path shown above.

From the project root, create a Python 3.11 virtual environment and install
the backend dependencies:

```powershell
Set-Location C:\supply_chain\backend
py -3.11 --version
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

The local database at `backend/data/linkwise.db` is ignored by Git and is not
included as a portable database. Starting Uvicorn does not automatically
create database tables. The facility and trade ingestion pipelines create the
required tables as part of their imports. The facility import requires the
Open Supply Hub CSV at
`backend/data/raw/opensupplyhub/facilities.csv` when run from the backend
directory.

If the database has not been initialized correctly, data endpoints may fail
because tables are missing. If the tables exist but no records have been
imported, endpoints may return empty collections or no useful data.

### Optional local data initialization

Run these commands from `C:\supply_chain\backend`, after installing
dependencies. They write to the local SQLite database. The facility import
requires the Open Supply Hub CSV; the trade and company steps contact external
APIs and require network access.

```powershell
Set-Location C:\supply_chain\backend
.\venv\Scripts\python.exe -m app.ingestion.pipelines.import_facilities
.\venv\Scripts\python.exe -m app.ingestion.pipelines.import_trade
.\venv\Scripts\python.exe -m app.ingestion.pipelines.enrich_companies
```

These are optional data-ingestion operations, not required for installing the
Python dependencies. External API errors are reported by the connector and may
stop the corresponding import.

## 12. Running the Application

Start the backend in one PowerShell terminal:

```powershell
Set-Location C:\supply_chain\backend
.\venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Start the static frontend server in a second PowerShell terminal:

```powershell
Set-Location C:\supply_chain\frontend
py -3.11 -m http.server 5500 --bind 127.0.0.1
```

Open the dashboard at <http://127.0.0.1:5500/code.html>. The backend is
available at <http://127.0.0.1:8000>; its API documentation is at
<http://127.0.0.1:8000/docs>.

To run the backend tests:

```powershell
Set-Location C:\supply_chain\backend
.\venv\Scripts\python.exe -m pytest -q tests
```

`pytest` is included in `requirements.txt`. The test command works with the
documented virtual environment after the requirements installation above has
completed. The current backend test suite has 26 passing tests.

## 13. Current Limitations

- Open Supply Hub facility records are sourced records, not necessarily
  verified manufacturers or active suppliers.
- GLEIF enrichment supports legal-entity identity matching; it does not verify
  commercial relationships.
- Current UN Comtrade data is limited to one aggregate trade record.
- Aggregate trade flows do not identify direct supplier relationships.
- The risk indicator uses aggregate trade value and is not a complete or
  calibrated supply-chain risk score.
- Shipment tracking, routes, ETAs, supplier relationships, alerts, and several
  dashboard scenarios use simulated/demo data rather than live verified
  operational feeds.
- The SQLite database and source CSV are local inputs and are not guaranteed
  to be present in a fresh checkout.
- The current API has no dedicated company endpoint and no authentication or
  production deployment configuration.
- Global supply-chain coverage is incomplete.

## 14. Future Scope

Possible future work includes:

- Expanding trade-data coverage and adding clear data-freshness information.
- Adding verified, permissioned company and supplier relationship data.
- Connecting shipment and ETA views to trusted live operational feeds.
- Developing and validating risk methods beyond aggregate trade-value
  indicators.
- Adding API authentication, deployment configuration, monitoring, and
  operational safeguards before any production use.
- Expanding automated tests for API behavior and data-import edge cases.

These are future directions, not current capabilities.

## 15. Project Status

LINKWISE is an actively developed working prototype. The backend currently has
26 passing tests. It is intended for demonstration and further development; it
is not production-ready and does not provide complete global supply-chain
coverage or verified real-time risk intelligence.