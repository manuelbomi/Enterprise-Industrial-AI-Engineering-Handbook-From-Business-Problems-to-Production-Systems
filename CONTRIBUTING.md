# Contributing to an engineering handbook

Thank you. The highest-quality contribution is not the most sophisticated model; it is the clearest justified solution to a real class of business problems.

## Before coding
Open [BUSINESS_PROBLEM_INDEX.md](BUSINESS_PROBLEM_INDEX.md), check [COVERAGE_MATRIX.md](COVERAGE_MATRIX.md), and identify the smallest unsolved teaching question. Choose an independent, synthetic or appropriately licensed public dataset. Define the unit of observation and what was *known at prediction time*. Check for data leakage.

## Write for two readers
- A junior engineer should understand the story, math symbols and annotated code without searching elsewhere for key concepts.
- A principal engineer should be able to audit split logic, model assumptions, metrics, engineering constraints, decisions, deployment and ROI.

Use: **business goal → baseline → data contract → assumptions → math → code walkthrough → evaluation → architecture → production considerations → trade-offs → exercises**. Include at least one easy-to-run example, not just an API name.

## Checklist for pull requests
- [ ] Code includes docstrings, type hints where useful, named units, input validation, fixed seeds and explanatory comments.
- [ ] Test positive and negative / edge cases, including a failure mode.
- [ ] Report *measured* results only after running code. Mark external service and hardware recipes untested when applicable.
- [ ] Do not add secrets, customer names, company-specific infrastructure, private data or misleading screenshots.
- [ ] Include implementation alternatives and licensing/vendor/build-vs-buy concerns.
- [ ] Link from README or the relevant chapter, update coverage and roadmap, and explain how to run.
- [ ] No safety-critical actuator commands from ML or language model inference.
- [ ] Document deployment, authorization, monitoring, rollback and human escalation.

## Local checks
`python -m pip install -r requirements.txt`
`python -m pytest -q`
`python -m labs.industrial_statistics`

Optional GPU/ROS/cloud stacks should have their own dependency files and tests; do not force expensive vendor SDKs into the core local environment. Keep experimental notebooks out of the core import path.

## Style
Prefer simple, complete equations, concrete numbers, SVG diagrams, and comments explaining WHY. Avoid self-congratulatory hype, jargon without definition, and unverified accuracy/ROI statements.

## Local-only validation policy
This reference handbook must not trigger GitHub Actions on pushes, pull requests, schedules or manual dispatch. Keep workflow examples outside `.github/workflows/`. Run tests and benchmarks locally where possible; report unexecuted examples honestly. No remote CI gate is required. Do not enable Actions without explicit owner approval. This policy applies only to this handbook.
