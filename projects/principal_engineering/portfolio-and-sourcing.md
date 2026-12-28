# Enterprise portfolio and build / buy / partner decisions

## 1. Prioritization is a constrained engineering problem

Collect candidate initiatives from each business unit using the same one-page brief. Declare non-negotiable safety/security/data rights, strategic relevance, accountable sponsor, evidence and feasibility. For early-stage opportunities use a small discovery budget rather than pretending all projected NPVs have equal confidence. Risk and evidence maturity belong in the decision record.

Use a scorecard for triage (business value, feasibility, time-to-value, reusability, evidence confidence, operational readiness). Anchor each ordinal score: 0=no evidence, 1=weak, 3=credible partial, 5=validated within intended scope. Multiplying subjective scores gives an ordering, not objective dollars. No total score compensates for an unmet mandatory gate.

The exact portfolio lab uses binary decision x_i∈{0,1} (fund initiative i for planning); each v_i is scenario NPV in thousands USD, b_i investment in thousands USD and h_i engineer-months. Maximize Σv_i x_i subject to Σb_i x_i≤B, Σh_i x_i≤H, x_i≤x_j for every prerequisite j, x_i=0 for blocked initiatives. Example foundation costs $80k with negative $60k standalone NPV, but enables high-value projects. Do not drop an enabling project based only on direct revenue. Count shared benefits once. At $300k/15 engineer-months demo chooses foundation + maintenance + technician search ($290k/13 months); at $220k/12 months it chooses foundation + quality vision ($205k/10 months). No production authority is implied.

Enumeration works for small workshops. For larger portfolios use [Volume 7 MILP](../optimization/README.md) with time-phased staffing by skills, mutually exclusive vendors, uncertainty/scenarios and constraints. Model dependencies with a DAG and milestones; a cyclic prerequisite is a design flaw. Validate independently against a feasible plan; distinguish forecast NPV from realized benefits. Capacity must include on-call, incident support, mentoring and delivery overhead. Re-prioritize when evidence changes, without repeatedly interrupting work.

## 2. Build, buy, partner, managed service or do nothing?

| Choice | Good fit | Risks and mitigations |
|---|---|---|
| Build | proprietary features, differentiated process IP, special offline or integration needs | engineering cost and long-term ownership; test minimal baseline, document, fund maintenance |
| Buy | commodity OCR, vision inspection, condition monitoring, standard planning | lock-in, recurring cost, site compatibility, data rights; prove acceptance, negotiate exit/export |
| Partner | domain specialist, industrial controls qualification, rare integration skills | knowledge dependency; contract deliverables, pairing, IP/operational handover |
| Managed service | platform operation is commodity and provider meets isolation/availability | data residency, egress, service changes, cost exposure, outage; approved SLA and fallback |
| Existing process | sufficient value/low scale, uncertain intervention, weak data | technical debt and manual burden; measure baseline and revisit when evidence changes |

Never choose a particular vendor because its demo looks impressive. Provide identical representative, authorized test scenarios (nominal, edge cases, site shifts, failures) without sharing restricted data. Define the interface and outcome first, not the vendor's favorite metric. Include operational acceptance, latency under real concurrency, integration, audit, security, data/model ownership, model behavior changes, version pinning, reproducible export, migration, lock-in and total cost. Engage procurement/legal for terms; no real vendor quotes in this lab.

## 3. Weighted scorecard with hard gates

Compare options using weights w_k≥0 summing to 1; score q_k in [0,5] with defined evidence anchor. Weighted score S=Σw_k q_k/5 dimensionless. For fit=4, operability=4, portability=3 and weights .45/.40/.15, S=.77. Changing weights is a sensitivity analysis, not a reason to manipulate the winner. Discounted TCO uses a comparable term and exit cost; score and TCO are reported together, not hidden inside a single unverifiable number.

Mandatory gates: data rights, security, site acceptance evidence, reversible exit/export, integration. Unknown means hold, not pass. The synthetic buy option scores .91 and has the lowest modeled TCO but has unresolved rights and exit gates. The partner scores .77 versus build .75 with default weights; with a stronger portability weight build ranks .86 versus partner .70. This is a transparent discussion tool, not procurement authorization. A formal decision must include actual signed evidence and accountable approval.

## 4. Enterprise scalability economics

A shared central platform for identity, contracts, CI validation, artifact registry, observability and reference runtimes may save duplicate integration while introducing central dependencies. Compare marginal unit economics (new plant onboarding, new model support, cost per inference) as well as total platform cost. Avoid "everyone must use one model" across product families. Reuse proven components, allow controlled local models, and charge platform cost transparently. Define tenancy, domain-owned data products, change control, escalation, and local acceptance.

## 5. Finance and portfolio meeting

Show current baseline, scenario NPV, drivers, uncertainty, adoption assumptions, delivery bottleneck, decision required, accountable owners and next evidence. Separate evidence-backed benefits, forecast benefits, cashable benefits, released working capital and intangible risk reduction. Track realized benefits with finance each quarter; if the baseline changes, document and explain rather than silently increasing savings. Stop or retire initiatives that do not meet acceptance or operational value after an agreed review.

Use [decision records](templates/decision-records.md) and [delivery records](templates/delivery-records.md). Return to [Volume 13](README.md).
