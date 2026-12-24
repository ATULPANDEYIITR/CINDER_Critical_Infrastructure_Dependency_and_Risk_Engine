# CINDER — Critical Infrastructure Dependency and Risk Engine

CINDER is a defensive decision-support prototype for understanding how essential services depend on one another. It combines an explicit dependency graph, confidence-weighted risk observations and bounded cascade propagation in a responsive analytical dashboard.

> **Data and safety boundary:** the bundled topology and observations are synthetic. CINDER does not connect to operational technology, control systems, sensors, real facilities or production datasets. Scores are deterministic model estimates, not incident probabilities or operational instructions.

## Capabilities

- Validated inventory of assets and directed dependency relationships.
- Asset risk estimates based on criticality, exposure, likelihood, impact, confidence and mitigation status.
- Bounded provider-to-dependent risk propagation and non-mutating disruption scenarios.
- Circular dependency warnings and downstream blast-radius estimates.
- Responsive dashboard with topology, priority signals, searchable risk register, asset details, scenario lab and JSON export.
- FastAPI service, OpenAPI documentation, automated tests and baseline browser security headers.

## Quick start

Requires Python 3.11 or later.

1. Create a virtual environment: **python -m venv .venv**
2. Activate it. Windows PowerShell: **.venv\\Scripts\\Activate.ps1**. macOS/Linux: **source .venv/bin/activate**
3. Install development dependencies: **python -m pip install -r requirements-dev.txt**
4. Start the application: **python main.py**
5. Open **http://127.0.0.1:8000**. API docs are available at **/api/docs**.

## Configuration

The process reads the following environment variables. Copy .env.example as a reference; the application does not parse .env files automatically.

| Variable | Default | Purpose |
| --- | --- | --- |
| CINDER_HOST | 127.0.0.1 | Uvicorn bind address |
| CINDER_PORT | 8000 | HTTP port |
| LOG_LEVEL | info | Uvicorn log level |

Keep development bound to loopback. Bind to 0.0.0.0 only inside a container or behind approved network ingress.

## API reference

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | /api/health | Liveness response and version |
| GET | /api/v1/overview | Summary metrics |
| GET | /api/v1/analysis | Ranked risk analysis, edges and warnings |
| GET | /api/v1/analysis/{asset_id} | Asset profile and direct relationships |
| GET | /api/v1/assets | Analysed asset inventory |
| GET | /api/v1/dependencies | Directed dependency list |
| GET | /api/v1/snapshot | Validated input snapshot |
| POST | /api/v1/scenarios/disruptions | Run a disruption scenario |

Example scenario payload: asset_id = grid-control-west, severity = 85, note = Synthetic provider outage. Severity is constrained to 0–100. Unknown assets return HTTP 404; invalid payloads return HTTP 422.

## Model interpretation

A dependency is directed: **source requires target**. A disruption at the target can therefore affect the source. Edge strength is a modelling assumption from 0 to 1, not a measured failure probability.

The engine creates a local risk estimate from the asset's criticality baseline and confidence/status-weighted signals. It then propagates a damped share of provider risk to dependent assets until convergence or an iteration ceiling is reached. Scores are capped at 100. The resilience index is the complement of the criticality-weighted overall risk score.

Read docs/ARCHITECTURE.md for the model details and limitations.

## Development and tests

Install requirements-dev.txt, then run:

- **ruff check .**
- **python -m compileall -q main.py src tests**
- **pytest -q**
- **node --check web/assets/app.js**

GitHub Actions runs Python checks on versions 3.11, 3.12 and 3.13.

## Container

Run **docker compose up --build** from the repository root. The dashboard is published on 127.0.0.1:8000. The container runs non-root, drops Linux capabilities, uses a read-only root filesystem and includes a health check. See docs/DEPLOYMENT.md.

## Architecture

- src/cinder/models.py: strict Pydantic models and referential-integrity checks.
- src/cinder/engine.py: scoring, cascade propagation, cycle detection and scenarios.
- src/cinder/demo.py: synthetic demonstration dataset.
- src/cinder/api.py: FastAPI endpoints and dashboard hosting.
- web/: responsive dashboard and interactive dependency graph.
- tests/: engine and API contract tests.

## Troubleshooting

- Port conflict: set CINDER_PORT to another available port.
- Dashboard service unavailable: confirm the API process is running and the browser uses the same host and port.
- Missing dependencies: activate the virtual environment and reinstall requirements-dev.txt.
- Docker health check failure: inspect **docker compose logs cinder**.

## Production-readiness boundary

This repository provides a tested application foundation and container/CI configuration, but it is not an approved production deployment. Before using real infrastructure data, implement and review identity and role-based access, tenant/data isolation, durable storage, an authenticated ingestion adapter, audit trails, monitoring, backup/recovery and threat modelling. Validate model assumptions with domain owners and perform independent security testing in an authorised environment. Do not expose this prototype to the public internet or use synthetic outputs as an operational decision by themselves.

See docs/SECURITY.md, docs/DEPLOYMENT.md and PLAN.md for the remaining production gates.
