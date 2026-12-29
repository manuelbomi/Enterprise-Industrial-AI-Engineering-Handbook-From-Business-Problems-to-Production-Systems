# Incident response — containment before improvement

![Incident loop](diagrams/decision-path.svg)

A single person coordinates; the domain owner establishes operational disposition, the data/ML owner investigates evidence, security handles suspected compromise, and the OT/quality owner governs physical and product-release decisions. Follow the employer's severity matrix, not this illustrative one.

| Signal | First safe response | Escalate |
|---|---|---|
| Potential injury, unsafe physical state or loss of protective function | Follow approved site emergency procedure; do not improvise machine commands | Site safety/controls immediately |
| Suspected data disclosure or tampered model | Stop affected advisory publication through approved incident controls; preserve restricted evidence | Security/incident commander |
| Decision integrity lost (bad data, infeasible output) | Quarantine affected cohort, mark unknown, use approved manual process | Business/data/model owner |
| Degraded latency, noncritical dashboard failure | Measure affected scope and deadline; preserve audit; restore approved service path | Service owner |

## Investigation sequence

1. Record UTC incident start/detection, affected tenant/site, product/model/data manifest, impact and owner. Do not include secrets or personal data in shared logs.
2. Determine last known good and first known bad. Freeze evidence and compare changes across data, code, configuration, deployment, hardware and business process.
3. Localize with an independent baseline: raw acquisition → contract → features → predictor → policy/constraints → serving → user disposition.
4. Use the smallest synthetic reproducer; change one factor at a time. A correlation between a new release and outage is a hypothesis, not proof.
5. Contain faulty output with an existing approved mechanism. An old version is eligible only if still authorized, compatible, fresh and not revoked.
6. Prove the fix using independent expected outcomes, affected slices, negative tests and restoration criteria; obtain required approvals. Monitor recurrence and check the downstream reconciliation.
7. Write a blameless timeline, contributing causes, remediation owners and due dates. Store reproducible evidence under approved retention.

## Mathematics you can use during an incident

**Request SLO:** good fraction = good requests / eligible requests. Good means success AND within the stated deadline. Suppose 95 of 100 requests meet both and the SLO is 99%. Bad fraction is .05, allowed fraction .01, burn = 5 (dimensionless). The budget is being consumed five times the allowed rate over that sample. A single short window is noisy; alert on suitable fast/slow windows plus minimum request volume. Nearest-rank p95 is sorted value at ceil(.95×N), where N is sample count. If 95 requests are 20 ms and five 120 ms, p95 is 20 ms despite five missed 100 ms deadlines. This is why p95 alone is inadequate. [Executable diagnostic](diagnostics.py).

**Little's law:** L = λW for long-run stable flow: L is average items in the system, λ is completed/arriving items per second (equal under stability), W is mean seconds in system. If L=6 and λ=60/s then W=.1 s. The equation is not valid for a queue growing without bound; do not confuse mean with p95. Use aligned scope and time windows.

## Worked hypothetical incidents

### False quality rejects after camera maintenance
Observed: false rejects rise on one line; a manually checked reference part passes visual criteria. Hypotheses: illumination change, shifted ROI, wrong part recipe, genuine process change. Contain: quality owner assigns affected units to approved review; no model-assisted product release. Compare reference images, camera exposure/geometry, calibration target and model/version. Replay a blinded set stratified by defect and line. Restore only after qualified measurement and defect acceptance criteria. Track reinspection labor and escaped defects separately.

### Prediction leak made maintenance metrics look perfect
Observed: retrospective prediction used a sensor reading acquired before decision but delivered after it. Reproduce with two timestamps using the lab's late-arrival case. Remove unavailable features or create an explicit delayed-decision contract; purged asset/time backtest, calibrated threshold and reviewed capacity. Do not infer actual avoided failures from offline scores.

### Fast but unreliable edge inference
Observed: p95 remains green while timeouts increase. Count timeout and late results in SLO denominator, segment by model, device and input size, inspect queue and runtime fallback. Compare approved reference probabilities on exact input IDs. A numerical difference crossing the intervention threshold is a decision change even if it is within tolerance. Restore only after target parity, availability, revocation and operator acceptance.

Templates: [incident record](templates/incident.md), [acceptance](templates/acceptance.md).
