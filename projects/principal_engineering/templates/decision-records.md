# Copyable business and architecture decision records

Use these templates in an approved internal system, not a public repo for sensitive data.

## Executive opportunity brief

- Decision requested / decision date / accountable sponsor:
- Business unit, affected users and workflow:
- Current process, baseline period, population, KPI definition and units:
- Decision and action that can change (actor, timing, constraints):
- Cost of false alarm/missed event or wrong allocation; ongoing baseline cost:
- Alternatives: do nothing / process fix / statistical rule / ML / optimization / LLM / market option:
- Data owner, availability timestamps, label and rights:
- Expected incremental cash, cost, uncertainties, downside, capital/capacity:
- Primary technical KPI and business KPI; guardrails; minimum practical effect:
- Acceptance evidence, approvals, risks, next milestone, owner:
- What is not known / assumptions / decision deferred:

## KPI and benefit ledger

| Metric | Definition / denominator | Baseline and window | Target & guardrails | Outcome evidence | Owner | Attribution | Realized or forecast |
|---|---|---|---|---|---|---|---|
| Scrap per 1,000 | discarded / comparable processed × 1000 | to fill | to fill | experiment ID | quality | matched comparable lines | forecast until verified |
| Avoided cash USD | verified preventable cost less incremental action | to fill | to fill | CMMS/finance | finance | approved counterfactual | separate |
| Working capital | inventory balance change | to fill | service level | ERP/finance | finance | release timing | one-time |

## Architecture decision record (ADR)

- ID/status/date/author/reviewers:
- Business requirement and context:
- Data contract, identity, regulatory/site boundary:
- Alternatives and evidence (including baseline/vendor):
- Chosen approach and reasons; explicit tradeoffs:
- Consequences, costs and reversibility:
- Security, safety, privacy and human oversight:
- Deployment (batch/stream/edge/cloud), monitoring and fallback:
- Tests, measured evidence, unexecuted assumptions:
- Review condition, owner and retirement:
- Independent approvals where required:

## Vendor evaluation

Compare same workload, term, acceptance and financial boundary. Score 0–5 with anchored evidence; weights sum to 1; unresolved non-negotiable gates block. Do not store licenses, contract details, source data or credentials in public repository.

| Mandatory gate | Requirement | Evidence | Owner | Pass / fail / unknown |
|---|---|---|---|---|
| Rights | approved usage, export, retention/deletion | contract + review | procurement/data | unknown |
| Security | approved isolation, identity, audit, vulnerability response | independent assessment | security | unknown |
| Site acceptance | target workflow/hardware tests, approved fallback | site evidence | site engineering | unknown |
| Exit | portable export, migration, support termination | exercised export | architecture/procurement | unknown |
| Integration | required contracts, availability, compatibility | representative test | IT/domain | unknown |

| Scored dimension | Weight | Build | Buy | Partner | Evidence and assumption |
|---|---:|---:|---:|---:|---|
| Fit | .45 | | | | representative workload |
| Operability | .40 | | | | incidents/SLA/skill |
| Portability | .15 | | | | tested migration/export |
| Discounted TCO USD | separate | | | | same horizon and scope |

## Pilot protocol (freeze prior to launch)

- Baseline and counterfactual; exact intervention and unchanged procedures:
- Primary estimand; assignment/cluster, eligibility, population, outcome window:
- Minimum practical effect, sample-size/power plan, statistical method:
- Guardrails and stop rule; risk/safety/OT controls:
- Data quality, missing outcomes, attribution, exclusions (predeclared):
- Assignment recording, monitoring, authorized reviewers:
- Economic translation with cost/uncertainty:
- Scale/hold/stop criteria; owner/date; retirement if no benefit:

[Return to Volume 13](../README.md).
