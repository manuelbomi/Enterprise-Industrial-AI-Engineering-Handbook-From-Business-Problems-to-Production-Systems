# From executive requests to business decisions

## 1. Run a discovery session, not a model pitch

Ask the sponsor: "What does a good month look like? How is that metric calculated? Which decision is delayed, wrong or expensive today? Who can change it? What can't we change? What happened when you tried the current process?" Ask front-line employees to walk through the actual workflow. Ask finance what counts as cashable benefit and baseline. Ask security and plant engineering what data is authorized and which physical boundaries and site change procedures apply.

Record **as-is** and **to-be** decision workflows: trigger, available data, decision deadline, accountable actor, possible actions, constraints, outcome, feedback. Map system-of-record: ERP (orders, parts, cost), MES (production/quality), CMMS (work orders), PLM (design/revisions), CRM (customer activity), WMS (stock/routing), telemetry/historian (event-time signals), approved documents. Identify work queues and interruptions. Trace timestamps, lineage, units, label availability and missingness; access must be authorized and read-only where appropriate. A prototype built on data unavailable at serving time is not deployable.

Translate "Use GenAI across plants" into candidate problems. Example: technicians waste 20 minutes searching approved instructions. The decision is which document/revision a qualified technician reviews. Compare search, tags, BM25/RAG and vendor document tools. Scope access, abstention, correct citation, time saved, manual confirmation and content freshness. Do not expose proprietary documents or use model output to authorize physical actions.

## 2. Business-problem to technical workstream map

| Business problem / owner | Baseline and possible approach | Acceptance and business link |
|---|---|---|
| Scrap / quality director | SPC + gauge study; DOE to identify causes; tabular XGBoost; OpenCV/U-Net/PatchCore for visible defects | defect recall, false rejects, yield by SKU and shift; actual scrap/rework cost, no bypass of independent inspection |
| Unplanned pump failure / services | age/service rules, FFT/RMS, Weibull, XGBoost, LSTM/AE for sequential signals | event recall, precision, lead time, matured labels and inspection capacity; avoidable downtime and service margin |
| Warranty / service finance | age cohorts, actuarial/reliability, CatBoost severity and survival frequency | cost calibration and mature cohort loss; avoidable repairs vs forecasted reserve |
| Inventory / planners | naïve and Croston/SBA/TSB for sparse demand, TFT/DeepAR for large panels, MILP policy | service/fill, stockout, inventory turns, cash and carrying cost; demand censoring |
| Supplier lateness / procurement | historical OTIF/lead time, Random Forest, survival, stochastic optimization | calibration, late-risk recall, cost/feasibility of alternatives, actual arrival |
| Throughput / plant manager | bottleneck study, queueing, discrete-event simulation, CP-SAT/MILP | throughput, WIP, changeover and overtime; no unsafe speed changes |
| Energy / facility lead | meter normalization, regression, DOE, MPC research | kWh per good unit, peak demand and constraints; approved physical control design separately |
| Resale / aftermarket | age/condition comparable-price rules, LightGBM | MAE and interval coverage by age/type; realized margin, no data leakage from sale price |
| Customer conversion / sales | rules/logistic regression, randomized uplift model | net incremental margin and conversion, consent/fairness, no propensity-only causal claim |
| Knowledge / service desk | keyword search, metadata, RAG and knowledge graphs | authorized evidence, citation correctness, abstention, task time; tool gateway |
| Warehouse congestion / operations | time study, queueing, assignment/route optimization, ROS 2 perception | delays, utilization and near-miss review; qualified independent safety controls |
| Inference spend / platform | measured volume, batching, quantization, model routing, vendor endpoint vs edge | cost per successful task, p95, resource utilization, accuracy parity and resilience |

Use the [business problem index](../../BUSINESS_PROBLEM_INDEX.md) and [technology disciplines](../../DISCIPLINE_INDEX.md) rather than choosing an architecture by title. Statistical tools often win first: SPC monitors stable process behavior, DOE identifies causal factors under controlled conditions, reliability estimates time to failure. ML solves structured prediction; sequence models work on signals; CV solves spatial tasks; forecasts predict future demand; optimization chooses feasible actions; LLMs solve language/knowledge tasks. Rules, simulation and physical constraints should remain independent where needed.

## 3. Definition of a good problem statement

"Reduce avoidable scrap cost for the eligible component family on two approved lines by improving early human quality review. Current baseline: 50 scrapped units/1,000 during the previous comparable quarter, variable scrap cost $40/unit (illustrative). Primary pilot metric: matched change in scrap per 1,000; guardrails: defect escapes, false rejects, cycle time, safety, labor and product mix. Quality director owns acceptance, operators own inspection decisions, data/IT own contracts and availability. Use current SPC/rules baseline. Do not change safety logic. Decide scale/hold/stop after preregistered outcome window."

This makes the problem testable. It does not promise a 10% reduction. If label coverage, sample size, measurement-system quality or action capacity is insufficient, solve those blockers first. Agree the minimum practically valuable effect and guardrails before observing results.

## 4. Requirements-to-technology traceability

| Requirement | Technology choice | Test/acceptance owner |
|---|---|---|
| Review request under 100 ms local advisory budget | edge CPU runtime or optimized GPU only if benchmark requires | platform and site engineers: full end-to-end p95, offline behavior |
| Same serial/part/revision across systems | versioned contracts, point-in-time joins, MDM | data owner: replay, join completeness and no future leakage |
| No raw OT data transmitted off-site | approved local preprocessing/read-only gateway | OT security: approved flow and egress test |
| Decisions auditable | immutable model version, feature/policy identity and governed release | model risk/release owner: signature and rollback drill |
| No incorrect manual guidance | ACL-aware retrieval, source/revision check, abstention | knowledge owner: approved golden cases and independent review |
| Return to ordinary service at failure | explicit fail closed/manual queue | operations: tabletop and target-site acceptance |

Requirement IDs should link to architecture decisions, tests, evidence and operational owners. Avoid a solution where technical KPI is high but nobody can act, or where high ROI hides unresolved security/safety risk.

[Return to Volume 13](README.md).
