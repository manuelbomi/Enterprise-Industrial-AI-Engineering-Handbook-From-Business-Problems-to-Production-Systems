# Security, OT, and trust boundaries

A production AI system has several distinct authorities: data access, model approval, business approval and safety/controls approval. Never let one imply another. A signed model is authentic only relative to its trusted signing authority and verified manifest; it is not evidence of accuracy or safety. A human approval must be scoped, current, and attributable.

| Failure | Preventive design | Response and recovery evidence |
|---|---|---|
| Cross-site access | Authenticate principal; enforce policy and isolation server-side before retrieval, features and storage; scope caches/logs | Security investigates; deny affected access, verify scope, audit and repeat negative tests |
| Artifact altered or revoked | Pin hash, verify signature and authorized scope, expiry, compatible schema, independent revocation | Quarantine artifact; verify trust chain, current revocations, permitted fallback; do not disable gates |
| Data poisoning | Provenance, restricted producers, versioned data, quality and independent holdout | Preserve evidence, isolate suspect data, compare signed lineage, revalidate independently |
| Prompt injection/tool misuse | Treat retrieved content as data; narrow tool schema, independent authorization and explicit approval | Abstain/deny, do not let model execute commands; re-evaluate access and tool policy |
| Package compromise | Dependency inventory, pinned reviewed dependencies, isolated builds, SBOM and vulnerability review | Approved containment, validate rebuilt artifact and signatures; no unreviewed dependency upgrade |
| Lost OT connectivity | Segmented networks, read-only ingress where feasible, bounded expiry and explicit degraded mode | Follow site procedure, no inferred machine state, verify connectivity/clock and qualified acceptance |
| Lost audit or backup | Restricted append-only audit, independent backup/recovery and key management | Preserve originals, test restore, verify integrity and reconcile external actions |

Real OT architecture requires controls, quality, safety and cybersecurity experts. Common reference families are [NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final) for OT security, [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework), ISA/IEC 62443 for industrial security and applicable machinery functional safety standards determined by qualified personnel. This is not a conformity assessment, safety case or legal determination. No example threshold or simulation is a safety-rated function.

Use threat modeling across device, gateway, data store, feature store, training workspace, registry, serving, operator and downstream business interface. Document trust boundary, attacker capability, authorized operations, evidence owner, mitigations, residual risk and approved recovery. Protect proprietary process parameters, personnel data, service manuals and customer records; use synthetic data in this public repo. Retention and restricted evidence storage are enterprise decisions.

See [site operations and safety](../robotics/industrial-safety-and-operations.md), [ML governance](../mlops/governance.md), [data operations](../data_engineering/operations.md), [LLM systems design](../generative_ai/systems-design.md).
