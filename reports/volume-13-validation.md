# Volume 13 local validation — December 28, 2026

## Environment, commands and evidence scope

Python 3.12.16 on Linux x86_64 CPU. The Volume 13 lab is standard-library-only; pytest is the test dependency. No actual business data, procurement quotes, cloud, external models, or physical operations. This is a deterministic synthetic decision exercise, not a training benchmark or measured industrial ROI. The causal simulation uses seed 1301, pair-bootstrap seed 1302 with 2,000 draws, and business sensitivity seed 13 with 2,000 scenarios. All parameters described in the source; no real train/test dataset (unlike the preceding modeling volumes). The pilot uses 12 independent matched pairs of lines (24 lines), one assigned intervention within each simulated pair, before/after rates. The business case, cost assumptions and true simulated intervention effect are hypothetical.

Reproduce:

```bash
python -m pip install pytest
python -m projects.principal_engineering.demo
python -m pytest -q tests/test_principal_engineering.py
python -m compileall -q projects/principal_engineering
```

Local run: **24 tests passed** (13 new Volume 13 cases including parametrized invalid inputs, 11 prior Volume 12 tests), one upstream pytest-plugin deprecation warning. No full cross-volume regression rerun. Tests include hand-calculated cash/discount/payback, invalid fractions/NaN, working capital vs operating savings, negative uplift, reproducible scenario draws, exact portfolio dependency/cycle/blocked checks, vendor gate and horizon validation, exact 2-pair randomization oracle, zero effect, KPI checks, sample planning and fail-closed review, deterministic integrated packet. Python compilation, XML parse of both SVGs, and local links checked.

[Raw measured output](volume-13/decision-packet.json).

## Executed illustrative business calculations

| Calculation | Local result |
|---|---:|
| Expected prevented incidents/year | 67.2 |
| Avoided loss/year | $369,600 |
| Incremental inspection cost/year | $48,750 |
| Platform/support cost/year | $85,000 |
| Net annual operating cash | $235,850 |
| 3-year NPV, 10% discount, $160k upfront | $426,524 |
| Undiscounted net cash, 3 years | $547,550 |
| 3-year simple ROI | 342.2% |
| Simple payback | 0.678 years |
| Scenario NPV p10 / median / p90 | $130,883 / $422,191 / $797,417 |
| Negative share of assumed scenario draws | 2.0% |
| One-time inventory release (10% of $50M) | $5M |
| Recurring carrying cash at assumed 22% | $1.1M/year |
| Sales incremental contribution after campaign | $40,000 |
| OEE | 75.21% |
| Inventory turns | 2.4/year |

The scenario share is conditional on chosen subjective distributions; no empirical prediction of project success. Cost assumptions must be validated, including whether benefits are avoidable cash, actual adoption/effectiveness, working capital timing and double counting. No actual company impact.

## Executed exact portfolio and sourcing

| Planning envelope | Selected | Spend / effort | Scenario NPV |
|---|---|---|---:|
| $300k / 15 engineer-months | data foundation, maintenance, technician search | $290k / 13 | $401,524 |
| $220k / 12 engineer-months | data foundation, quality vision | $205k / 10 | $130,000 |

Ten feasible subsets in the original and five in tighter envelope. The blocked high-value autonomy initiative is excluded; prerequisites are respected. Portfolio values assume additive independent benefits with allocated shared costs. No actual funding decision.

| Option | 3-year discounted illustrative TCO | Default score | Portability-weighted score | Eligibility |
|---|---:|---:|---:|---|
| Partner | $365,034 | .77 | .70 | illustrative gates passed |
| Build | $386,409 | .75 | .86 | illustrative gates passed |
| Buy | $354,981 | .91 | .70 | blocked: data rights and exit |

The lowest TCO / highest default score is not eligible. A change of weights changes eligible ranking but does not remove the gates. All costs and scores are synthetic, not quotes or vendor performance measurements.

## Executed synthetic pilot

- Equal-pair effect: -8.2176 scrap per 1,000 units (lower better).
- Exact two-sided sign-flip randomization p=0.00048828125 (2 extreme of 4096 assignments under the sharp null).
- Descriptive 95% pair bootstrap interval: [-10.1538, -6.0522] scrap per 1,000.
- Normal-approximation planning example: 21 pairs for minimum detectable effect 5 and assumed paired SD 8 at α=.05/power .8. Twelve simulated pairs are not evidence of sufficient power for a real design.
- **Review status HOLD**: insufficient pairs against that planning example, and actual site safety, security, quality escape, workflow acceptance and data rights evidence is missing. Even an eligible review result would not be deployment authorization.

No real intervention, fiscal savings, site acceptance, vendor approval, financial/causal claims or production safety assurance. Use approved representative data, predeclared metrics, independent domain/statistical/finance and site approvals before operational use. GitHub Actions stays inactive.
