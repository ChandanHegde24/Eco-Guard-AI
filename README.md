# Eco-Guard-AI

Eco-Guard-AI is a local environmental change analysis application. It uses Google Earth Engine to retrieve Sentinel-2 imagery for a location and two dates, compares NDVI and NDWI, calculates a composite risk assessment, and displays results in a Streamlit dashboard. Analysis runs are stored in SQLite by default.

## Features

- Compare satellite imagery at a latitude and longitude across two dates.
- Calculate NDVI and NDWI changes using Sentinel-2 imagery.
- Return a composite risk level and recommended action.
- Display before-and-after image thumbnails and recent analysis runs.
- Optionally send configured email or webhook alerts when risk thresholds are met.
- Run the FastAPI backend and Streamlit dashboard locally or with Docker Compose.

This project analyzes satellite imagery on request. It does not ingest live sensor streams, forecast environmental trends, or provide dedicated air-quality, wildlife, or industrial-emissions monitoring. The Siamese CNN module is a placeholder and is not used by the analysis endpoint.

## Requirements

- Python 3.11 or later
- A Google Earth Engine account and a Google Cloud project enabled for Earth Engine
- Git (for cloning the repository)
- Docker Compose, if using the container setup

## Local Setup

From the repository root, create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install packages and create the environment file:

```bash
pip install -r requirements.txt
```

```bash
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp` if needed.

Authenticate Earth Engine on the machine running the backend:

```bash
earthengine authenticate
```

For unattended or containerized deployments, set `GOOGLE_APPLICATION_CREDENTIALS`
to the absolute path of a Google Cloud service-account JSON key. The service account
must have Earth Engine access and the project must be explicitly enabled.

Set `EE_PROJECT_ID` in `.env` to your Earth Engine-enabled Google Cloud project ID. The repository's default is `eco-guard-ai-489900`; replace it if you do not have access to that project.

Start the backend from the repository root:

```bash
python -m uvicorn main:app --app-dir backend --reload
```

In a second terminal, from the repository root, start the dashboard:

```bash
streamlit run frontend/dashboard.py
```

Open the dashboard at <http://localhost:8501>. The API is at <http://localhost:8000>, with interactive API documentation at <http://localhost:8000/docs>.

## Docker Compose

Build and start both services:

```bash
docker compose up --build
```

The dashboard is available at <http://localhost:8501> and the API at <http://localhost:8000>. The Compose configuration persists its SQLite database in a named volume. Earth Engine authentication is performed inside the backend container, so configure valid Earth Engine credentials and the project ID for that container before requesting satellite analysis. Local CLI authentication on the host is not automatically shared with the container.

Stop the services with `docker compose down`. The named database volume is retained unless explicitly removed.

## API

- `GET /`: service status and links to API docs.
- `GET /health`: liveness check.
- `GET /ready`: database readiness and Earth Engine authentication status.
- `POST /api/v1/analyze-region`: analyze a location and date range.
- `GET /api/v1/analysis/recent?limit=20`: list recent saved analyses; limit is clamped to 1 through 100.

Example analysis request:

```json
{
  "latitude": 14.5,
  "longitude": 75.5,
  "time_t1": "2025-01-01",
  "time_t2": "2025-06-01"
}
```

Dates use `YYYY-MM-DD`; the second date must not precede the first. The endpoint returns risk assessment, NDVI/NDWI changes, and image thumbnails. See [the API reference](docs/API.md) for details.

## Configuration

Copy `.env.example` to `.env` and adjust settings as needed. Common settings include:

- `EE_PROJECT_ID`: Google Cloud project used by Earth Engine.
- `DATABASE_URL`: SQLAlchemy database URL; defaults to a local SQLite database.
- `BACKEND_CORS_ORIGINS`: comma-separated allowed origins.
- `ANALYSIS_CACHE_TTL_SECONDS` and `ANALYSIS_CACHE_MAX_ITEMS`: in-memory analysis cache limits.
- `ALERT_EMAIL_TO`, `ALERT_WEBHOOK_URL`, and `SMTP_*`: optional alert delivery settings.

Keep credentials in environment variables or a local `.env` file, and do not commit secrets.

## Project Layout

```text
backend/
  core/                 Configuration, logging, alerting, and risk scoring
  data_layer/           Earth Engine client, database, and repository
  data_layer/ai_layer/  NDVI/NDWI analysis and placeholder CNN module
  tests/                Backend tests
  main.py               FastAPI application
frontend/
  dashboard.py          Streamlit dashboard
docs/                   Installation, API, user, and developer guides
docker-compose.yml      Local multi-service setup
requirements.txt        Python dependencies
```

## Documentation

- [Installation guide](docs/INSTALLATION.md)
- [User guide](docs/USER_GUIDE.md)
- [API reference](docs/API.md)
- [Developer guide](docs/DEVELOPER.md)
- [Contributing](CONTRIBUTING.md)

## Known Limitations

- Satellite analysis requires valid Earth Engine authentication, network access, and available imagery for both dates.
- Risk scores are heuristic assessments derived from NDVI and NDWI changes; they are not a substitute for field measurements or expert review.
- The dashboard's map marker is illustrative and does not show a computed spatial risk heatmap.
- The CNN module is a placeholder, not a trained or integrated detection model.
- No `LICENSE` file is currently included in the repository.
- The CNN module remains a placeholder and is not a trained environmental model.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and code guidelines. Issues and pull requests are welcome.
