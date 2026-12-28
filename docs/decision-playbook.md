# From executive request to production

Ask the business owner: What decision changes? What is the baseline? What is the cost of a false alarm or missed event? Who owns intervention? What constraints are non-negotiable? What evidence would justify scaling?

## Six business cases

| Case | Technical KPI | Business KPI | Deployment |
|---|---|---|---|
| Pump failure | AP, event recall, lead time | downtime, availability | edge or streaming |
| Warranty | MAE, quantile coverage | reserve accuracy, cost | claim API |
| Supplier delay | calibration, recall | on-time delivery | daily batch |
| Resale | MAE | trade-in margin | valuation API |
| Purchase propensity | lift at K | conversion, incremental margin | CRM batch |
| Scrap | defect recall, false rejects | yield, scrap cost | factory edge |

Expected warranty liability = claim probability × conditional mean cost. Expected expediting benefit = probability of delay × avoidable loss × intervention effectiveness − cost. Propensity is not uplift; use experiments to estimate incremental effect. A $50M inventory reduction of 10% releases $5M working capital; at 22% carrying cost it saves $1.1M annually before program cost. Do not count working capital as annual profit.

## Architecture and governance

Use point-in-time joins, chronological splits, asset and batch holdouts, and a purge at least as long as the label horizon. Evaluate calibration separately. Model risk scores are not necessarily probabilities. Use a separate policy service for thresholds and business constraints. For safety-critical applications preserve independent controls and validated inspection procedures.

## Build, buy or partner

Buy commodity OCR or commercial inspection when acceptance evidence and total cost justify it. Build differentiated models when proprietary process knowledge matters. Partner for specialized integration or certification. Evaluate data residency, vendor lock-in, SLAs, licensing, exit strategy, integration and maintenance cost.

## 90-day plan

Days 1–30: listen to executive and operational owners, map data and baseline economics. Days 31–60: compare simple and complex models, run a controlled pilot, agree acceptance criteria. Days 61–90: deploy with monitoring and rollback, train operators and document a scale decision. Use a backlog, sprint demos and retrospectives; mentor through paired reviews and teach-back. Communicate uncertainty and tradeoffs explicitly.

For the full expansion, executable financial/portfolio/pilot tools, leadership cases and copyable records, see [Volume 13](../projects/principal_engineering/README.md).
