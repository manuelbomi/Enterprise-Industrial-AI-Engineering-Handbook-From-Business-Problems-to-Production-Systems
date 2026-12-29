# Plain-English technical glossary

| Term | What it means in practice |
|---|---|
| **Observation / unit of analysis** | The thing each row represents, e.g. one truck at one inspection, one weld, or one warranty claim. |
| **Label** | The answer a supervised model learns to predict, such as a failure within seven days. It must be created from information that genuinely becomes known later. |
| **Data leakage** | Training uses information unavailable when the real decision would be made, making evaluation unrealistically good. |
| **Baseline** | A simpler comparator: an engineering limit, simple regression, moving average or current business rule. |
| **SPC (statistical process control)** | Repeatedly plot process observations and ask whether observed variation exceeds expected common-cause limits. |
| **Control limit** | Boundary computed from the behavior of a stable process to signal unusual variation; not a customer specification or a safety limit. |
| **Specification limit** | Range the customer/engineering requirement accepts; may be narrower or wider than process control limits. |
| **Cp / Cpk** | Measures how process spread/centering compare with specifications, **only under appropriate stability and distribution assumptions**. |
| **Gauge R&R** | A measurement-system study separating variation caused by instrument repeatability and different operators (reproducibility). |
| **Confidence interval** | A procedure whose intervals contain the population parameter at a stated long-run frequency under modeling assumptions. |
| **p-value** | Probability of data at least this extreme under a particular null model; not the probability that the null is true. |
| **Effect size** | How large a difference is in physical or financial units, not just whether it is statistically detectable. |
| **DOE (design of experiments)** | Deliberately vary controllable factors to estimate which cause a change in the outcome. |
| **Randomization / blocking** | Randomization limits assignment bias; blocking groups known nuisance variation (e.g. shift or material lot). |
| **Weibull distribution** | Flexible distribution for time-to-event failures; its shape can suggest decreasing, constant or increasing hazard. |
| **Censoring** | You stopped observing an asset before learning its true failure time, so "not failed yet" is not equivalent to infinite lifetime. |
| **Precision / recall** | Precision: among flagged items, proportion actually positive. Recall: among true positives, proportion caught. |
| **Calibration** | When a model says 20% risk, roughly 20% of similar cases experience the event under comparable conditions. |
| **PR-AUC** | Area under the precision–recall curve; useful for rare events and operational alerts. |
| **FFT** | Fast Fourier transform, an efficient way to examine signal frequencies, often after sampling/windowing. |
| **XGBoost** | Gradient-boosted decision trees, often strong on well-designed tabular data. |
| **LSTM / TCN** | Neural architectures for learning patterns across time; LSTM is recurrent, TCN uses temporal convolutions. |
| **Autoencoder** | Compresses and reconstructs examples; abnormality may be inferred from reconstruction error but is not inherently a failure probability. |
| **MILP** | Mixed-integer linear programming: optimize a linear objective subject to linear constraints, with some integer choices. |
| **LLM / VLM** | Language model / vision-language model: valuable for text and multimodal knowledge tasks, not a universal numerical or control solver. |
| **MLOps** | Engineering practices to version, test, deploy, monitor and roll back ML systems safely. |
| **RAG** | Retrieval-augmented generation: search trusted sources and provide them as context to an LLM. |
| **ROI / TCO** | Return on investment / total cost of ownership, including deployment and recurring operations rather than training alone. |
| **SLO** | Service level objective, such as acceptable inference latency and uptime. |
| **Champion/challenger** | Current deployed model compared with a candidate under explicit acceptance criteria. |

Add links to in-depth chapter sections when the corresponding content becomes mature. This glossary is a map, not a substitute for worked lessons.

### Signals, sequences and vision vocabulary

- **Nyquist:** half the sampling frequency, theoretical upper band for uniformly sampled anti-aliased signals.
- **PSD:** power per Hz; integrate over frequency bins to estimate band power.
- **Order tracking:** analyze cycles per revolution rather than fixed Hz.
- **Watermark:** stream event-time progress estimate; late records may require replay or correction.
- **Causal convolution:** output uses only present/past inputs.
- **Receptive field:** input time or spatial range that can influence an output.
- **Anomaly score:** deviation from modeled normal; not inherently a probability.
- **Homography:** planar projective mapping between coordinate planes.
- **Dice / IoU:** mask overlap metrics; IoU is intersection divided by union.
- **NMS:** non-max suppression for overlapping detection candidates.
- **RLE:** run-length encoding, compact representation of a binary mask.

## Forecasting additions

- **Origin / vintage:** issue time and preserved as-of forecast or covariate version.
- **ADI / CV²:** periods per positive demand and squared variation in positive sizes; descriptive segmentation.
- **WAPE / MASE:** weighted absolute percentage error and mean absolute scaled error; undefined on zero denominators.
- **Pinball / CRPS:** proper scoring rules for quantile/distribution forecasts.
- **Joint demand trajectory:** one possible sequence of actual demand; useful when summing across lead time.
- **Fill rate:** fraction of demanded units served (not fraction of cycles without stockout).
- **Inventory position:** on-hand plus pipeline minus backlog if present.
- **Censoring:** observed sales constrained by stock availability, not true latent demand.

[Worked examples](projects/forecasting/README.md).

## Operations research additions

- **LP / MILP:** continuous linear programming / mixed-integer linear programming with some integer decision variables.
- **Incumbent, bound, MIP gap:** best feasible solution so far, certified objective bound and their normalized separation; distinguish from feasibility and uncertainty.
- **LP relaxation / integrality gap:** drop discrete restrictions for a bound; objective difference versus integer optimum.
- **Shadow price:** local LP marginal objective change per unit of RHS; not a general integer sensitivity.
- **CP-SAT:** integer constraint programming with satisfiability and optimization; intervals, precedence, no-overlap.
- **Makespan / tardiness:** all-work completion time / positive lateness relative to due time.
- **VRP:** ordered vehicle routes under payload/time constraints, distinct from transportation quantities.
- **Recourse / nonanticipativity:** scenario-dependent consequences/actions after observation; first-stage choices shared before observation.
- **Robust optimization / CVaR:** protect against outcomes in uncertainty set / upper-tail mean cost under a distribution.
- **Erlang C / Little's law:** wait probability in M/M/c; average items = arrival rate × average time with matching population.
- **Discrete-event simulation:** clock advances at arrival/service/other events; not itself exact optimization.
- **MPC:** plan over a moving horizon, review next action/update state; never replace safety controls.
- **IIS:** diagnostic irreducible infeasible subsystem, not authorization to remove a hard constraint.

[Volume 07 equations and worked examples](projects/optimization/README.md).

## Language and knowledge additions

- **Tokenizer / embedding / attention:** text→IDs / vectors / context-dependent weighted feature aggregation.
- **BM25 / LSA / RRF:** lexical rarity and frequency/length normalization / low-rank semantic representation / rank-based fusion.
- **FAISS / ANN:** vector search library / approximate nearest-neighbor search; not authorization.
- **Recall@k / MRR:** relevant retrieval coverage in first k / mean reciprocal relevant rank.
- **RAG / grounding / abstention:** retrieve evidence then generate / verify claims from evidence / refuse to invent an unsupported answer.
- **SFT / LoRA / QLoRA:** supervised fine-tuning / low-rank adapter on frozen base / low-rank adapter on quantized base.
- **VLM / visual QA:** image-language model / answer questions about images; not calibrated metrology.
- **MCP / tool call / agent:** connectivity protocol / structured request to tool / model or workflow selecting tasks; authorization remains outside model.
- **TTFT / TPOT / KV cache:** time to first token / time per output token / retained attention key/value tensors.
- **Prompt injection / confused deputy:** untrusted instruction influencing a model / privileged service wrongly acting for unauthorized request.
- **Idempotency / digest-bound approval:** repeated request has one effect / approval specific to exact content and source version.

[Volume 08 first-principles explanations](projects/generative_ai/README.md).

## Robotics and autonomy additions

- **SE(2) / SE(3):** rigid planar / 3D transforms (rotation + translation), not scale.
- **FK / IK / Jacobian:** joint positions→pose / pose→candidate joint configurations / local derivative mapping joint rates to motion.
- **Odometry / EKF / NIS / NEES:** integrated motion estimate / nonlinear linearized filter / normalized innovation / normalized state error with truth.
- **Occupancy grid / log odds:** discretized probability and evidence; unknown is distinct from free.
- **AMCL / SLAM / loop closure:** adaptive particle localization in known map / simultaneous mapping and localization / relinking poses with independent match evidence.
- **ATE / RPE:** absolute trajectory / relative pose error using defined reference and alignment.
- **A* / Dijkstra:** heuristic vs zero-heuristic least-cost graph search; route ≠ feasible motion trajectory.
- **Pure pursuit / PID / MPC:** geometric tracking / error feedback / finite-horizon constrained prediction-based control.
- **ROS 2 / DDS / tf2 / QoS:** middleware and typed transport / transform buffer / delivery and timing policies, not safety certification.
- **AMR / AGV / MAPF:** autonomous mobile robot / automated guided vehicle / multi-agent path finding; applicable product/site scope matters.
- **HIL / FAT / SAT / MOC:** hardware-in-loop / factory acceptance / site acceptance / management of change; qualified requirements and actual evidence needed.
- **PL / SIL:** functional-safety performance/integrity concepts under applicable standards, not model accuracy. SIL can also mean software-in-loop depending on context.

[Volume 09 mathematics](projects/robotics/robotics-math.md).

## Data architecture terms (Volume 10)

- **Data contract:** versioned structural and semantic interface, quality expectations, identity, owner and authorized use.
- **Grain:** business entity or event represented by one row.
- **Event time / availability time:** occurrence versus when a consumer could legitimately know and use the record.
- **Bitemporal history:** effective business time plus transaction/known time; necessary for historic corrections.
- **SCD2:** dimensional version intervals preserving effective historical classifications.
- **CDC:** change data capture from authorized source snapshot/log or change feed.
- **Tombstone:** retained delete/version marker to prevent stale resurrection.
- **Watermark:** time frontier used for late-data/window decisions, not proof of complete source arrivals.
- **Idempotency:** safe retry has the same logical business effect.
- **Checkpoint:** compatible progress/state needed for recovery; not sufficient alone for end-to-end guarantees.
- **Medallion:** raw bronze, validated canonical silver, enriched gold; logical design, not automatic certification.
- **Table snapshot:** versioned metadata and data files representing table state; not an independent backup.
- **Feature parity:** equivalent as-of definitions and expected values in offline and online consumers.
- **RPO/RTO:** acceptable data-loss exposure and recovery time objective, validated separately.
- **CAS:** compare-and-set version/pointer update guarded by current generation.
- **Lineage:** traceable job/run, source dataset, transformation and output version provenance.
- **Predicate pruning:** remove irrelevant files/row groups based on metadata/statistics; not proof of actual I/O.

- **ONNX / execution provider:** portable graph representation / software backend actually executing graph operators.
- **Quantization:** lower precision numeric representation; scale/zero point and calibration determine approximation and clipping.
- **QDQ:** explicit quantize/dequantize graph boundaries, not a guarantee of fused integer execution.
- **Dynamic batching:** scheduler accumulates compatible requests subject to size, wait, deadline and scope constraints.
- **Goodput:** correctly completed eligible work within the defined SLO, unlike raw throughput.
- **Golden case:** approved known input and expected output for artifact/contract smoke test, not full validation.
- **Device-resident timing:** measurement excluding host/device transfer; distinct from end-to-end latency.
- **Readiness / liveness:** whether an instance can serve valid traffic / whether it is running and responsive. Neither is a safety qualification.

**Label maturity:** outcome horizon and actual label availability have both elapsed. **Generation:** monotonic release-pointer revision preventing stale approvals. **Error-budget burn:** observed error ratio divided by allowed error ratio. **LLMOps:** versioning and operating model, prompt, retrieval, tools and evaluation together. See [Volume 12](projects/mlops/README.md).

**Incremental contribution:** revenue from an intervention less incremental variable cost. **NPV:** discounted incremental cash flows less initial outlay. **TCO:** total cost over comparable horizon including integration, operation and exit. **ITT:** effect of assignment to intervention regardless of compliance. **ADR:** architecture decision record. See [Volume 13](projects/principal_engineering/README.md).

**Vertical slice:** a small end-to-end business workflow with data, actual processing, evaluation and decision output. **Advisory ledger:** scoped immutable local proposal record awaiting human review, not execution authority. See [Volume 14](projects/capstones/README.md).

**SLO:** service level objective. **Error budget:** allowed fraction of bad requests. **Parity:** agreement on matched inputs, including policy decisions. **Incident containment:** restricting affected output while evidence is investigated. See [Volume 15](projects/field_reference/README.md).
