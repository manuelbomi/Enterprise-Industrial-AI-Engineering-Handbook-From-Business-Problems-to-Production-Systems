# Business economics, metrics and mathematical foundations

A principal engineer translates a technical change into a decision with a financial driver, counterfactual, time horizon and accountable owner. Finance validates the cash assumptions, operations validates that the intervention really happens, engineering validates technical reliability. Do not claim every theoretical saving reaches P&L.

## 1. Revenue, margin, cash and operational value

Revenue = realized unit price × quantity sold. For 1,000 extra units at $200, incremental revenue is $200,000. Contribution = incremental revenue minus incremental variable costs (materials, labor, freight, commissions etc. as appropriate). At $120 variable cost/unit contribution is $80,000, not $200,000. Gross margin percentage = (revenue − COGS)/revenue: $200k revenue and $120k COGS gives 40%. Contribution and gross margin can have different cost classifications; clarify with finance. Operating margin also reflects operating expenses. Additional production is not revenue unless it is sold or avoids a real cost.

Inventory is a balance sheet asset. Reducing average inventory by $5M may free $5M cash once if stock sells/consumes without replacement. Carrying cost at 22% yields $1.1M/year illustrative avoided cost, only to the extent those costs are actually avoidable. Do not add the $5M to annual profit. A carrying rate that includes opportunity cost of capital may overlap with the NPV benefit of cash release; remove double-counting and have finance confirm treatment. Include service level, stockout and obsolescence risk. Inventory turns = annual COGS ($/year) / average inventory ($): $120M/$50M = 2.4 turns/year.

Expected warranty expense = sum over covered assets (claim probability × conditional expected repair cost). A 5% probability of a $2,000 repair gives expected $100 per asset, not $2,000. Model changes to reserves are not themselves savings; test improved repair/quality actions. For suppliers, expected expediting benefit = delay probability × avoidable loss × chance expedite succeeds − expedite expense. With .4, $2,000, .75 and $300 the expected benefit is $300. Capacity, severe tail costs and supplier constraints matter.

## 2. Operational KPIs, denominators and guardrails

| KPI | Definition | Example | Companion guardrail |
|---|---|---|---|
| OEE | availability × performance × quality | below | safety, demand, part mix, consistent time boundary |
| First-pass yield | first-pass good / started or inspected units (define) | 950/1000 = 95% | rework and escapes |
| Scrap rate | scrapped units / comparable processed units | 50/1000 = 5% | cost/unit mix and reasons |
| OTIF | orders delivered on time **and** in full / eligible orders | 940/1000 = 94% | agreed date, exclusions, customer/line definition |
| MTBF | total operating hours / counted failures for repairable equipment | 10,000 h/10 = 1,000 h | censoring/reliability, failure definition |
| MTTR | total repair time / completed repairs | 40 h/10 = 4 h | include waiting? specify |
| Fill rate | fulfilled demand units / requested units | 950/1000 = 95% | backorders, lost demand and service tiers |
| Conversion | purchases / eligible contacted customers | 25/1000 = 2.5% | incremental contribution, consent, experiment |
| Forecast WAPE | sum absolute errors / sum absolute actuals | errors 20/actual 200 = 10% | zero denominator undefined, bias/intervals |
| Warranty cost/unit | approved claim cost / comparable units in exposure | $50k/1000 = $50 | cohort age, currency, maturity |

OEE availability A = run minutes / planned production minutes; performance P = ideal cycle time (minutes/unit) × total units / run minutes; quality Q = first-pass good units / total units. A=420/480=.875, P=.5×760/420=.90476, Q=722/760=.95; OEE=A×P×Q=.75208 (75.21%). Code rejects impossible ratios: don't clip >100% performance, investigate nominal cycle or data. OEE is a diagnostic, not a command to increase machine speed. Safety, quality, demand and scheduled maintenance constraints remain independent.

## 3. Incremental cash-flow model

For maintenance, prevented incidents per year = N × e × a × f, where N is baseline incidents/year; e is eligible fraction; a is adoption (eligible opportunities acted on); f is prevention effectiveness conditional on action. Estimate these from operations and pilots, not from ROC-AUC. Gross avoided cash = prevented incidents × L ($/incident of genuinely avoidable loss). Annual operating cash C = gross avoided cash − incremental inspections × inspection cost − incremental platform/support/people cost. In the demo 200×.8×.7×.6=67.2 expected incidents, ×$5,500=$369,600; inspections 650×$75=$48,750; support $85,000; C=$235,850/year.

Initial cost I=$160,000 covers deployment, integration, training and acceptance. With three end-of-year cash flows C_t, discount rate r=.10/year, NPV = -I + Σ C_t/(1+r)^t. NPV ≈ $426,524. Simple ROI = (Σ C_t − I)/I = 342.2% over three years; this is not annualized. Payback = first cumulative crossing; assuming uniform within-year accrual 160,000/235,850≈.678 years. Payback excludes discounting and ignores flows after crossing. If cash flows change signs repeatedly, first payback need not be permanent. A proposal that does not break even returns null, not zero.

For a steady annual case, NPV break-even annual net cash equals I / Σ(1+r)^(-t). Here factor ≈2.487 and required net ~$64,339/year; required gross ~$198,089/year after inspection and platform costs, or ~36 expected avoided incidents/year at $5,500. If assumptions can't support this, pause, reduce scope, choose another solution or increase measured effectiveness. Don't add avoided downtime and extra contribution on the same production loss twice. Include tax, depreciation, inflation, residual value, ramp-up, maintenance capex, currency and exit in the real finance model when relevant. Use a consistent nominal/real discount convention.

## 4. Sensitivity and uncertainty

Start with a base case and downside/upside assumptions, each supported by named evidence. The `maintenance_sensitivity()` lab runs 2,000 seeded scenarios with triangular assumed ranges for adoption and loss/incident and a shared adoption driver for effectiveness. It reports empirical NPV order statistics and share negative, not a statistical probability estimate calibrated from factory data. Correlated risks (low adoption and low effectiveness) need joint scenarios; a spreadsheet with all optimistic assumptions is misleading. Test break-even adoption, unit economics, site ramp and increased support cost. Use scenario-based portfolios when initiatives share uncertain volumes; do not sum independent best cases.

## 5. TCO and alternatives

Discounted TCO = upfront implementation + sum annual recurring cost/(1+r)^t + exit cost/(1+r)^T. Example $100k upfront + $50k/year for two years + $20k exit at 10% gives ~$203,306. Include licenses, usage, integration, edge cameras, labor, support, model revalidation, connectivity, security, observability, incident downtime, migration/exit. Compare **same horizon, scope, quality, capacity, risk and SLA**. A low-cost unsatisfactory solution is not a bargain. See [portfolio and sourcing](portfolio-and-sourcing.md).

For an LLM application, measure authorized successful task cost, not just cost/token. Cost/task includes retrieval, model calls, retries, tools, monitoring and human escalation. If 1,000 successful tasks cost $50 plus $150 review, that is $.20/task. Compare keyword search, an FAQ, document extraction or classical ML. Assess risk and user outcomes alongside cost.

## 6. Revenue uplift vs propensity

Propensity estimates probability of conversion. Uplift estimates incremental effect of an action (e.g., an offer) compared with no action. If random assignment shows .015 incremental conversion, 20k eligible customers × .015 × $250 contribution = $75k gross contribution; minus $35k campaign = $40k. If the treatment effect is negative, the code preserves that; it does not clip losses. A propensity model can preferentially target those who would buy anyway. Define assignment, consent, net margin, interference and outcome window. See [pilot design](pilot-design.md).

Return to [Volume 13](README.md).
