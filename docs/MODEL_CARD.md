# CINDER model card

**Model identifier:** CINDER risk propagation model  
**Model version:** 1.1.0  
**Snapshot schema:** 1.0  
**Implementation:** deterministic Python engine in src/cinder/engine.py

## Intended purpose

CINDER provides exploratory, defensive decision support for understanding dependencies between essential services. It calculates relative risk estimates from a user-supplied asset/dependency graph and explicit risk observations. It can show how a hypothetical provider disruption may affect dependent assets in the graph.

## Intended users

The prototype is intended for software developers, analysts and infrastructure-risk professionals who can validate graph semantics and model assumptions. Outputs require review by authorised domain owners before they inform any real decision.

## Out-of-scope uses

Do not use CINDER to:
- Operate, control, disable, access or configure infrastructure equipment or control systems.
- Identify targets, weak points or attack paths for hostile action.
- Predict the probability, time or exact physical consequences of a real-world incident.
- Replace an organisation's safety case, engineering assessment, business continuity plan or regulatory analysis.
- Treat the synthetic example dataset as a representation of an actual facility, network or operator.

## Inputs

A snapshot contains:
- Assets with identifier, display name, sector, criticality from 1 to 5, optional description and an exposure flag.
- Directed dependency edges with strength greater than 0 and at most 1, plus a dependency category.
- Risk signals with likelihood and impact from 1 to 5, confidence from 0 to 1, and an explicit status.

Pydantic validation rejects unknown fields, duplicate asset/signal identifiers, duplicate directed edges, self-dependencies, invalid references and out-of-range values. Collection limits are 500 assets, 5,000 dependency edges and 2,000 signals.

## Graph semantics

An edge named source requires target means the source asset depends on the target asset. A disruption at target can therefore propagate to source. The API and UI retain this convention; reversing it changes the meaning of the result.

## Scoring methodology

For an asset i, the local risk floor is the maximum of its criticality baseline and its signal scores. The baseline is criticality multiplied by 7, plus an exposure adjustment of 3 for exposed assets and 0 otherwise.

Each signal score is calculated as 100 multiplied by likelihood and impact, divided by 25, then multiplied by confidence and status factor. Status factors are 1.00 for open, 0.75 for monitoring and 0.25 for mitigated. The local score is capped at 100.

For each dependent asset, a provider's current score contributes provider score multiplied by edge strength and propagation factor. The propagation factor is 0.62. The solver applies synchronous updates, keeps the local score as a floor, preserves user-supplied scenario shocks as fixed anchors, caps scores at 100 and stops when the largest change is less than 1e-7 or after 250 iterations.

The model takes the maximum provider contribution rather than summing provider scores. This prevents simple fan-in from mechanically adding risk, but may understate joint dependencies where several providers must all be available. Combined scenarios can apply simultaneous initiating shocks; they do not replace a probabilistic joint-failure model.

The overall risk score is the criticality-weighted mean of the displayed asset scores. The resilience index is 100 minus the overall risk score. Risk bands are low (below 25), moderate (25–49.9), high (50–74.9) and critical (75 or above).

## Path and concentration analysis

Blast-radius analysis searches the dependency graph for the strongest product of edge-strength values between the selected provider and each reachable dependent asset. Path strength is not a probability. The impact-priority display multiplies the dependent's current score by this path-strength product.

The single-point-of-failure flag is a heuristic based on dependent count and criticality-weighted reach. It is not a formal reliability, fault-tree or cut-set calculation.

## Validation and evidence

The automated tests verify schema validation, dependency direction, bounded convergence, circular dependency reporting, scenario immutability, multi-shock behaviour, custom-snapshot validation, API response contracts and path explanations.

Passing software tests establishes implementation behaviour against these assertions. It does not establish predictive validity, calibration, real-world accuracy, completeness of an asset inventory or suitability for a safety-critical decision. No empirical performance claim is made.

## Known limitations and uncertainty

- Edge strength is supplied by the user and is not inferred from measurements.
- Likelihood, impact and confidence are ordinal/subjective inputs, not calibrated frequencies.
- The maximum-contribution rule does not explicitly model correlated failures or common-cause dependencies.
- No time dimension, repair duration, service capacity, demand, geographic hazard model or recovery sequence is modelled.
- The in-memory service has no authentication, tenant separation, persistence, audit log or live-data ingestion.
- Missing assets or unknown dependencies can materially change results.

## Monitoring and change control

Review asset coverage, edge direction/strength, signal provenance and scoring assumptions whenever the snapshot changes. Record the snapshot version and export used for a decision. Reassess the model when formulas, status factors, propagation factor, convergence criteria or risk bands change. A model-version change requires updated tests and a changelog entry.

## Data and security boundary

The bundled dataset is synthetic. Caller-supplied snapshots are analysed per request and are not stored. Do not submit classified, personal or operationally sensitive records to this prototype. Do not expose unauthenticated endpoints on a public network.
