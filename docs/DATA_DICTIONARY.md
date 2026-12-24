# CINDER data dictionary

**Snapshot schema version:** 1.0  
**Media type:** application/json  
**Top-level object:** InfrastructureSnapshot

## Snapshot

| Field | Type | Required | Constraint / meaning |
| --- | --- | --- | --- |
| schema_version | string | no | Literal 1.0; defaults to 1.0 |
| assets | array | yes | 1–500 Asset objects; IDs must be unique |
| dependencies | array | no | 0–5,000 Dependency objects; defaults to empty |
| signals | array | no | 0–2,000 RiskSignal objects; defaults to empty |

Unknown properties are rejected. Identifiers are lower-case strings using letters, digits, underscore or hyphen, with a leading letter or digit.

## Asset

| Field | Type | Required | Constraint / meaning |
| --- | --- | --- | --- |
| id | string | yes | Unique identifier, 2–64 characters |
| name | string | yes | Display name, 2–120 characters |
| sector | string | yes | Sector label, 2–80 characters |
| criticality | integer | yes | 1 (lower) through 5 (higher) |
| description | string | no | Up to 500 characters; defaults to empty |
| exposed | boolean | no | Adds a local-score adjustment of 3 when true |

## Dependency

| Field | Type | Required | Constraint / meaning |
| --- | --- | --- | --- |
| source | string | yes | Asset that depends on target |
| target | string | yes | Provider asset required by source |
| strength | number | yes | Greater than 0 and at most 1 |
| kind | string | no | operational, digital, supply_chain, shared_service or geographic |

Every source and target must exist in the snapshot. Self-dependencies and duplicate ordered pairs are rejected. A source-to-target edge means **source requires target**.

## RiskSignal

| Field | Type | Required | Constraint / meaning |
| --- | --- | --- | --- |
| id | string | yes | Unique signal identifier, 2–64 characters |
| asset_id | string | yes | Existing asset identifier |
| title | string | yes | Observation summary, 3–160 characters |
| likelihood | integer | yes | 1–5 input scale |
| impact | integer | yes | 1–5 input scale |
| confidence | number | yes | 0–1 input confidence weight |
| status | string | no | open, monitoring or mitigated; defaults to open |

A signal represents an analyst-entered observation. Confidence is not a statistical confidence interval.

## Scenario payloads

A single scenario uses asset_id, severity (0–100) and an optional note up to 240 characters.

A combined scenario accepts 1–20 distinct disruption records, each with asset_id and severity, an optional note, and an optional complete snapshot. When a snapshot is supplied, each disruption ID must exist in it. When omitted, the bundled synthetic dataset is used.

## Snapshot example

The following illustrates the JSON object shape:

    {
      "schema_version": "1.0",
      "assets": [
        {
          "id": "asset-alpha",
          "name": "Example Service Alpha",
          "sector": "Utilities",
          "criticality": 4,
          "description": "Illustrative asset only",
          "exposed": false
        },
        {
          "id": "asset-beta",
          "name": "Example Service Beta",
          "sector": "Digital services",
          "criticality": 3
        }
      ],
      "dependencies": [
        {
          "source": "asset-alpha",
          "target": "asset-beta",
          "strength": 0.8,
          "kind": "digital"
        }
      ],
      "signals": []
    }

This example is synthetic. It demonstrates schema shape, not a recommended topology or calibrated edge value.
