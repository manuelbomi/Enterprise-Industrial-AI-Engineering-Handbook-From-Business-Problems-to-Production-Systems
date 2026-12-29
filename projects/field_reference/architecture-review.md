# Architecture review and business ROI

A principal engineer must explain why a design makes sense, not only why its tests pass. Have a decision owner, data steward, technical owner, operational support owner and security/quality/controls representatives as applicable.

## Review agenda
- Outcome and counterfactual: current baseline, decision frequency, adverse outcome cost, measurement owner.
- Data: availability, grain, consent/authorization, units, provenance, representativeness, label maturity, holdout and leakage checks.
- Model: baseline, alternatives, error cost, calibration, uncertainty, human review capacity, abstention and failure disposition.
- Deployment: target hardware, connectivity, latency/throughput and cost, compatibility, artifacts, monitoring and rollback.
- Governance: scoped identities, evidence/revocation, audit, site qualification, business approval, independent protective controls.
- Delivery: define small vertical slice, acceptance and stop criteria; record ADR, residual risks, named owner, review date and exit plan.
 
## Worked hypothetical economic decision

A maintenance team evaluates 1,000 eligible asset-months annually. Baseline misses 20 failures; candidate misses 12. Incremental false alerts = 30. Illustrative cost per missed event = $2,000, additional review = $100 each, annualized platform/support = $8,000. Gross avoided loss = 8×$2,000 = $16,000. Net annual benefit = $16,000 − $3,000 − $8,000 = $5,000. If cost base is total additional annual spend ($11,000), simple annual ROI = $5,000/$11,000 ≈45.5%. This is **hypothetical**, assumes outcomes are actually avoided and all costs counted, and ignores time value. At 50% intervention effectiveness gross benefit falls to $8,000 and net becomes −$3,000. A controlled pilot with adoption and intervention tracking is required to justify savings.

Compare build, buy and partner: hard gates first (data rights, isolation, safety, audit, cost limits, exit path), then matched performance, operations, support, lock-in, long-run economics. Avoid monetizing predicted events as proven savings or counting the same downtime reduction twice under margin and revenue. [Volume 13](../principal_engineering/README.md) has executable NPV, sensitivity and portfolio labs.

For on-call improvement, track time to detect, contain and restore separately; counts and deadlines must use the same incident population. Faster recovery alone is not a win if it restores invalid decisions. Use [acceptance checklist](templates/acceptance.md) and [ADR](templates/adr.md).
