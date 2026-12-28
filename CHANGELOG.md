# Changelog

## [Unreleased]

### Added
- Topology and observation-quality diagnostics, including weakly connected components, isolated assets, signal coverage, low-confidence observations, weak edges and provider concentration.
- SHA-256 snapshot fingerprints and reproducibility manifests.
- Spreadsheet-safe CSV risk-register export for demo and validated custom snapshots.
- Dashboard quality panel and CSV download control for the active snapshot.
- Request-body size enforcement, request correlation IDs, readiness checks and process-local request metrics.

### Security
- Enforce a configurable default 1 MiB limit for mutating API request bodies.
- Neutralise formula-like values in exported CSV text fields.
- Include correlation IDs and structured request metadata in application logs.\n\n### DevOps\n- Add CI validation for Compose configuration, hardened image build and readiness endpoint smoke testing.

## [1.1.0] - 2026-12-24

### Added
- Simultaneous disruption scenarios for up to 20 distinct assets.
- Stateless analysis of caller-supplied, schema-validated snapshots.
- Strongest-path downstream blast-radius explanations and dominant dependency risk attribution.
- Dashboard import of snapshot JSON and combined disruption selection.
- Model card and data dictionary documenting assumptions, schemas, validation and intended-use boundaries.

### Fixed
- Corrected propagation direction so target/provider disruption affects its dependent source assets.
- Configured pytest to resolve the project root during CI collection.

## [1.0.0] - 2026-12-24

### Added
- Strict infrastructure asset, dependency, risk signal and scenario schemas.
- Confidence-weighted risk scoring and bounded dependency cascade analysis.
- Circular dependency warnings, downstream reachability and concentration heuristics.
- Non-mutating disruption scenario simulation.
- FastAPI service and OpenAPI documentation.
- Responsive dashboard with dependency topology, risk register, signal panel, asset profile, scenario lab and JSON export.
- Unit/API tests, Python and JavaScript CI checks, Dependabot and Docker Compose configuration.
- Architecture, security, deployment, delivery-plan and progress documentation.

### Security
- Same-origin static application, content security policy and baseline browser security headers.
- Non-root container, dropped Linux capabilities and read-only root filesystem in the Compose profile.
- Synthetic-only sample data; no credentials or live infrastructure integrations added.
