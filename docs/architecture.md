# LINKWISE Architecture

## 1. Overview

LINKWISE is a locally runnable supply-chain intelligence prototype. Its
browser dashboard is a static HTML, CSS, and JavaScript application. A FastAPI
backend provides read endpoints backed by SQLAlchemy and a local SQLite
database. Separate ingestion pipelines load Open Supply Hub facility records,
GLEIF company identity information, and UN Comtrade trade statistics.

The dashboard combines those sourced records with simulated shipment, route,
supplier-relationship, and scenario content. The simulated content is not
stored in SQLite as verified operational data, and the application does not
infer direct supplier links from facility locations or aggregate trade flows.
LINKWISE is not deployed; the architecture described here is for local
development and demonstration.

## 2. Architecture Mindmap

```mermaid
mindmap
  root((LINKWISE))
    Frontend
      Browser dashboard
      HTML CSS JavaScript
      Tailwind CSS
      Dashboard modules
        Overview and Living Network
        Shipment Tracking and ETA
        Multi-Tier Risk
        Disruption Simulator
        Alternative Suppliers and Alerts
      Interactive network visualization
        Demo nodes and links
        Sourced facilities shown separately
      Shipment and ETA demo interfaces
      Maps
        Leaflet and MapLibre
        OpenFreeMap styles and tiles
    Backend
      Python 3.11
      FastAPI
      API routes
        Facilities API
        Trade API
        Risk API
        Root and health endpoints
      SQLAlchemy
      SQLite access
      Risk engine
        Aggregate trade value indicator
        Unknown when trade value is missing
    Data Sources
      Open Supply Hub
        Sourced facility records
        Local CSV input
      GLEIF
        Public legal entity information
        Company identity enrichment
      UN Comtrade
        Aggregate international trade statistics
        Country and product level data
    Data Ingestion
      Facility importer
      Company enrichment pipeline
      Trade importer
      External API connectors
        GLEIF connector
        Comtrade connector
      Input checks and normalization
      Duplicate handling
      Explicit API error handling
    Database
      Local SQLite
      facilities table
      companies table
      trade_flows table
    Intelligence Layer
      Facility information
      Company identity enrichment
      Aggregate trade indicators
      Preliminary risk indicators
      Evidence and provenance labels
    Data Classification
      Sourced facility records
        Not necessarily verified manufacturers
      Public legal entity information
        Identity enrichment is not a supplier link
      Aggregate trade statistics
        Do not prove direct relationships
      Derived preliminary indicators
        Not a complete risk score
      Simulated shipment and ETA data
      Demo supplier relationships and scenarios
      No verified company supplier graph
    Testing
      pytest
      Risk engine tests
      Trade importer tests
      External connector tests
```

The mindmap summarizes components, not deployment tiers. The system currently
runs locally and has no production deployment or authentication layer.

## 3. Data Flow

```mermaid
flowchart LR
  subgraph Inputs["External sources and local inputs"]
    OSH["Open Supply Hub CSV"]
    GLEIF["GLEIF API"]
    COMTRADE["UN Comtrade API"]
  end

  subgraph Ingestion["Connectors and ingestion pipelines"]
    FACILITY_IMPORT["Facility importer"]
    GLEIF_CONNECTOR["GLEIF connector"]
    COMPANY_IMPORT["Company enrichment pipeline"]
    TRADE_CONNECTOR["Comtrade connector"]
    TRADE_IMPORT["Trade importer"]
  end

  subgraph Checks["Implemented checks"]
    FACILITY_CHECK["Skip missing or existing facility IDs"]
    COMPANY_CHECK["Normalize names and select exact matches"]
    TRADE_CHECK["Validate trade keys and skip duplicates"]
  end

  DB[(SQLite tables)]

  subgraph Backend["FastAPI and intelligence logic"]
    FAC_API["Facilities API"]
    TRADE_API["Trade API"]
    RISK_ENGINE["Preliminary risk engine"]
    RISK_API["Risk API"]
    HEALTH_API["Root and health endpoints"]
  end

  subgraph UIResources["External frontend resources"]
    CDN["Libraries, styles, and fonts"]
    MAPS["OpenFreeMap styles and tiles"]
  end

  BROWSER["Browser dashboard"]
  DEMO["Static simulated dashboard content"]

  OSH --> FACILITY_IMPORT --> FACILITY_CHECK --> DB
  GLEIF --> GLEIF_CONNECTOR --> COMPANY_IMPORT --> COMPANY_CHECK --> DB
  COMTRADE --> TRADE_CONNECTOR --> TRADE_IMPORT --> TRADE_CHECK --> DB

  DB --> FAC_API
  DB --> TRADE_API
  DB --> RISK_ENGINE --> RISK_API
  FAC_API --> BROWSER
  RISK_API --> BROWSER
  CDN --> BROWSER
  MAPS --> BROWSER
  DEMO -.->|separate from database-backed records| BROWSER
```

Solid arrows show sourced data or database-backed API paths. The dotted arrow
shows simulated dashboard content that is separate from the SQLite record
flow. The browser currently fetches facility records and risk indicators;
`GET /api/trade/` is available as an API endpoint but is not directly fetched
by the dashboard. Not all dashboard content comes from the database.

The checks shown are limited to what the current importers implement:

- The facility importer skips records without an Open Supply Hub ID and skips
  IDs already in the database.
- Company enrichment normalizes names for comparison and stores a match only
  when it finds one exact legal-name match.
- The trade importer validates its composite key and skips duplicate keys in
  the fetched batch or records already present.
- GLEIF and Comtrade request failures and invalid JSON raise a contextual
  connector error instead of being returned as successful empty results.

## 4. Technology Stack

- **Frontend:** HTML, CSS, and JavaScript in `frontend/code.html`.
- **Styling:** Tailwind CSS loaded from a CDN.
- **Network map:** Leaflet and MapLibre, with map styles and tiles from
  OpenFreeMap.
- **Backend:** Python 3.11 and FastAPI.
- **Persistence:** SQLAlchemy ORM with a local SQLite database at
  `backend/data/linkwise.db`.
- **Data handling:** pandas is used by the facility CSV importer; HTTPX is
  used by external API connectors.
- **Tests:** pytest.

The frontend also loads libraries, styles, and fonts from external CDNs. Local
frontend and backend processes therefore do not make those resources available
offline.

## 5. Current Architecture Limitations

- SQLite is used for local development. Starting Uvicorn does not automatically
  create tables; the ingestion pipelines create the tables they require.
- The facility importer requires a local Open Supply Hub CSV at
  `backend/data/raw/opensupplyhub/facilities.csv`.
- Current UN Comtrade coverage contains one aggregate trade record.
- Aggregate trade flows do not establish direct supplier relationships.
- Open Supply Hub facility records are sourced records and are not necessarily
  verified manufacturers or active suppliers.
- GLEIF enrichment provides legal-entity identity information; it does not
  verify commercial relationships.
- Several dashboard features, including shipment tracking, routes, ETAs,
  supplier relationships, alerts, and disruption scenarios, use simulated
  data.
- The risk engine provides a preliminary aggregate-trade-value indicator, not
  a complete supply-chain risk score.
- The local database and source CSV are not guaranteed to be present in a
  fresh checkout.
- No production deployment or authentication is currently implemented.

## 6. Future Architectural Improvements

Possible future work, subject to project requirements and data availability:

- Add broader and regularly refreshed trade and facility data, with visible
  source dates and provenance.
- Integrate permissioned or otherwise verified company-to-company relationship
  data before presenting supplier links as factual.
- Connect shipment and ETA views to trusted operational feeds if available.
- Evaluate risk methods using suitable evidence instead of relying only on
  aggregate trade values.
- Add authentication, deployment configuration, monitoring, and operational
  safeguards before considering production use.
- Extend tests for API behavior, import recovery, and data-quality edge cases.

These are potential improvements, not existing system capabilities.