# Safety-sensitive industrial robotics — lifecycle, assurance and daily operations

**Purpose:** a practical design-review and operations reference for principal engineers, manufacturing teams, controls/integration, EHS, maintenance, IT/OT security and quality. It is not a safety manual, legal interpretation, equipment commissioning procedure, certification or permission to operate. Specific equipment, application, jurisdiction, contractual obligations and the site risk assessment determine requirements. Obtain current licensed standards and the responsible qualified specialists' approval. Use site/OEM approved procedures for any actual equipment work. Never experiment with hazardous motion or bypass protective equipment to troubleshoot software.

## 1. Standards and scope — a starting map, not certification

Standards references and public scope verified December 2026. Editions listed are specific published documents, not a statement of which edition is legally binding in a jurisdiction or contract. Product-specific standards may take precedence within their scope. Verify current editions, amendments, adoption, jurisdiction, and whether a particular system is in scope with the safety engineer and legal/compliance owner. Do not copy standards text or infer compliance from this handbook.

| Reference | Scope / why consult | Evidence owner and example artefact |
|---|---|---|
| [ISO 12100:2010](https://www.iso.org/standard/51528.html) | Machinery lifecycle hazard identification and risk reduction principles | System safety lead: traceable risk assessment and residual risks |
| [ISO 3691-4:2023](https://www.iso.org/standard/83545.html) | Driverless industrial trucks and systems, including applicable AGVs/AMRs; operating zone matters | Manufacturer/integrator/site: application-specific verification and operating-zone assessment |
| [ISO 10218-1:2025](https://www.iso.org/standard/73933.html) | Industrial robots, robot-level safety scope | Robot manufacturer: applicable design and manufacturer evidence |
| [ISO 10218-2:2025](https://www.iso.org/standard/73934.html) | Integrated industrial robot applications/cells, not merely the arm | Integrator/site: cell-level risk assessment, safeguarding and verification |
| [ISO 13849-1:2023](https://www.iso.org/standard/73481.html) | Safety-related control parts and design of safety functions | Qualified functional-safety engineer: safety function specification, required/achieved performance and validated architecture |
| [IEC 62061](https://webstore.iec.ch/en/search?query=IEC%2062061), [IEC 61508](https://webstore.iec.ch/en/search?query=IEC%2061508) | Functional safety of machinery/electrical-electronic-programmable safety-related systems, where applicable | Functional-safety lead: determine applicable approach and lifecycle evidence |
| [OSHA robotics guidance](https://www.osha.gov/robotics), [29 CFR 1910.212](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.212), [29 CFR 1910.147](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147) | US workplace safeguarding and hazardous-energy control when applicable | Employer/EHS: site-specific training, reviewed procedures, guarding and energy-control evidence |
| [ISA/IEC 62443 series](https://www.isa.org/standards/isa-62443-series-of-standards) | Industrial automation/control cybersecurity across lifecycle and roles | OT security: zone/conduit design, access controls, asset inventory, change/patch assessment and incident procedures |
| [NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final) | OT security guidance and constraints | OT architect: risk-based controls and operational availability assessment |

Other applications may require additional standards or regulations for lifting, cranes, powered industrial trucks, construction/mobile machinery, hazardous locations, automotive, electrical/EMC, pressure/hydraulic systems, fire response, explosive atmospheres, collaborative operation or sector-specific quality. For example, a mobile lifting platform is not automatically in the same scope as an indoor warehouse AMR. A robot arm marketed as collaborative is not automatically a safe collaborative application: tool, workpiece, pinch/crush hazards and whole-cell operating conditions matter. Involve equipment-specific experts.

Functional safety: a safety function has a defined hazard, initiating condition, required response, reaction-time budget, interfaces, safe state, test conditions, diagnostic/maintenance assumptions and required integrity under the **applicable** methodology. PL (Performance Level) and SIL (Safety Integrity Level) are terms from different standards/frameworks; don't equate them, compute them from model accuracy or choose them casually. Assessment requires architecture, hardware reliability, diagnostic coverage, common-cause and systematic failure considerations, software lifecycle and validation under applicable requirements. This volume assigns no PL/SIL, claims none and provides no formula for field selection.

## 2. Design separation and authority

An ordinary production stack optimizes work. An independently designed safety-related system addresses hazardous conditions even if the production stack is wrong or absent. The safety lead defines the safe response for each hazard; a simple zero command, power removal or generic brake action may not be a safe state for every suspended load, vehicle, slope or hydraulic system. Only qualified design/verification establishes the correct response (including stored energy and restart). Do not implement it from these examples.

| Layer | Controls and responsibility | What it must not do |
|---|---|---|
| Business/fleet system | Authenticated WMS/ERP tasks, authorized target and priority, event/idempotency, operator visibility | Override protective functions or alter robot configurations directly |
| Autonomy application | Sensor fusion, validated model inputs, mapping/planning, trajectory and diagnostics | Treat stale data, missing detections, low uncertainty or a solver optimum as safety permission |
| Certified/validated safety-related control system | Site-specific protective sensors, guarding, interlocks, independently designed monitoring and appropriately specified safe response; safety engineer owns validation | Depend solely on non-safety AI, cloud connectivity or navigation confidence |
| Human/maintenance | Site-approved procedures, risk assessment, training, change control, incident escalation and authorized recovery | Bypass safeguarding, defeat interlocks or restart hazardous equipment based on a chat response |
| IT/OT security and management | Segmented interfaces, identity, least privilege, controlled changes and evidence | Allow arbitrary remote scripts, untrusted ROS graphs or unrestricted agent tools in control environment |

Different concepts: emergency stop, protective stop, safe torque off, safety-rated limited speed and safeguarded stop are not interchangeable. A stopped robot can still contain hazardous energy. A stop or a reset is **not lockout/tagout**. Maintenance/service requiring hazardous-energy control must follow the employer's applicable energy-control program and instructions. Do not use software kill commands as a substitute for physical energy isolation or testing. A reset should not itself initiate hazardous motion; exact restoration/restart sequence must be part of approved design and procedure. Nav2 Collision Monitor is an ordinary CPU software feature; upstream documentation explicitly distinguishes it from hard real-time safety certification ([Nav2 Jazzy Collision Monitor](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/collision_monitor/configuring_collision_monitor_node/)). Use it only as appropriate supplementary capability in a validated architecture.

The [safety supervisor](safety_supervisor.py) is **only a synthetic logical gate**. Fields represent a separate fictional protective status; it cannot check real scanners, interlocks, braking, controller deadlines or physical state. It denies malformed flags, stale/future data, repeated sequence, invalid frame, map/route mismatch, link loss and uncertainty; startup/faults latch; trusted stationary reset requires later healthy cycle. Real safety functions must remain independent of that application. No motion, brake, network or safety PLC integration is provided. Do not promote, copy or port the module as a protective function.

## 3. Risk assessment and FMEA workshop template

Hazard analysis is a multidisciplinary task covering intended use and reasonably foreseeable misuse across transport, storage, installation, setup, teaching, automatic work, cleaning, clearing jams, fault finding, maintenance, energy isolation, modification and decommissioning. Define people exposed (operators, maintenance, contractors, visitors), materials, loads, maximum permitted work envelope, lighting/dust, temperatures, wireless coverage, pedestrian/vehicle interaction, housekeeping, emergency egress, weather/slope and foreseeable environmental change. Assess severity, exposure and possibility of avoiding harm under the applicable method. Do not let a computed risk priority number suppress a catastrophic but rare hazard. FMEA addresses failure modes and effects; consider hazard analysis, fault trees, system-theoretic analysis, common-cause failures and lifecycle review where appropriate.

Use this **example risk register** as a discussion starter; it is not a complete hazard list or a safety function design.

| Hazard/failure mode | Potential consequence | Application-layer evidence | Independent risk-reduction / owner | Validation evidence needed |
|---|---|---|---|---|
| Personnel encounter in AMR corridor | Contact/crush, trapping | Detection misses, local perception, map traffic | Site/EHS and safety integrator: assess separation, operating zones, validated protective functions | Approved representative hazard/zone and worst-case tests |
| Payload overhang, shifted or unsecured load | Contact, dropped part, instability | Payload/footprint ID, verified load state | Mechanical/vendor/site: application-specific load restraint and limits | Representative loads, failure assumptions, application acceptance |
| Wheel slip, pose error, wrong frame | Wrong-aisle route or collision | Innovations, covariance, frame age, map origin, route audit | Safety-related sensing/control and qualified site layout constraints | Independent pose/route verification; hazard response under localization failure |
| False loop closure / stale map | Global position jump, route through obstruction | Loop source, residuals, map version, discontinuity | Independent safeguarding and controlled map revisions | Replay, map change and independent verification before release |
| Dust/water/glare/occlusion, sensor faults | Detection degraded or unavailable | Health metrics, time gap, OOD/image quality | Appropriate safety-rated protective equipment and validated conditions | Approved environmental/coverage assessment; verified response |
| Network failure, queue delay, clock jump | Replayed stale target, inability to coordinate | Sequence, timestamp domain, heartbeat, idempotency | Local independently designed safe behavior, OT and safety engineers | Fault injection and latency verification; no dependence on cloud |
| Unexpected restart, maintenance entry, trapped energy | Injury even with stopped software | Lifecycle/latched events, authorized task state | Site energy-control/guarding program and independent hardware | Reviewed site/OEM procedures, qualified validation, worker training |
| Algorithm drift or bad update | Incorrect perception/route/control | Dataset coverage, signature/hash, shadow eval | Change-controlled deployment; independently protected controls | Regenerate acceptance evidence after material change |
| Cyber compromise | Manipulated map/command/identity or denial | Signed release, scoped logs, access anomaly | OT security + safety engineering: defense-in-depth and local fault behavior | Risk assessment, isolation tests, controlled incident exercises |
| Multiple robots/docking congestion | Collision, blocked exit, line starvation | Reservation audit, priority/deadlock logs | Site traffic management and independent protection | Multi-asset representative operational assessment |

Useful record template (keep in approved issue/QMS/engineering tool, not in a public repo):
- Hazard ID, asset/site and revision, phase, exposed people, triggering situation, consequence and existing controls.
- Applicable requirements and evidence source, assessed risk before/after, selected actions, safety function ID, responsible qualified owner and due date.
- Verification plan and actual observed evidence; independent review and approval, open deviations, limitations, residual risk communicated to operators.
- Change impact: route/map, footprint/load, component/firmware, sensor calibration, software/model, environment, operating mode, network or procedures; revalidation scope and accepted release identity.

## 4. Acceptance and change-management plan

Do not move directly from notebooks to industrial operation. Maintain a requirements-to-evidence matrix with explicit owner, version, evidence, result and disposition. Examples of **engineering review stages**, not instructions to perform hazardous tests:

| Gate | Scope | Required evidence / decision |
|---|---|---|
| Concept / design review | Business workflow, alternatives, applicable standards, operating envelope, hazards | Approved requirements, risk assessment, architecture and safety responsibilities; financial plan does not set acceptable safety |
| Offline algorithm test | Independent synthetic/approved replay, math and code unit tests, fault scenarios | Reproducible baseline, errors, uncertainty, label integrity, negative results and limitations |
| SIL (software-in-loop) | Application stack with virtual environment, traceable simulator versions | Mission success/failures, route/trajectory audits, fault-latch logic, clock and transport behavior |
| HIL (hardware-in-loop) | Approved controlled bench, target CPU/GPU/IO, controlled interfaces | Timing/jitter, resource limits, version compatibility, fault/reboot/communication tests under plan |
| FAT (factory acceptance test) | Manufacturer/integrator controlled acceptance against agreed requirements | Evidence signed by responsible reviewers, deviations and open issues; equipment-specific verified safety functions |
| SAT (site acceptance test) | Site-specific installation, loads, routes, integration, environmental conditions, existing safeguards | Qualified site assessment and authorized acceptance; no production release with unresolved safety deviations |
| Controlled pilot | Authorized operational conditions, training, manual fallback, supervised metrics | Shadow or narrowly scoped operation only after approved gates; compare service outcomes, downtime and interventions |
| Production and MOC | Configuration and monitoring, backups, controlled changes, incident recovery | Approved release, procedures, ownership, periodic review/inspection, patch/revalidation plan and rollback evidence |

Separate **SIL (software-in-loop)** from **SIL (Safety Integrity Level)**; context matters. No HIL, FAT, SAT, field acceptance, safety-rated test or real ROS navigation execution has been performed by this repository. A successful offline route and 37 unit tests do not meet any actual site acceptance requirement.

Suggested scenario categories for a qualified test plan: component health/measurement loss; stale clock and transforms; startup and restart; communications partition and delayed events; changed map/load/operating zone; interactions with staff and equipment; occlusion and unusual objects; emergency/protective functions under validated conditions; environment out of scope; unsafe or unauthorized task; cybersecurity/auth failure; restore from backup; supplier update. Actual test methods, apparatus and safe conditions are designed and approved by specialists. Do not intentionally create hazardous situations in an operating plant to test software.

**Acceptance evidence examples:** exact asset/hardware/firmware and software/ROS package versions, model hash, deployment manifest, map and calibration version, approved scenario/operating conditions, instrumentation and measurement uncertainty, raw log hash and authorized storage, pass/fail criteria predefined by owner, observed result and anomaly, reviewers and acceptance decision. Track unresolved deviations individually; no averaging of critical failures.

## 5. Day-to-day operations and observability

The business operations screen should distinguish mission status from safety system status, with clear authority and stale/unavailable indicators. Do not send live protective state to a model to decide whether to override it.

| Signal / KPI | Units and interval | Why it matters / accountable team |
|---|---|---|
| Dispatch-to-confirmed-delivery | s/trip or minutes, p50/p95 by route/shift | Material-flow owner; include waiting/charging |
| Successful eligible tasks | confirmed tasks / eligible attempts; report exclusions | Fleet operations; count blocked/aborted separately |
| Localization | position/orientation residual, covariance, source freshness | Autonomy engineer; compare independent benchmark and error distribution |
| Perception | per-scenario recall, latency, track ID switches, invalid scan fraction | Perception engineer; no false assurance from average AP |
| Route validity | map/footprint revisions, no-route, planning deadlines, replan rate | Fleet/planning; never count infeasible output as route |
| Safety system status/events | site-approved records, traceability, observed trips and impact | Safety engineer/EHS; protected event reporting, no universal threshold |
| Health | CPU/GPU/RAM/thermal, missed deadlines, dropped messages, sensor availability | Controls/OT operations; profile p95/p99/worst case plus load |
| Quality and maintenance | part/fixture ID, calibration due, failures and intervention records | Quality/maintenance; correlate with records, not unverified AI causes |
| Security | identity errors, config changes, unauthorized topics/tools, segmentation alerts | OT security; investigate and preserve evidence per policy |

**Shift/incident decision support (not a physical recovery procedure):** review current approved state and open exceptions, record unavailable/blocked tasks instead of retrying blindly, escalate to relevant responsible role when signal stale, route invalid, protective event or abnormal behavior. During an incident preserve approved logs/configuration identifiers, suspend affected business workflow, avoid unauthorized changes, use site-approved escalation and recovery procedure. Separate preventive maintenance from corrective work and lockout/tagout requirements. Only authorized qualified personnel inspect or recover equipment; do not infer a safe state from software UI. After a change, re-establish evidence, authorization and appropriate validation before release.

**Change control:** immutable version bundle includes perception weights, calibration, controller and planner configuration, map/checksum, firmware compatibility, task contract, identity/network policy, evaluation, rollback and safety assessment references. Model drift can trigger review, not automatic controller/model replacement. A rollback must not restore expired map, revocations, vulnerable credentials or incompatible safety interface. Coordinate MOC, production downtime and safety impact. Keep feature/vendor updates in controlled test environments; no runtime auto-download of model weights or arbitrary ROS packages.

## 6. OT security and data governance

Follow the site's OT cybersecurity and functional-safety policies; involve both because changes may affect timing or safety. ISA/IEC 62443 and NIST SP 800-82 provide useful frameworks, not automatic conformity.

- Inventory and classify assets, interfaces, trust boundaries, firmware/software bill of materials, owner and supported versions. Review supplier risk, vulnerabilities, provenance and update obligations.
- Segment zones and conduits: separate enterprise orchestration, OT robot network, safety-related communications and remote support as determined by approved architecture. A firewall or ROS namespace alone is not authorization. Restrict bridging and egress; authenticate endpoints, messages and operator identities. Use ROS 2/DDS security only as part of assessed configuration with tested permissions; it is not a safety mechanism.
- Use least privilege/service identities, approved task APIs, authorization on destination/task transitions, anti-replay/idempotence, controlled real-time deadlines, certificate/secret lifecycle. No arbitrary LLM/MCP tool-to-command access. LLM may draft a reviewed maintenance report from authorized Volume 08 evidence, not execute robot commands.
- Store raw camera/worker footage, sensor trajectory and plant/map data in approved restricted locations. Consider labor/privacy obligations, retention, redaction, consent where applicable, vendor/cloud transfer restrictions. Prefer edge feature processing when useful. No protected logs or site maps in this public handbook.
- Build signed versioned releases and approved artifacts, perform dependency and image review, controlled offline patch/testing and recovery. Test restored data integrity and actual compatibility. Use security monitoring appropriate to availability and deterministic timing; never indiscriminately scan an operational network or change configuration without OT authorization.
- Incident roles: OT security owns investigation, safety/EHS owns hazard-response acceptance, operations owns dispatch, integrator/controls owns validated repair and test plan, quality owns traceability. Preserve evidence without exposing private data. Do not deliberately interfere with equipment or bypass protections to investigate.

## 7. Business outcomes and ROI — hypothetical worksheet

Suppose a fictional materials operation has 240 eligible moves/day, 250 operating days, 3 minutes manual handling travel per move; after an approved pilot, assume 65% suitable for robot-assisted delivery and 1 minute net operator time saved per adopted move after handling/review/wait. These are invented planning assumptions, not results. Benefit hours=240×250×.65×1/60=650 hours/year; at $45 loaded opportunity cost/hour, $29,250 annual capacity value. If measured line-starvation reduction is separately attributable to the intervention, assume 18 recovered line hours/year × $1,200 contribution margin/hour = $21,600 (not revenue or savings guarantee; avoid double counting). Total hypothetical $50,850/year. Illustrative annual operations/maintenance/energy/IT cost $16,000 and approved one-time systems integration and equipment cost $90,000. Net recurring benefit $34,850; simple payback ≈2.58 years; first-year simple ROI ($50,850−$16,000−$90,000)/($106,000)≈−52.0%. Present downside and upside. At only 30% adoption and no line improvement, capacity value 300 h×$45=$13,500 < recurring cost, no payback under these assumptions.

Measure real demand/process baseline, load/unload, charging/queue, maintenance, route availability, labor reassignment not actual layoffs/savings unless verified, quality, availability and human intervention. Other costs: safety engineering, site integration, environmental controls, vendor/service SLA, training, network, spares, lifecycle and security, inspections, downtime and revalidation. Use NPV, sensitivity and TCO (see [Volume 13](../../chapters/13-business-leadership/README.md)) for decision. A safety acceptance gate is independent; financial benefits cannot substitute for mitigations or assurance.

| Option | Why consider | Principal-engineer questions |
|---|---|---|
| Change workflow/layout first | Reduce distance, eliminate unnecessary transfer | Can we meet throughput without extra machinery and risk? |
| Vendor-integrated industrial system | Mature support, application engineering, validated components | What exact application/limits, integration responsibility, validation, SLA, spare parts and lifecycle? |
| Custom research/engineering module | Unique perception or planning need | Can it demonstrably outperform baseline, integrate without overriding protected control and be maintained? |
| Partner/integrator | Application/site and legacy expertise | Who signs acceptance and owns the safety functions, data, code, calibration, support and MOC? |

A principal engineer should translate the proposal into a decision executives can understand: current wait/labor, eligible volume, constraints, counterfactual, pilot scope, risks/evidence, responsible owner, costs, fallback and exit criteria. Mentor engineers to document failure modes and reproduce analysis. Treat an infeasible route or abstention as an honest result, not an engineering embarrassment.

[Return to Volume 09](README.md) · [ROS 2 and deployment](ros2-and-deployment.md)
