# Handbook contributor and AI-agent instructions

This is an **independent, general-purpose** engineering learning repository, not an employer's product or a production-certified machine control system. Primary audience: a junior engineer learning from first principles, with sufficient technical depth for principal engineers. Preserve the existing 13 chapter paths and source-concept.svg; new volumes may be added without breaking old links.

## Definition of done for a substantial chapter
1. Begin with a **business question** and the decision someone must make; define baseline, units, cost of wrong decisions, and expected ROI.
2. Explain terminology in normal conversational language before equations. Every symbol in each equation needs a definition, unit (if applicable), and a worked numeric example.
3. Provide *when to use*, *when not to use*, assumptions, limitations, and viable alternatives including rules, statistics, and vendor products. Never promote LLMs as a default.
4. Include an accurate SVG architecture diagram, complete with data source, quality gates, training/evaluation, serving, human decisions, monitoring and fallback.
5. Explain datasets, schemas, synthetic generation and labels. Separate generated/synthetic data from real measurements. No copyrighted or proprietary datasets, credentials, personal data, or model weights in commits.
6. Comment **why** non-obvious code exists (especially leakage protection, label construction, sampling, statistical assumptions, and validations). Use functions, descriptive variable names, docstrings, explicit seeds and input checks. Include copy-paste commands.
7. Include unit tests and, where relevant, a full runnable experiment with independent holdout and baseline. Mark unexecuted third-party recipes as such.
8. Report measured metrics only if actually executed, with environment, dataset size, seed, split strategy, time/hardware and command. Never invent performance, savings or production deployment claims.
9. Describe deployment options (batch/stream/edge/cloud), security, observability, rollback, ownership, model expiry and human supervision. Safety-critical actuation must use independently validated controls.
10. Include reproducible exercises, worked solutions or expected outputs, troubleshooting and glossary links. Update ROADMAP.md, COVERAGE_MATRIX.md, BUSINESS_PROBLEM_INDEX.md and CHANGELOG.md.

## Working with GitHub
- Make changes on small named feature branches; submit pull requests with concise scope, changed paths, reproducible checks, known gaps and consequences.
- Do not force-push, rewrite main, change secrets, publish artifacts, deploy a service, incur paid cloud costs, or alter repository visibility without an explicit instruction.
- Keep independent examples runnable from the repository root. The core dependency group should remain CPU-first and locally runnable. Put heavyweight GPU/ROS/vendor stacks in optional isolated environments.
- Respect code review and local validation. On failures, fix the actual failure; do not bypass tests or loosen security gates to obtain a green badge.
- Do not substitute hypothetical benchmarks for measured evidence. Document publication dates and compatibility for version-sensitive framework examples.
- Public source links or citation references should support factual claims; the handbook must not impersonate company-specific internal architecture.

## Educational code style
- Name a variable `failure_probability` rather than `p` when ambiguity matters.
- Explain what a feature means and which information is available *at decision time*.
- For time-series and maintenance, split by asset/time and purge overlapping prediction horizons. No random row split unless examples explicitly simulate independent observations.
- For classification, report prevalence, precision, recall, PR-AUC, calibration and intervention cost alongside ROC-AUC. For forecasting, use rolling-origin backtests and naïve baselines.
- Check feature units and validate impossible measurements. Physical safety rules and operator approvals must remain outside predictive inference.

## Local-only validation policy
This reference handbook must not trigger GitHub Actions on pushes, pull requests, schedules or manual dispatch. Keep workflow examples outside `.github/workflows/`. Run tests and benchmarks locally where possible; report unexecuted examples honestly. No remote CI gate is required. Do not enable Actions without explicit owner approval. This policy applies only to this handbook.

## Owner-authorized merge policy
The owner authorizes direct merging of handbook PRs after review of the exact diff, preservation checks and appropriate local validation. Documentation-only changes may be merged after content review. Do not merge unverified executable changes or bypass branch protection. Do not enable GitHub Actions. This authorization applies only to this handbook.
