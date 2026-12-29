# Volume 15 — Architecture patterns and troubleshooting

**Business question:** A production engineer calls about incorrect recommendations, missed defects, high inference latency, or an unreliable forecast. How do I know where to look, what evidence to collect, and whether it is safe to restore the service?

This is the handbook's field-reference layer. It connects the previous fourteen volumes rather than replacing them. Start from the business decision, not the algorithm. A financial forecast error, a data breach and a compromised protective function need very different responses.

## Start here

| Need | Open |
|---|---|
| Select an architectural pattern | [Architecture patterns and deployment decisions](architecture-patterns.md) |
| Pick an algorithm and baseline | [Technology selection by problem](technology-selection.md) |
| Respond to an incident | [Incident command and worked examples](incident-response.md) |
| Diagnose bad predictions/data | [Data, statistics, signal, vision, ML and optimizer runbooks](data-and-model-runbooks.md) |
| Diagnose infrastructure and runtimes | [Edge/cloud/GPU/serving runbooks](deployment-runbooks.md) |
| Protect OT, privacy and model trust | [Security and OT boundaries](security-and-ot.md) |
| Review designs and economics | [Architecture review and ROI](architecture-review.md) |
| Search all volumes offline | [Machine-readable catalog](catalog.json), [search CLI](search.py) |
| Practice fault containment | [Diagnostics](diagnostics.py), [fault injection lab](fault_lab.py) |
| Capture decisions and evidence | [ADR](templates/adr.md), [incident record](templates/incident.md), [acceptance checklist](templates/acceptance.md) |
| See measured local evidence | [Validation report](../../reports/volume-15-validation.md) |

![Decision and incident architecture](diagrams/decision-path.svg)

## Run locally

From the repository root, using the same isolated CPU environment as Volume 14:

~~~bash
python -m pip install -r requirements-capstones.txt
python -m projects.field_reference.search "vision"
python -m projects.field_reference.search "latency" --volume 11
python -m projects.field_reference.fault_lab
python -m pytest -q tests/test_field_reference.py
~~~

Search is dependency-free and matches all query tokens. Search terms are not logged or transmitted; the catalog is public educational content. It cannot establish root cause. The lab is a deterministic set of synthetic incident fixtures, not a trained model benchmark. No network, equipment, real telemetry or write access to enterprise systems is required.

## How to read the evidence

Each fixture declares a known expected outcome, runs a real diagnostic or prior-volume guard and compares the actual result. A healthy control must pass; a fault must be contained, not produce an accidental crash. Thresholds are illustrative only. In real use establish measurement uncertainty, documented sampling and operating regimes, validated requirements, and independent controls. False acceptance can be far more costly than abstention.

**Never use this guide as a safety procedure.** For suspected physical danger, contact the designated personnel and follow the site's approved emergency and isolation procedures. AI remains advisory; never bypass safety systems, authorization, revocation or mandatory engineering approvals.

Continue to the [business problem index](../../BUSINESS_PROBLEM_INDEX.md), [expanded volumes](../../EXPANDED_VOLUMES.md), [seven capstones](../capstones/README.md) and [coverage matrix](../../COVERAGE_MATRIX.md). Real site qualification and specialist integrations remain separate future work.
