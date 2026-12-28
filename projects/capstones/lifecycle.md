# Capstone 5 — Intelligent equipment lifecycle management

**Decision:** What is a reasonable conditional warranty repair cost, resale estimate, and authorized administrative source for analyst review? These are separate decisions. A language model should not be used as the default numeric estimator or as authority to execute repair procedures.

![Lifecycle data and decision architecture](diagrams/lifecycle.svg)

## Executed system

Run python -m projects.capstones.lifecycle. [Source](lifecycle.py) simulates 800 training, 200 validation, 200 shifted holdout independent assets (seeds 1441–1443). Age years, operating hours, pre-decision condition normalized 0.25–1, synthetic family code. Target repair cost conditional on a claim and resale value USD generated separately; noisy and later shift. No customer or real model names. CatBoost (75 iterations depth 5) estimates conditional cost; LightGBM (80 trees) estimates resale; compare training median. Use validation absolute-residual quantile to form a simple 90% split-conformal interval. Report empirical coverage; under shift the guarantee does not apply. Family coded numerically for simplicity; field categorical schema and unseen category handling require review.

Reuses Volume 08 scoped, versioned fictional corpus and actual retrieval/verification. Trusted principal tenant/role is fixed by app, not prompt. Eligible records filtered before ranking; exact field and citation reverified. Technician allowed J09 queue; disallowed administrative review window and request to execute work order abstain. This is extractive retrieval, not live LLM or real manuals. A numeric analyst review proposal contains estimates and an administrative citation, no claim denial, trade-in offer, physical guidance or external writes.

## Mathematics and business worksheet

MAE = mean absolute difference between observed and estimated USD; actual [1000,2000], estimates [1100,1600] → $250 MAE. RMSE penalizes large errors. For absolute residual radius q based on valid independent calibration, interval estimate ±q; check empirical realized coverage and width. Severity conditional on claim alone is NOT expected liability: 5% claim frequency × $2,000 conditional severity gives $100 expected per exposed asset; account for maturity, censoring, repeated claims and repair mix. A lower prediction isn't money saved; decisions about repair, product improvement and fair warranty handling affect actual cost. Resale estimated price minus refurbishment, acquisition and logistics may estimate contribution, subject to realized transaction conditions. Include uncertainty and human acceptance; no automatic individual decision.

## Deployment and controls

Authorized warranty/asset ERP+CMMS → point-in-time feature tables → separate CatBoost/LightGBM services or batch → interval/contract validation → analyst queue. Approved document store → identity/ACL-filtered retrieval → citations/abstention → authorized technician/analyst. LLM may summarize sources only after scope filtering, checked citations and independent tool permission; never accept model-provided identity or actuation. Compare actuarial frequency/severity, rules, comparable prices and market valuation platforms; BM25/metadata search may beat RAG for exact fields. Live generation, vector store, real documents and enterprise IAM not run. Test with policy, data rights, retention, fair treatment and appeal process appropriate to context.

Illustrative SLO: nightly estimates plus p95 <500 ms for advisory lookup, source-version freshness, calibrated cost and intervals by cohort; no answer for missing rights. Stale claim cohorts, uncertain price/family, absent or contradictory source → fallback to analyst/current workflow. Monitor drift, error, coverage, actual margin and manual override. Protect private warranty/customer information; never send to unapproved provider.

## Practice

Run role-denied and injection/action fixtures; verify abstention. Simulate more shift and compare interval coverage; investigate 90% vs observed coverage before release. Replace median baseline with comparable-price rule. See Volume 08 grounded retrieval, Volume 02 structured predictions and Volume 12 governance.

[Evidence](../../reports/volume-14-validation.md) | [Generative AI](../generative_ai/README.md) | [Return](README.md).
