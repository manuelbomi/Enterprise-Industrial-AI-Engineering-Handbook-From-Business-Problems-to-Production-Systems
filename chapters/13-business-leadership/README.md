# Volume 13 — Business strategy and principal engineering

Start with the executive decision and measurable outcome. A principal engineer does more than train models: they connect a domain's economics and decision process to architecture, delivery, operations and leadership.

**[Open the detailed Volume 13 guide, runnable code, architecture and templates](../../projects/principal_engineering/README.md).** [Local validation report](../../reports/volume-13-validation.md) | [All expanded volumes](../../EXPANDED_VOLUMES.md).

![Business-to-production architecture](../../projects/principal_engineering/decision-architecture.svg)

## What you will learn

- Baseline, revenue, contribution margin, working capital, OEE, operational KPIs, ROI, NPV, TCO and scenario uncertainty.
- Discovery interviews, problem framing, selecting statistics/ML/CV/optimization/LLMs rather than using a single approach for everything.
- Constrained portfolio prioritization, vendor scorecards, build/buy/partner/managed services and hard gates.
- Matched randomized pilot design, causal impact, uncertainty, evidence and scale/hold/stop.
- Federated enterprise architecture, 30/60/90-day roadmap, decision rights, Agile/Scrum, delivery metrics, mentorship, stakeholder influence and risk management.

## Try it

```bash
python -m projects.principal_engineering.demo
python -m pytest -q tests/test_principal_engineering.py
```

All assumptions and outcomes are synthetic, not employer results or actual vendor prices. The decision packet is an educational model, not authority to fund or deploy. Use [the original decision playbook](../../docs/decision-playbook.md) and [the original architecture](../../images/13-business-leadership.svg) as quick references.

## Before production

Define the decision owner, business baseline/counterfactual, input contract, independent evaluation set, technical KPIs, business acceptance and fallback. Agree human decision authority, qualified independent safety and approved site/security controls. Document failure modes, staffing/support, rollback, retirement and actual benefit attribution. Never authorize equipment control from an ROI score or an AI demo.

[Return to handbook](../../README.md)
