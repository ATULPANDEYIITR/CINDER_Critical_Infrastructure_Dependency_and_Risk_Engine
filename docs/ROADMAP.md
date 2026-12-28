# CINDER development roadmap

**Scope:** extend the existing defensive dependency-analysis prototype without adding live OT connectivity, facility discovery or control actions.

**Status key:** Complete on the development branch means code is committed to `feat/cinder-resilience-observability); it is not considered merged or production-approved until reviewed and validated.

## Priority 0 — committed on the development branch

| # | Development opportunity | Outcome | Status |
|---:|---|---|---|
| 1 | Topology-quality diagnostics | Describe connectivity, isolated assets and disconnected components | Complete on branch |
| 2 | Observation coverage | Quantify assets without risk observations | Complete on branch |
| 3 | Confidence screening | Flag observations below the confidence threshold | Complete on branch |
| 4 | Weak dependency screening | Identify declared edges below the strength threshold | Complete on branch |
| 5 | Provider concentration | Surface providers with several downstream dependents | Complete on branch |
| 6 | Snapshot fingerprint | Identify the exact validated input using SHA-256 | Complete on branch |
| 7 | Analysis manifest | Record model/schema versions, counts and solver parameters | Complete on branch |
| 8 | Safe risk-register export | Export CSV while neutralising formula-like text cells | Complete on branch |
| 9 | Request-body limit | Reject oversized mutating requests before JSON parsing | Complete on branch |
| 10 | Request correlation | Validate or generate X-Request-ID values | Complete on branch |
| 11 | Structured HTTP logs | Record request metadata and elapsed time without logging bodies | Complete on branch |
| 12 | Readiness diagnostics | Check snapshot and dashboard assets independently of liveness | Complete on branch |
| 13 | Process metrics | Track status counts and request latency per process | Complete on branch |

## Priority 1 — next analytical and developer-experience milestones

| # | Development opportunity | Expected engineering outcome | Status |
|---:|---|---|---|
| 14 | Dashboard quality panel | Show topology coverage, signal coverage and actionable findings in the browser | Complete on branch |
| 15 | CSV export control in dashboard | Download the active validated snapshot's risk register | Complete on branch |
| 16 | Scenario comparison | Compare two or more non-mutating scenarios against one baseline | Planned |
| 17 | Sensitivity analysis | Vary confidence, edge strength and propagation assumptions within bounded ranges | Planned |
| 18 | Strongly connected components | Explain complete dependency-cycle groups without relying on recursive traversal | Planned |
| 19 | Topology diff | Compare two snapshot fingerprints and identify added/removed/changed assets, edges and signals | Planned |
| 20 | API contract tests | Snapshot OpenAPI schemas and enforce backwards-compatible response contracts | Planned |
| 21 | Performance baseline | Benchmark 500 assets / 5,000 dependencies with documented hardware and repeatable fixtures | Planned |
| 22 | Frontend quality assurance | Add DOM-level, accessibility and browser end-to-end coverage | Planned |

## Priority 2 — governed enterprise foundations

| # | Development opportunity | Prerequisite / control |
|---:|---|---|
| 23 | Enterprise identity | Select identity provider, MFA and account lifecycle policy |
| 24 | Role-based authorisation | Define analyst, reviewer, administrator and read-only roles |
| 25 | Tenant isolation | Define tenant boundaries and cross-tenant access tests |
| 26 | Durable data store | Select PostgreSQL schema, migration process, encryption and retention |
| 27 | Durable audit trail | Define events, actor identity, tamper evidence, retention and export |
| 28 | Governed ingestion adapters | Approve source allow-lists, credentials, provenance and validation rules |
| 29 | Historical snapshots and scenarios | Define versioning, retention, access control and replay semantics |
| 30 | Rate limiting and quotas | Define user/client identity, limits and deployment topology |
| 31 | Central monitoring | Integrate OpenTelemetry/metrics/log pipeline, alert ownership and redaction |
| 32 | Backup and recovery | Define RPO/RTO, encrypted backups and restore exercises |
| 33 | Security automation | Add dependency audit, SBOM, SAST and secret scanning with reviewed policies |
| 34 | Threat model and independent testing | Conduct an authorised assessment before accepting real infrastructure records |
| 35 | Deployment and release automation | Provision TLS ingress, secrets, network boundaries, staged rollout and rollback |

## Acceptance principles

- Keep the source-requires-target edge convention explicit and tested.
- Keep scenario evaluation non-mutating and deterministic for fixed inputs.
- Do not infer that an undeclared edge is a confirmed absence of dependency.
- Treat scores and quality findings as analytical indicators, not calibrated probabilities.
- Keep synthetic and user-supplied sample data clearly distinguished.
- Do not add authentication, database, identity or ingestion stubs that imply controls are operational when they are not.
- Require model-owner review, domain validation and a documented data classification before any real infrastructure information is accepted.
- Do not advertise production readiness until identity, authorisation, persistence, audit, monitoring, recovery, threat modelling and independent security review are complete.
