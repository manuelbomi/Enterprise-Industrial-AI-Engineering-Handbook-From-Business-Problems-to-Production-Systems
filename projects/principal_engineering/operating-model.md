# Technical roadmap, architecture authority and enterprise operating model

Principal engineering is not just designing the best model. It is owning technical direction, aligning functions, removing ambiguity, setting engineering quality, and making decisions visible. In a company with multiple autonomous business units, standardize what should be shared and give domain teams responsibility for local outcomes.

![Portfolio delivery gates](portfolio-gates.svg)

## 1. Federated architecture: shared foundation, domain ownership

| Layer | Shared enterprise standard | Domain/site responsibility |
|---|---|---|
| Business definitions | KPI taxonomy, financial driver, portfolio review | local baseline, intervention, owner, operator workflow |
| Data platform | identity, contracts, catalog, lineage, access, observability, common batch/stream primitives | domain semantics, data quality, retention/approval, site-specific source meaning |
| AI development | approved environments, experiment reproducibility, baseline/golden set, evaluation/release rules | use-case models, representative samples, performance slices and domain validation |
| Serving | approved CPU/GPU/edge patterns, security boundary, artifact verification, telemetry | target runtime choice, latency and uptime, site environment, operator fallback |
| Governance | risk tiering, model inventory, separate approval, audit and retirement | risk assessment, actual site acceptance, local monitoring and benefit realization |

For manufacturing this might mean a central catalog and registry but different models and calibration for boom lifts, pumps, packaging lines and fleet services. Architecture must reflect network boundaries, data residency, criticality, availability and ownership. Use Volume 10's contracts for temporal features, Volume 11 inference selection, and Volume 12 release practices. An IT data platform should not become a direct actuator. No plant-to-cloud access without approved design and data rights. OT engineering and safety professionals retain authority for qualified independent machine protection.

## 2. Pattern selection

| Pattern | Example | Reason and constraints |
|---|---|---|
| Batch | daily supplier risk, monthly warranty, parts forecasts | low operational overhead; pin snapshot/version and publish atomically; freshness SLA |
| Stream | incoming fleet health telemetry | event time, watermark, deduplication, late events, scoped access and bounded queue |
| Edge | camera QA, local condition monitoring | disconnected operation, latency, bandwidth and confidentiality; signed time-limited updates and local manual fallback |
| Cloud API | resale estimate, approved document search | standard authentication, quotas, tenant isolation, latency budget, data region and cost |
| Hybrid | local vision inference, enterprise aggregated metrics/model registry | minimal approved data flow and local authority; reconcile release/revocation constraints |

Record ADRs for high-impact choices: problem, alternatives (including no change/vendor), forces, decision and why, implications, reversibility, tests, owner and review trigger. A principal engineer should defend choices but update them with evidence. Do not impose Kubernetes or LLMs everywhere if a scheduled SQL job or a simple control chart solves the need.

## 3. 30/60/90 day plan

| Window | Principal activities | Evidence/deliverable | Gate |
|---|---|---|---|
| 1–30 days | meet business leaders and front-line teams, map workflows/data, quantify baseline, inventory systems/models, risk and current spend; listen before promising | problem briefs, stakeholder map, as-is diagram, business-value map and data contract gaps | sponsor agrees priority and constraints |
| 31–60 days | baseline alternatives, data profiling, model/policy experiments, vendor evaluation, solution design and pilot protocol, enable junior engineers | benchmark, ADR, risk assessment, acceptance plan and pilot budget | authorized pilot only after evidence and independent site review |
| 61–90 days | pilot or shadow where approved, report evidence/uncertainty, confirm operational ownership, monitoring/rollback/training, sequence scale rollout | benefit ledger with finance, deployment and runbook, review packet; stop/hold/scale recommendation | decision-maker signs scope and next funding/resourcing |
| Quarter 2+ | standardize successful patterns, retire duplicates, coach leads, reduce toil and verify local acceptance | versioned platform capabilities, rollout waves and measured benefit | periodic portfolio review |

These are planning windows, not promised production dates. Some projects have long label horizons or commissioning cycles; do not compress evidence windows. Deliver a decision, even if that decision is to stop, rather than manufacturing a demo to meet a date.

## 4. Accountability example (adapt to your organization)

R=responsible for execution; A=accountable for decision; C=consulted; I=informed. One A per decision in this example, except independent mandatory gates remain separately owned. No RACI delegates safety/security authority automatically.

| Decision | Sponsor | Principal | Product | Data / ML / platform | Site / quality | Security/risk | Finance |
|---|---|---|---|---|---|---|---|
| Business problem and budget | A | C | R | C | C | C | C |
| Architecture and technical evidence | I | A | C | R | C | C | I |
| Data contract and pipeline quality | I | C | C | A/R | C | C | I |
| Site workflow acceptance | I | C | C | R | A | C | I |
| Security acceptance | I | C | I | R | C | A | I |
| Benefit realization | A | C | R | C | C | I | R |
| Release/rollback coordination | I | A | C | R | C | C | I |

Separate accountable approvals for safety, privacy, security and regulatory/contract obligations as applicable. Product owner prioritizes value; engineers own implementation; an engineering manager owns staffing/people management in organizations where that role exists. Avoid a principal engineer becoming a single point of approval or an unauthorized executive.

## 5. Change management and reliability

Define risk tier by intended use/impact, data sensitivity, failure modes and operational autonomy; document controls and approvals appropriate to that tier. A customer-semantic search pilot differs from a visual quality gate and from machine control. Use NIST AI RMF's governance/context/measurement/risk-management structure as a starting point, not a certification checklist. NIST OT guidance emphasizes the distinctive performance, reliability and safety constraints of OT; consult the applicable current edition and responsible site experts. [NIST AI RMF 1.0](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf); [NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final). See Volume 12 for secure development and assurance.

Change procedure: record intended deployment, dependency versions, assessed impact, compatibility, approval, target, rollback, owner, communications and validation. Factory acceptance tests (FAT) and site acceptance tests (SAT) may be relevant to integration; site safety engineers determine qualified validation and applicable procedures. Use shadow/canary where suitable and approved; no experimentation with protective functions. Test fallback and restoration before relying on a release. Escalate unauthorized data flow, physical safety incident or failed hard gate immediately according to site policy.

## 6. Measure engineering health and business outcomes separately

- Product: adoption, cycle-time saved, action rate, realized business impact, support and operator feedback.
- Model: holdout and production maturity/quality, calibration, drift, precision/recall, outcome cost, per-site slices.
- System: availability, p95/p99, freshness, resource cost per eligible successful task, incident severity and recovery.
- Delivery: lead time from approved change to deploy, deployment frequency, failed-change share and recovery time, escaped defects and backlog aging. Define start/end/denominator consistently and use trends for system improvement, not individual productivity scores.
- Team: review turnaround, ability to explain design, test coverage of risks, documentation and distributed ownership.

Set alerts against actual SLO and decision acceptance, not decorative dashboards. Reserve capacity for reliability, dependency upgrades and mentoring. Retire unused models with stakeholder agreement; revoke credentials, remove serving paths, preserve approved audit/retention records and communicate the manual replacement.

Use [delivery records](templates/delivery-records.md) for roadmap, risk log, review and launch checklist.

[Return to Volume 13](README.md).
