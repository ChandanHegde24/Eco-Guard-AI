# API Reference

## Health Endpoints

- `GET /health`: Service liveness.
- `GET /ready`: Readiness with dependency checks.

## Analysis Endpoints

- `POST /api/v1/analyze-region`
  - Request body:
    - `latitude` (float)
    - `longitude` (float)
    - `time_t1` (date string, YYYY-MM-DD)
    - `time_t2` (date string, YYYY-MM-DD)
  - Returns composite risk analysis, index breakdown, thumbnails, and the actual
    imagery date windows, scene counts, and cloud-cover limits used.

- `GET /api/v1/analysis/recent?limit=20`
  - Returns recent analysis runs, newest first.
  - Limit is clamped to range 1..100.

- `GET /api/v1/analysis/{analysis_id}`
  - Returns one saved analysis run.
  - Returns `404` when the analysis ID does not exist.
