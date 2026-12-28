# Volume 13 — Business strategy and principal engineering

Suppose the vice president of operations says, "We need AI to improve productivity across our plants." Where do you start? Not with a GPU, a chatbot, or a model architecture. Start by understanding how the company makes money, which physical or business decisions could change, and why those decisions are not working today. Then find the smallest dependable intervention, test it against the current practice, and scale it only when the evidence justifies it.

This volume is a practical field guide for junior engineers learning to think like principal engineers, and for technical leads responsible for enterprise portfolios. It is industry-neutral: equipment manufacturers, automotive, energy, consumer goods, healthcare operations and logistics share many problems, but their safety, data and regulatory obligations differ.

![From business problem to production decision](decision-architecture.svg)

## The working library

| Start here if you need to… | Read / run |
|---|---|
| Understand P&L, cash, ROI, NPV, TCO and operational KPIs | [Economics and mathematics](economics.md), [economics.py](economics.py), [kpis.py](kpis.py) |
| Turn a vague request into a measurable decision and a technology choice | [Business problem playbook](business-discovery.md) |
| Decide what to fund with limited people, budget and shared dependencies | [Portfolio and sourcing](portfolio-and-sourcing.md), [portfolio.py](portfolio.py) |
| Evaluate build, buy, partner and managed service options without treating security as optional | [sourcing.py](sourcing.py), [vendor scorecard template](templates/decision-records.md#vendor-evaluation) |
| Prove that the intervention, not just the model, changed the outcome | [Pilot design](pilot-design.md), [pilot.py](pilot.py) |
| Define the target architecture and technical roadmap across business units | [Operating model](operating-model.md) |
| Lead executives, engineering teams, product owners and site operators | [Communication and mentoring](leadership.md) |
| Copy practical worksheets for daily work | [Decision records](templates/decision-records.md), [planning and delivery records](templates/delivery-records.md) |
| See exactly what was locally tested | [Validation report](../../reports/volume-13-validation.md), [raw decision packet](../../reports/volume-13/decision-packet.json) |

## Run the labs

All code uses the Python standard library; the test runner requires pytest. No account, cloud, GPU, vendor credentials, private company data or LLM provider is necessary.

```bash
python -m venv .venv-leadership
source .venv-leadership/bin/activate
python -m pip install pytest
python -m projects.principal_engineering.demo
python -m pytest -q tests/test_principal_engineering.py
```

Windows: activate using `.venv-leadership\Scripts\Activate.ps1`. Use your approved dependency mirror. The deterministic decision packet simulates a maintenance investment, a multi-project portfolio, vendor procurement tradeoffs and a randomized quality pilot. The numerical outputs are **arithmetic and synthetic experimental evidence, not actual savings, vendor prices, accounting judgments, or site acceptance**.

## The practical decision: should we introduce a predictive maintenance advisory?

- Current process: scheduled inspections and manual work-order review; keep this baseline.
- Define decision: which eligible assets should a maintenance planner inspect within the next seven days?
- Measure baseline: failures/year, avoidable financial loss per incident, response capacity, inspections/year, downtime, safety restrictions; agree units and data with finance/operations.
- Candidate: rules, condition-monitoring vendor, XGBoost or sequence model; use validation to compare model operating policies. An LLM may help technicians find approved manuals, not predict failure as the default.
- Evidence: compare matched populations, delay-aware outcomes, uncertainty and intervention impact; use Volume 12 for signed release and monitoring.
- Approval: plant engineering and safety authorities decide independently whether the advisory workflow is acceptable; no machine commands or bypass of existing protective controls.
- Economics: estimate cash rather than saying that better accuracy generates savings. Inspect adoption, effectiveness, variable costs and capacity.
- Scale: one plant and asset family first, then adapt contracts, local thresholds, procedures and support at each target site. Stop or retire the solution if the business intervention fails.

## Exercises (with expected results)

1. Run the packet and look at net operating cash and NPV. Replace adoption .7 by .45 and effectiveness .6 by .40 in the case; recompute and discuss sensitivity. A lower realized preventive effect means less avoided loss even if predictive AP stays constant.
2. Reduce portfolio budget from $300k to $220k and capacity from 15 to 12 engineer-months. The selected portfolio changes from data foundation, maintenance, technician search to data foundation and vision. A high-NPV blocked initiative must never be selected.
3. Change vendor weights toward portability: the ranking of eligible options changes, but unresolved data rights/exit gates remain blockers. Request evidence rather than giving the vendor extra score.
4. Run the pilot with 12 line pairs. Verify the difference-in-differences, permutation p-value and pair bootstrap interval. Change the simulated treatment effect in a separate copy and rerun; don't reuse synthetic results as real field evidence.
5. Draft a one-page executive brief using the templates. Explain a worse model performance with a better business result (e.g., a simpler policy reduces false alarms and labor). Decide which gate is next.

Next: [Volume 14 capstones](../../ROADMAP.md#seven-capstones-definition-and-boundary). For architecture and deployment foundations use [Volume 10](../data_engineering/README.md), [Volume 11](../deployment/README.md) and [Volume 12](../mlops/README.md).
