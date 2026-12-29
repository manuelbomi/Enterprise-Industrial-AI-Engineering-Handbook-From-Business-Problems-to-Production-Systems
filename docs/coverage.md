# Coverage and verification status

The original conversation is represented by the six problem families, 13 chapters, six structured business cases, the supplied SVG and the specialist recipes. This is a consolidated handbook, not a verbatim transcript. Original chat-rendered graphics other than the supplied SVG are not available as image files; the chapter SVGs are new reference diagrams.

| Area | Status |
|---|---|
| Six structured ML cases | Six standalone projects and shared comparisons locally executed; [evidence](../reports/volume-01-02-validation.md) |
| Statistics, FFT, hydraulic physics | Local synthetic execution; advanced statistical examples in [Volume 01B](../chapters/01-statistics/advanced-labs.md) |
| Croston, SBA, TSB, ETS/SARIMA, global XGB and uncertainty | Rolling execution and inventory simulation; [Volume 06 evidence](../reports/volume-06-validation.md) |
| DeepAR, N-HiTS, TFT, Darts, Prophet, StatsForecast | Actual CPU experiments on synthetic panel; no real ERP/production integration |
| LP/MILP, CP-SAT, sourcing, transport/routing, workforce, maintenance, stochastic/robust/CVaR, SimPy and toy MPC | Actual local experiments and independent audits; [Volume 07 evidence](../reports/volume-07-validation.md). No real ERP/MES or controls |
| LSTM, GRU, 1D CNN, TCN, dense/sequence AE | Local synthetic model comparisons, separate PyTorch/Keras; [evidence](../reports/volume-03-05-validation.md) |
| OpenCV, TorchVision and U-Net | Local synthetic calibration, classification, shape/mask and box comparison |
| RAG, LLM/VLM, embeddings, agents, MCP | Local synthetic retrieval, exact citation gate, actual scratch HF/PEFT/SentenceTransformer/FAISS, LangGraph/stdin-out MCP and FastAPI; [evidence](../reports/volume-08-validation.md) |
| Robotics, sensor fusion, mapping/SLAM, planning, fleet and fault logic | Local synthetic numerical demos, real passive MuJoCo and offline ROS2 Jazzy CDR bag; [evidence](../reports/volume-09-validation.md); independent qualified site safety still required |
| Enterprise data engineering | Executed contracts/Avro, SQL/Parquet/DuckDB, bitemporal features, transactional local CDC/stream/edge, actual Delta/Iceberg, Spark/Scala and Flink, quality, publication and restore; [evidence](../reports/volume-10-validation.md). Broker, managed/cloud and actual OT integration reference only |
| Portable inference and serving | Actual ONNX/ORT/OpenVINO CPU, LiteRT FP32/raw and normalized INT8, local PyTorch CPU timing, camera fixture, signed ASGI; [evidence](../reports/volume-11-validation.md). TensorRT/DeepStream/Triton server/KServe/cloud/containers are reference recipes |
| Specialist vision and robotics runtime | Optional recipes; synthetic YOLO/COCO export executed, full specialist runtimes not integration-tested |
| Enterprise leadership, governance and ROI | Reference guidance |

Corrections to earlier discussion: the Croston example yields 3.7375 and SBA 3.36375. The production MILP optimum is 15 and 30 units, $285,000 margin. For the two-job welding/painting/assembly example, B-first gives a 15-hour schedule rather than the previously stated 16-hour optimum.

Future work: real public dataset adapters, full temporal backtests, calibrated probability APIs, complete ROS2 simulation, GPU runtime benchmarking, managed cloud integration, deployment security tests and dependency locks. No claims of production readiness or exhaustive coverage of every earlier code line.

Volume 12 expanded: [MLOps / DevSecOps / LLMOps](../projects/mlops/README.md), [local evidence](../reports/volume-12-validation.md). Optional vendor tools remain reference-only.

Volume 13 expanded: [business strategy and principal engineering](../projects/principal_engineering/README.md), [local evidence](../reports/volume-13-validation.md). Financial and pilot outputs synthetic, not real operating outcomes.

Volume 14 expanded: [seven local capstone slices](../projects/capstones/README.md), [validation](../reports/volume-14-validation.md). Actual external business interfaces and field qualification remain future integrations.

Volume 15 expanded: [architecture and troubleshooting](../projects/field_reference/README.md), [local evidence](../reports/volume-15-validation.md). The 15-volume learning roadmap now has expanded content throughout; full vendor/platform and field validation still remain.
