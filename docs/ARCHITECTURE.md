# Architecture and model notes

## Runtime components

1. Domain schema (src/cinder/models.py): Pydantic models constrain identifiers, text lengths, criticality, edge strengths, signal confidence and scenario severity. Snapshot validation enforces unique asset/signal IDs, unique directed edges and valid asset references.
2. Analysis engine (src/cinder/engine.py): pure functions calculate local scores, propagate disruption exposure, detect dependency cycles and estimate downstream reach.
3. API (src/cinder/api.py): FastAPI exposes read-only inventory/analysis routes and a scenario endpoint. The demonstration snapshot is held in memory.
4. Dashboard (web/): a same-origin browser application renders the dependency graph, risk register, signals and scenario results.

## Dependency semantics

A dependency edge is stored as source requires target. If target becomes unavailable, source may experience an impact. The engine therefore builds downstream propagation from each edge target to its dependent source.

The graph is not assumed to be a tree. Circular dependencies are detected and surfaced as warnings. The engine indexes each dependent asset to its required provider assets. During propagation, a provider's current score contributes to the score of the dependent source, multiplied by edge strength and the damping factor. This direction is tested explicitly. The iterative solver is synchronous, damped and bounded by a convergence tolerance and a maximum iteration count.

## Risk scoring

The local baseline uses asset criticality and an exposure adjustment. Each observation contributes a score derived from likelihood (1–5), impact (1–5), confidence (0–1) and status weighting. The highest local estimate is used.

For each dependent service, the engine calculates the strongest current provider contribution, multiplied by edge strength and a propagation factor. The dependent score cannot fall below its local score; all scores are capped at 100. Scenario shocks remain anchored throughout iterations. The report identifies the strongest contributing provider where its contribution exceeds the local score.

Overall risk is a criticality-weighted mean. The resilience index is 100 minus that mean. This is a comparative indicator, not a calibrated probability or an externally validated resilience standard.

## Reachability and concentration

For each provider, a maximum-product path search explores downstream dependent paths and records the strongest cumulative edge-strength product to every reachable asset. The blast-radius endpoint returns path labels, edge-strength product, current dependent risk and a simple impact-priority ordering. A criticality-weighted reach measure is used as a descriptive centrality signal. The single-point-of-failure flag is a heuristic based on dependent count and centrality; it is not a formal reliability classification.

## Data flow and limitations

The API returns JSON from a validated in-memory synthetic snapshot. The browser creates displayed text through DOM APIs and does not execute user-supplied markup. No external scripts, fonts or analytics are required.

Combined scenarios allow up to 20 distinct simultaneous disruptions. Custom snapshots are validated and analysed per request; the service does not persist or cache caller-supplied snapshots. The schema currently caps assets at 500, dependencies at 5,000 and signals at 2,000. Analysis is in-memory and recomputed per request. There is no persistence, multi-user state, authentication, ingestion adapter, tenant isolation, streaming telemetry or historical event store. Benchmark with approved representative data before making performance claims.
