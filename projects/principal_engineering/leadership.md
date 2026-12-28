# Executive communication, influence, delivery and mentorship

The principal engineer works between business, IT, data engineering, product, operations, manufacturing/quality and executives. Great communication is not simplifying uncertainty away. It is giving each audience enough context to make its decision and listening to what you missed.

## 1. Executive conversation: ask, paraphrase, confirm

**Sponsor:** "We want AI to cut warranty costs by 20%."  
**Principal:** "I understand the target. Is the largest cost driven by repeated part failure, labor, invalid claims, or service delays? Who decides a repair or design change? Could we review comparable mature cohorts and determine which expense is avoidable? A lower predicted claim cost isn't a saving by itself."  
**Decision:** request access to approved claim/asset exposures with owner; confirm baseline, candidate interventions and finance definitions before committing to a number.

**VP of operations:** "Why not use an LLM in every plant?"  
**Principal:** "Language tools are useful for approved manual search and work-order summarization. For tabular failure probability a small calibrated classifier may be more accurate, lower cost and easier to validate. For images we need reliable visual detection or segmentation, and for production capacity we need constrained scheduling. I'll compare the simplest viable solution for each decision, including existing vendors."  
**Decision:** prioritize business outcomes, not a platform fashion.

**CFO:** "The model is 95% accurate; why aren't margins rising?"  
**Principal:** "Accuracy measures the prediction, not the action. Failure prevalence, false alarms, inspection capacity and whether the intervention prevents a failure drive cash impact. We can separate label-mature model quality from randomized or otherwise credible intervention evidence. Here is the additional cost and the downside case."  
**Decision:** fund/hold a bounded experiment with finance-approved success criteria.

## 2. Challenging conversations with senior leaders

1. Start with the shared goal and facts. Acknowledge why a requested date or ROI matters.
2. State the risk/unknown in business terms, not a long technical lecture. Show evidence and consequences.
3. Provide safe alternatives (manual process, shadow, narrower scope, delayed release or vendor solution) with cost/timing.
4. Ask for a decision within the leader's authority and record it. Never ask a sponsor to waive a safety or security gate that belongs to another authority.
5. Escalate unresolved mandatory issues through the defined path; do not quietly deploy.

**Example dialogue:** A plant leader demands immediate rollout after a successful demo. "I want the line to benefit quickly too. The demonstration used synthetic images and has not measured actual false-negative defects by SKU. A full release risks missed defects. We can start authorized shadow capture with no decision effect and preserve current inspection. Once quality and site engineers approve the acceptance evidence, we can use a staged advisory rollout. Shall we agree the pilot scope and owner today?" If pressured to bypass protective controls, stop and escalate under site policy.

**Technical disagreement:** Senior engineer prefers GPU deep learning; analyst proposes SPC. Run a time-boxed benchmark with identical holdout and cost/latency criteria, freeze thresholds beforehand, compare operational ownership and simpler alternatives, document ADR. Seek dissent and review with domain experts; don't frame disagreement as personal failure.

## 3. One-page executive update

Begin with the decision required and why this week. Then baseline and business driver, outcome evidence (with uncertainty), risk and alternatives, recommendation, resources/owners, next milestone. Example (illustrative): "Request approval of an advisory-only quality pilot with current inspection unchanged. Offline synthetic evidence shows potential, not actual scrap savings. Finance-defined cost is $40 per avoidable scrap; quality acceptance and approved data are pending. Two matched lines per initial feasibility wave, safety controls unchanged. Decision: authorize discovery/pilot preparation, not production deployment."

Red/yellow/green without evidence is weak. Identify blocker, accountable owner, consequence, date for next evidence and mitigation. Show technical metrics in appendix; executive summary should focus on the decision. Explain what was *not* tested. Do not present a confidence interval as guaranteed future ROI.

## 4. Agile/Scrum and large enterprise delivery

Translate a business outcome into a product goal and prioritized backlog. The Product Owner orders work by value and evidence; the team plans a sprint goal and a usable increment, reviews with stakeholders and improves through retrospectives. Scrum is one framework, not a requirement to force ceremonies onto every research activity. The [2020 Scrum Guide](https://scrumguides.org/scrum-guide.html) describes the responsibilities and events; this handbook's examples adapt them to ML uncertainty and industrial constraints.

Example epic: reduce warranty triage time with calibrated severity estimation. Story: "As a warranty analyst I want an advisory estimate from available claim fields so I can prioritize review, with reason codes and manual fallback." Acceptance: approved contract, point-in-time split, baseline/MAE/interval coverage by cohort, invalid input abstention, audit version, analyst acceptance, no automatic claim denial. Time-box research spikes, include security/deployment/operational tasks in backlog, and review usable evidence rather than accuracy theater.

Sprint sequence: (1) contract and baseline; (2) alternative comparisons; (3) test candidate API/monitoring; (4) approved pilot and review if outcome maturity allows; (5) rollout planning. In industrial change windows the release cadence differs from development cadence; local release approval is separate. Keep a definition of ready (owner/problem/inputs/acceptance) and done (tested, documented, risks, reproducibility, handover). Remove blockers escalated during standup, use async design review, demo negative results honestly. Kanban/work-in-progress limits may fit operations and incidents better.

## 5. Mentoring and technical leadership

Skill progression should increase independent judgment, not just lines of code. Tailor the following plan with the engineer:

| Stage | Assignment | Support and evidence |
|---|---|---|
| Associate | implement a point-in-time SQL feature and leakage test; explain target | paired walkthrough, small PR, teach-back |
| Mid-level | own a baseline and alternative, holdout design and service contract | design review, error analysis, unit/ops tests |
| Senior | lead full candidate lifecycle, show tradeoffs/incident drills | ADR review, cross-team coordination, mentor associate |
| Principal | set multi-domain direction, decide reusable patterns, influence leaders and unblock | evidence-led portfolio decisions, cross-site outcomes, succession and review |

Example code review: instead of "Wrong split," say "These rows share the same asset and overlapping future label horizon. Random splitting may leak information; can we group by asset/time and purge horizon? Let's add a test that a feature availability timestamp never exceeds prediction time." Ask the author to explain why and propose the repair. Pair initially, then let them implement and teach another engineer. Give timely specific feedback privately; celebrate evidence, including disproven hypotheses. Avoid shaming or using individual velocity as a performance ranking.

Mentorship rhythm: regular 1:1, design office hours, shadow incident review, rotating technical demo, peer reviews and teach-back. Agree an achievable growth goal and review examples monthly. Make knowledge accessible; document decisions so a teammate can maintain your system. A principal should be hands-on when complexity/blockers warrant it and delegate progressively, not hoard all implementation.

## 6. Interview and real-work STAR examples (illustrative, not personal claims)

**Situation:** three plants use different downtime definitions, causing inconsistent benefits reporting.  
**Task:** align operations, finance and data teams without a single shared model.  
**Action:** run discovery sessions, agree metric units, create contract adapters and point-in-time baselines, compare rules/vendor/ML, set pilot guardrails, mentor engineers and document independent release gates.  
**Result:** report only actual observed improvements and stakeholder acceptance from your own experience; use placeholders until verified. In the handbook's synthetic case, the simulated cost model supports a decision but cannot be a personal achievement or actual company saving.

**Situation:** executives want to deploy an LLM across warranty and service.  
**Task:** select technology by decision and risk.  
**Action:** separate CatBoost severity/risk from RAG document lookup; compare managed and in-house options, enforce data and tool authorization, define operational/manual fallback.  
**Result:** show real benchmark, pilot evidence and business metric when available, including rejected alternatives.

## 7. Common traps and troubleshooting

| Symptom | Better response |
|---|---|
| Sponsor changes success metric after pilot | retain original metric and record exploratory metrics separately; agree next trial |
| Business owners disagree on savings | unify denominator and counterfactual; finance validates attribution and avoid double counting |
| Every team builds a registry or feature pipeline | compare duplication cost and autonomy needs; build shared contracts/reference services |
| Stakeholder demands vendor solely on price | request evidence for hard gates; compare comparable TCO and portability |
| Engineer blocked by data approval | clarify rights/path with owner, use approved synthetic data for interface tests; no bypass |
| Model technically good, adoption poor | observe workflow and capacity, operator feedback and training; reassess intervention |
| Pilot runs out of labels | hold outcome gate; extend prospectively if approved or choose another evaluation design |
| Team overloaded | reduce work-in-progress and scope, sequence prerequisites, protect operational/mentoring capacity |

Use [copyable templates](templates/decision-records.md) and [team delivery records](templates/delivery-records.md). Return to [Volume 13](README.md).
