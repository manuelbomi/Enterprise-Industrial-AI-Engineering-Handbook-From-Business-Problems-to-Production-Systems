# DevSecOps, LLMOps and responsible AI

These are standards-informed educational practices, not compliance certification. Determine applicable standards, regulations, contractual and site engineering obligations with the responsible experts. NIST AI RMF (Govern/Map/Measure/Manage), NIST SSDF SP 800-218, NIST SP 800-82 OT security and ISA/IEC 62443 are useful starting points for enterprise and industrial assurance. Review current official editions and organizational interpretation before adoption.

## Threat model and controls

| Trust-boundary threat | Control | Evidence |
|---|---|---|
| poisoned training data or label tampering | approved snapshots, schema, source/lineage, role isolation, anomaly review | dataset digest, owner/source, independent sample inspection |
| dependency or build compromise | approved mirror, pinned hashes, SBOM, vulnerability/license scanning, hermetic build, provenance/signature | signed build attestation, scan date and adjudicated exceptions |
| artifact substitution/replay | trusted public key, digest, scope, contract, version, expiry and explicit approval bound to generation | verified manifest, audit transaction and rejection tests |
| excessive privileges | least privilege, workload identities, short-lived secrets, separate release/serving identity, no shared prod credentials | authorization test, access review and audit |
| IT to OT lateral movement | segmented zones/conduits, broker/read-only gateways, approved egress and remote-access procedure | network review, logging, incident drill |
| unseen drift / incorrect policy | per-site maturity, calibration, evaluation, rollback and abstention | independent outcome evidence, stop gate and owner |
| LLM leakage or unauthorized tool action | retrieval ACL before context construction, redaction, deny-by-default tool gateway, human approval, bounded execution and idempotency | red-team cases, source-scope tests and tool audit |
| stale restore / revoked key | independent revocation state, trusted clock, key rotation, verified restore and fail closed | recovery exercise, reconciliation and key inventory |

Do not load untrusted pickle/joblib or arbitrary model code. Volume 11's signed ONNX example constrains graph operators; this volume serializes just logistic coefficients as JSON. Signatures authenticate signed bytes, not correctness, safety or absence of backdoors. An SBOM is an inventory, not a proof of security. Review vulnerability exploitability and validated compensating controls; never bypass failed gates by changing thresholds after seeing test results.

## Starter model card (fill one per release)

- Identifier and immutable version, business owner, engineering owner, approval authority, expiration and review date.
- Intended decision and excluded uses; advisory, not equipment control. Affected workers/customers and human escalation path.
- Data sources, authorization, retention, representativeness, labels, temporal/asset split, provenance and feature contract.
- Algorithm, baseline alternatives, hyperparameters, artifact/runtime digest, training reproducibility and limitations.
- Same-row independent outcomes, slice metrics, uncertainty, cost, calibration, service thresholds and stress cases. Record failed tests too.
- Security/OT boundary, model threat assessment, key custody, dependency scans, privacy, appropriate fairness analysis and access controls.
- Release plan, rollback eligibility, fallback, owner, monitoring windows, incident playbook, data deletion and decommissioning.
- Approved decision, date, exact release digest, reviewer identity and evidence; unresolved exceptions with expiry and compensating control.

For hiring, pricing, warranty and sales decisions, check relevant fairness, proxy discrimination and appropriate explanation/appeal requirements with legal and policy teams. Human review should have real authority, adequate context and feedback, not merely rubber-stamp an AI decision. For quality or maintenance, evaluate disparate performance by site, product, shift and equipment family; scarce slice data is a limitation, not proof of fairness.

## LLMOps: version the entire application

A RAG release identity includes model and tokenizer version, embedding model, index snapshot, chunking, prompt template, retrieval/reranker settings, source ACL policy, tool schema, approval rules, output schema, evaluation set and cost budget. A prompt update or index refresh is a release even when weights are unchanged. Use retrieval recall@k and nDCG, citation correctness and semantic entailment, abstention on missing evidence, refusal safety, action authorization, latency and cost. Measure multilingual and domain-specific failure modes. LLM judge scores require calibrated human review and cannot substitute for ground truth. Treat model outputs and retrieved text as untrusted input.

Example: a technician asks for an approved hydraulic maintenance procedure. Restrict retrieval to authorized documents for exact equipment and revision, cite sections, refuse unsupported questions and route uncertainty to qualified staff. Never authorize a physical action through document instructions or model-generated claims. Tool execution must recheck identity, permissions, exact arguments, expiry, human approval and replay protection at the trusted server. Store minimal redacted audit evidence; keep prompts and source contents out of metric labels.

Run the deterministic fixtures in `experiment.py`: correct citation/abstention passes; fake citation and unauthorized attempt fail. These are test doubles, not an LLM quality benchmark. Expand approved golden sets with regressions, indirect injections, stale and contradictory manuals, cross-scope leakage, tool abuse, unsupported images and latency/rate-limit faults. Conduct independent human review before release.

## Release evidence checklist

1. Validate contract, split, data quality, data rights and label maturity.
2. Check baseline, metrics, threshold frozen on validation, uncertainty and costs by slice.
3. Test artifact parity, resource limits, malformed requests and fallback.
4. Scan dependencies/image, generate SBOM, sign artifact and provenance, verify policy.
5. Obtain documented business/security/site approval bound to exact manifest; no automatic promotion from drift.
6. Shadow, canary under defined bounds and review; abort on safety or security issue.
7. Verify rollback and restore, owners, alerts, expiry, audit and retirement.
8. Keep release record in controlled store with independent retention and restricted deletion.

References: [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework), [NIST SSDF](https://csrc.nist.gov/pubs/sp/800/218/final), [NIST OT security](https://csrc.nist.gov/pubs/sp/800/82/r3/final), [ISA/IEC 62443](https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards), [SLSA](https://slsa.dev/), [OWASP GenAI Security Project](https://genai.owasp.org/). These links are starting points, not assertions that the lab satisfies their requirements.

[Return to Volume 12](README.md)
