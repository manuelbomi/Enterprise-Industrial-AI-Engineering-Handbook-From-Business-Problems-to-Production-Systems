# Operations, governance and assurance in sensitive industrial environments

Use this as a design-review and troubleshooting checklist, not a compliance certificate or authorization to access manufacturing systems. Qualified site owners determine regulations, safety/security architecture, approved interfaces, isolation and acceptance evidence. Applicable requirements vary by product, site, region, contract and data classification.

## 1. Operational technology is different

OT processes interact with physical machinery and can be subject to stringent availability and safety requirements. NIST SP 800-82 Rev. 3 provides OT security guidance; ISA/IEC 62443 series covers industrial automation/control cybersecurity. Evaluate asset inventory, risk and zones/conduits, access and maintenance lifecycle, threat model and incident procedures under site-specific programs. ISO 12100, ISO 13849, ISO 10218 and ISO 3691-4 may relate to machinery aspects (Volume 09); analytics processing never substitutes for safety-rated protective functions. ISO/IEC 27001 and 27701 may apply to broader information security/privacy management where adopted. ISA-95/IEC 62264 provides enterprise/control integration vocabulary and boundary modeling, not a security firewall specification. No claim of conformance, achieved safety integrity, export-control or privacy legal compliance is made here.

### Design review checklist

| Area | Required questions and independent evidence |
|---|---|
| Ownership | Who owns source, collection interface, data contract, gateway, schema, data product, consuming model, review and incident response? Who can approve changes and who can halt publication? |
| Site boundaries | OT/IT network segmentation; approved conduits, direction, firewalls and egress; no general enterprise access into cell networks. Validate physically and logically with qualified team, not only architecture drawing. |
| Read-only access | Approved historian/read-only OPC UA account, limited node list and subscription rate, read-only ERP replicas/CDC permissions; no control writes, no default credentials, no bypass. Do not scan production systems or install ad hoc agents. |
| Identity & isolation | Managed identities/certificates, least privilege and short-lived credentials, tenant/site authorization derived from trusted outer identity and policy, scope checked from source to catalog to feature serving and caches. Deny unknown identities. Separate service roles and administrative break-glass process. |
| Data classification | Classify asset telemetry, serialized product ID, customer/warranty/employee facts, supplier/pricing, drawings and export-controlled information separately. Store only allowed purpose and regions. Determine access/retention/transfer legal/contract policy with authorized specialists. |
| Encryption | Approved encryption in transit and at rest, certificate validation, rotation, key separation, audit. Hash is not confidentiality/authorship; HMAC toy uses ephemeral key only. Never commit secrets or embed access tokens in recipes. |
| Supply-chain security | Approved source dependencies and SBOM, signed artifacts, vuln assessment, pinned reproducible builds, staged upgrades and site maintenance window, rollback. Avoid ungoverned dependency downloads on OT assets. |
| Resource isolation | Tune and validate rate limits, CPU, storage, network, pressure/backpressure on representative test network; analytics outage must not disturb independent plant controls. |
| Audit | Record authenticated subject, scope, job/snapshot/version, hashes and decisions (without raw sensitive payload, PII, secrets). Logs themselves classified. Protect from tamper and define retention/alert access. |
| Release | Site-approved staging/FAT/SAT/commissioning, independent assessment of risks, data/behavior verification, approved fallback and access tests, rollback drill and owner sign-off where required. No deployment claims from local simulation. |

The [publication lab](publication.py) shows an app-side scope, immutable version digest, independent *simulated* steward review for the fictional data-product case, compare-and-set generation and expiry. It does not establish real organizational authorization or mandate the same approval workflow for every project. In deployment, upstream authenticated identity and role assignment, database/warehouse row and column policies, object-store credential isolation, direct path denial, service accounts, signed release provenance and immutable audit must be independently enforced. A privileged local DB writer could modify records and digests, so application integrity checks are not tamper-proof signatures. Test both direct and indirect access (catalog, raw files, backup, query, temporary tables, notebooks, caches, logs, metrics, feature store and exports). Test role removal and revocation propagation. If sensitive scope cannot be enforced, don't publish.

## 2. SLOs, metrics, alerting and actionable outcomes

Define SLI (measured service indicator), SLO (agreed target) and SLA (contractual commitment, if one exists). The following targets are only fictional examples for a minute-level advisory; agree real thresholds with process owner.

| SLI | Example target | Measure and investigate |
|---|---|---|
| Raw valid fraction | ≥99.5% | Valid transport envelope/schema, track invalid/conflicts and exact denominators |
| Completeness | ≥99% | Expected cadence or source reconciliation; missing per site/sensor/partition/source type |
| Arrival latency p95 | ≤200 s | Trusted receipt minus event time, per scope; unknown when no arrivals |
| Latest sample age | ≤240 s per active asset | Current clock minus max accepted event time; no sample = unknown/stale |
| Cross-scope exposure | Zero tolerance | Negative authorization tests and audit alarms; do not expose raw details to unauthorized consumers |
| Conflicting business identity | Zero tolerance in published data | Idempotency collisions, schema+payload digest mismatches; quarantine and source owner |
| Replay fidelity | All logical effects independently reconciled | Source positions, counts/keys, financial sums, state/hash, late and deleted records |
| Product freshness | Agreed data-product lag including durable sink/publish time | Candidate run completion and version/expiry; check aged active products, not only workflow status |
| Recovery | Meet jointly approved RPO/RTO | Perform isolated backup recovery and source replay, verify access and quality; record actual elapsed |
| Cost and pressure | Per product/site volume and cost budgets | Queue depth, oldest record, disk/CPU, state size, per-partition lag/skew, spark spill, compaction backlog, idle cloud compute |
| Business value | Outcome measurement vs approved baseline | E.g. inspection lead time, reduced time to detect source failure, data incident hours/value from operations |

An acceptable p95 cannot conceal one plant or safety-related source missing all samples. [quality lab](quality.py) compares a clean feed to an asset outage; p95 remains 180 seconds in both while completeness drops and one asset age reaches 790 seconds. The candidate gate fails on missing/invalid data. Set quality checks by logical context (expected inactive machine vs feed outage, maintenance blackout with signed schedule, appropriate quality code), not simplistic rate alone. Investigate missing values rather than silently filling or discarding. Product data certification does not certify machine condition. No raw payload in general alert; give scope, data product, time/lag, run ID, disposition, owner and escalation. Alert routing must not cause unauthorized disclosures across business units. A synthetic fixture value 350 bar is not an operational setpoint or validated safe bound.

### Practical incident playbook

| Symptom | First checks (safe and read-only) | Corrective decision |
|---|---|---|
| Freshness green but no new readings | Per-asset expected cadence, empty results, heartbeat, raw receipt vs event vs publish time | Mark scope unknown/stale; owner investigate gateway, approved recovery |
| Duplicate scrap/orders / inflated KPI | Grain, many-to-many join, offset-retry, business ID scope, actual product version | Freeze impacted report, reconcile counts and amounts, fix key/grain, stage replacement |
| Historian reports invalid value | Units/calibration revision, status quality, clocks, valid source identity | Quarantine; domain owner decides correction; never coerce out-of-range value to boundary |
| Sudden schema incompatibility | Registry ID, approved version, producer deployment timeline, nullable/default semantics | Keep raw restricted, disable incompatible promotion, coordinate version migration/rollback |
| Streaming lag rises | Per-partition input/output rate, state size, watermark, slow sink, hot key, checkpoint/disk | Capacity/fix skew or bottleneck; use validated buffer and readiness thresholds, not skipping data to look green |
| Watermark stalled | Inactive/lagging source, clock skew, invalid-event disposition, partition health | Confirm idleness policy and reconcile late arrivals; don't artificially jump watermark |
| State grows unbounded | Watermark/TTL and retention config, key explosion, duplicate ledger sizes | Design bounded replay/reconciliation, approved TTL, scaling, test correctness |
| CDC deletion reappears | Tombstone version, replay order, source snapshot boundary, stale merge | Prevent resurrection; reconcile source versions, recover missing log, restore version |
| Model offline score unlike online | Offline point-in-time cutoff, delayed availability, transform version, missing feature/TTL, scoped entity mapping | Block affected release/score; compare known values at same decision, not retrain blindly |
| Unauthorized data in export | Stop affected product/access under incident plan, retain secured evidence, assess affected scope | Notify appropriate security/data/legal/site leadership; fix policy, verify containment and authorized remediation |
| Bad release | Candidate inputs/manifest, contract version, exact digest, freshness gate, downstream usage | Roll back approved unexpired version via audited generation; no overwrite history; downstream consumers revalidate and report stale/unknown |
| Restore mismatch | Backup hash and integrity, source retention, checkpoint/schema compatibility, destination isolation | Do not activate; recover to new environment, investigate, reconcile or resnapshot under owner plan |
| Warehouse query expensive | Explain plan, pruning, partitions / row groups, unnecessary columns, cross join, idle compute | Correct grain/plan and benchmark representative workload; budget caps and cost owner |
| Source network overloaded | Collector scheduling/rate, production impact, OT approved health metrics | Escalate controls owner immediately; suspend analytics collection according to approved safe procedure; protective systems remain independent |

Never attempt production network diagnostics or machine commands from these learning scripts. Confirm data-specific runbooks and access before taking operational action.

## 3. Reliability and recovery design

1. **Before operation:** identify each source's replay/retention, versioned snapshot strategy, checkpoint store, metadata/catalog restore, secret/identity restoration, data retention/legal hold, cross-site isolation. Determine RPO/RTO per product and maximum allowed stale interval; establish dependency ordering. A snapshot alone does not preserve streaming state, ACLs or raw source retention.
2. **On disruption:** preserve original system and restricted evidence. Triage affected scope and avoid publishing incomplete projections. Record immutable incident/run ID and exact release, cutoff and cursor. Route advisory users to last-known-good (if fresh and approved) or unknown/abstain/manual decision; never imply stale data is healthy or control can rely on it.
3. **Restore:** restore in isolated environment with matching engine/protocol versions. Verify checksums/authenticity, transaction/catalog integrity and permissions. Recover checkpoint or snapshot+source positions, then replay raw inputs through named schema and transform versions; never reapply non-idempotent external actions. A checkpoint/offset may be inconsistent if sink commit isn't aligned. Retain source evidence and don't edit historical logs to "pass."
4. **Reconcile:** compare expected source record counts, per-key latest versions, tombstones, financial balances, per-source time coverage, duplicates and quarantine, independent feature oracle, security policies, version hashes and model compatibility. Backfill changed historical facts into new product version and label lineage; identify dashboards/models affected, do not silently mutate historical results.
5. **Switch:** promote version pointer atomically conditional on current generation, record operator and approval evidence per site governance. Rollback must honor expiry, permission and dependency compatibility. Never publish partial backup restore or different tenant version. Observe downstream reprocessing and human validation; document actual RPO/RTO. Exercise lost ack/duplicate retry, task crash, broker/client rebalance, site disconnect, restore, clock shift, storage full, poison schema, authorization denial, and upgrade/rollback in realistic isolated testbed.

[Recovery lab](recovery.py) backs up a live SQLite database through the online backup API (committed WAL state included), calculates digest, restores to a *new* path, then replays source offsets. Deliberately damaged copy rejected. Time is measured for tiny local fixture; not real plant recovery or disaster-resilience proof. Production backups require encrypted independent copies, authorized immutable access, tested recovery of catalog/keys/permissions and geographically appropriate replication.

## 4. Governed version and lineage checklist

A candidate artifact should bind these immutable metadata fields: data product ID and scope; source snapshots/offset ranges and content hashes; input and output schema + semantic contract version; code git SHA and dependency versions; generation/run ID, transformation parameters/clock/cutoff, expected and observed counts, quality result and quarantine references; ownership/classification, version approval/attestation and freshness/expiry; table/feature version/model dependencies; known limitations. Capture no credentials. Persist metadata in access-controlled catalog and evidence ledger; attest integrity with separate signing boundary if threat model requires. Preserve historical versions according to approved retention and obligations to amend/delete data.

OpenLineage models jobs, concrete runs and datasets; use facets to relate source code, input/output version and quality results. A production event example (illustrative identifiers, not transmitted):
```json
{
  "eventType": "COMPLETE",
  "run": {"runId": "11111111-1111-4111-8111-111111111111"},
  "job": {"namespace": "approved-site-data", "name": "silver_to_gold_v2"},
  "inputs": [{"namespace": "approved-site-data", "name": "telemetry_silver_v17"}],
  "outputs": [{"namespace": "approved-site-data", "name": "pump_features_v29"}],
  "eventTime": "2026-01-01T00:00:00Z",
  "producer": "https://example.invalid/industrial-handbook",
  "schemaURL": "https://openlineage.io/spec/1-0-5/OpenLineage.json"
}
```
Real schema, facets and emitted versions must match deployed OpenLineage client/validation. Link evidence as metadata references, not secrets or proprietary payload. Pipeline job succeeded ≠ data product qualified; trust the reconciled, scoped and version-approved publication result.

## 5. Change acceptance template

| Gate | Example evidence |
|---|---|
| Contract review | Version diff, severity/compatibility, schema tests, source/consumer acknowledgment, units and key mapping |
| Data validation | Authorized test fixtures/data profiles, input/source reconciliation, scope, anomaly/invalid/dedup and empty/future handling |
| Performance | Representative volumes/peak patterns, partition skew and recovery capacity, p50/p95/p99 latency & cost; limits from operations |
| Security | Threat model, role and object-store tests, denied access, secret/config scans, code/dependency review, data-residency review |
| Functional integration | Actual connector and transport version compatibility, schema registry authorization, checkpoint/replay/sink effect with restart/failure, rollback/backup |
| Business acceptance | Approved decision KPI and fallback, finance assumptions, domain owner review, downstream models retrained/evaluated as needed |
| Qualified site acceptance | Factory/site commissioning plan, operational readiness, controls/EHS/OT security ownership and independent physical safeguards. No analytics actuation permission implied. |
| Ongoing operations | SLO and alerts with owner, incident runbook, audit/change policy, access revalidation, release dependency/expiry, scheduled recovery drills |

For source changes, hold a short review with producer, plant reliability/quality SME, IT/OT security, consumers and data owner. For a challenging conversation, explain why you are blocking a bad product: quantify what changed (untrustworthy rows, time and scope), propose a minimal corrective action with estimated effort and measurable acceptance, distinguish urgent safe fallback from durable fix. Train junior engineers to use a known-good test dataset, reproduce and interpret query before tuning, check source reconciliation and authorization before releasing.

## Primary reading

Official scopes and documented behavior checked 2026-12-28; consult applicable versions/editions and actual enterprise policies:
- [NIST SP 800-82 Rev. 3 — Guide to OT Security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
- [ISA/IEC 62443 series](https://www.isa.org/standards/isa-62443-series-of-standards)
- [ISA-95 integration standard](https://www.isa.org/standards/isa-95-series-of-standards)
- [OPC Foundation — OPC UA](https://opcfoundation.org/about/opc-technologies/opc-ua/)
- [OASIS MQTT 5.0 specification](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html)
- [OpenLineage object model](https://openlineage.io/docs/spec/object-model/)
- [Volume 09 industrial safety/operations](../robotics/industrial-safety-and-operations.md)

[Return to Volume 10](README.md)
