# Security posture and operating constraints

## Current safeguards

- Pydantic models reject unknown fields, constrain numeric ranges and validate graph references and duplicate IDs/edges.
- Scenario severity is constrained to 0–100; missing assets return HTTP 404 and invalid payloads return HTTP 422.
- Browser records are inserted through DOM text nodes rather than interpreted as HTML.
- The service adds Content-Security-Policy, X-Content-Type-Options, X-Frame-Options, Referrer-Policy and Permissions-Policy headers.\n- Mutating API requests are bounded by a configurable 1 MiB request-body limit; responses carry a validated X-Request-ID correlation header.\n- Readiness checks verify the local dashboard assets and demo snapshot; process-local request counters and latency summaries are available for diagnostics.
- Dashboard and API share an origin. No third-party scripts, remote fonts or analytics are loaded.
- The container runs as a non-root user, drops Linux capabilities and has a read-only root filesystem in Compose.
- Environment files, private keys, caches and local databases are ignored by Git. The current application requires no secret.

## Explicit limitations

The prototype has no authentication, authorisation, durable audit log, persistence, multi-tenant isolation, rate limiting, WAF, centralised security monitoring or backup process. Request metrics are process-local, are lost on restart, and are not a substitute for monitoring or an audit trail. The scenario endpoints change only an in-memory calculation; they do not operate equipment, contact external services or write a permanent record. Custom snapshot analysis accepts caller-supplied JSON subject to strict schema and collection-size limits; the server does not persist that payload. The browser import control rejects files above 5 MB.

The bundled dataset is synthetic and must remain labelled as such. Real infrastructure information requires classification and access-control design before ingestion.

## Required production controls

Before connecting operational data or exposing the service beyond a trusted development environment:

1. Add enterprise identity, MFA and role-based access. Restrict inventory and scenario endpoints to authorised users.
2. Define tenant boundaries, least-privilege access, retention, deletion and export policy.
3. Implement an authenticated, allow-listed adapter with schema validation and provenance. Do not permit arbitrary network destinations or control-system commands.
4. Add durable storage with encryption, backups, restore tests, audit events and change history.
5. Add request limits, rate limits, structured redacted logs, metrics, alerting, dependency scanning and incident response procedures.
6. Put the service behind TLS ingress and an approved network boundary.
7. Complete threat modelling, independent code review and authorised security testing. Validate model assumptions with infrastructure domain owners.

This document describes repository safeguards, not a certification or penetration-test result.
