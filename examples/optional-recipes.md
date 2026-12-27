# Specialist framework recipes

These are independent starter snippets, not a single executable notebook. Install the named framework in a separate environment and consult its release documentation. Inputs named below are prerequisites, not bundled datasets. No external model downloads or cloud resources were exercised in the local tests.

## Vision

For YOLO and RT-DETR, prepare a YOLO-format dataset YAML with train/val/test image paths and class names; annotate bounding boxes for bolts, cracks and connectors. COCO pretrained models do not know your industrial classes.

```python
from ultralytics import YOLO, RTDETR
model = YOLO('yolo11n.pt')
model.train(data='assembly.yaml', epochs=50, imgsz=640)
model.export(format='onnx')
detector = RTDETR('rtdetr-l.pt')
detector.train(data='assembly.yaml', epochs=50, imgsz=640, batch=4)
```

TorchVision transfer learning: ImageFolder with good/defective folders, pretrained transforms, separate validation and test.

```python
from torchvision.models import resnet18, ResNet18_Weights
from torch import nn
weights = ResNet18_Weights.DEFAULT
model = resnet18(weights=weights)
for p in model.parameters(): p.requires_grad = False
model.fc = nn.Linear(model.fc.in_features, 2)
transform = weights.transforms()
```

MMDetection: use a release-compatible Mask R-CNN COCO config, replace class metadata and both box/mask head class counts, set train/validation annotations and pretrained checkpoint. Run `python tools/train.py configs/industrial_mask_rcnn.py` after creating that config. Use calibrated pixel area only for planar surfaces. For camera calibration collect checkerboard views, refine corners with OpenCV and use `calibrateCamera`; intrinsics alone do not establish dimensional scale.

Anomalib 2.x-style recipe: supply `inspection/train/good`, `inspection/test/good`, `inspection/test/defective` and reserve a separate final test set. EfficientAD may require auxiliary natural-image data and release-specific transforms.

```python
from anomalib.data import Folder
from anomalib.models import Patchcore, EfficientAd
from anomalib.engine import Engine
data = Folder(name='inspection', root='inspection', normal_dir='train/good', abnormal_dir='test/defective', normal_test_dir='test/good', train_batch_size=1, eval_batch_size=1)
engine = Engine(max_epochs=1)
engine.fit(model=Patchcore(coreset_sampling_ratio=.1), datamodule=data)
# Separate run for teacher/student model:
Engine(max_epochs=50).fit(model=EfficientAd(), datamodule=data)
```

PatchCore stores normal pretrained patch embeddings and measures nearest-neighbor distances; EfficientAD learns student/teacher discrepancy plus global reconstruction. Neither score is a calibrated failure probability. Use MVTec AD, LOCO, VisA, KolektorSDD or NEU datasets subject to their terms. TAO: choose a supported pretrained architecture, prepare its release-specific spec and run `tao model dino --help` before training/exporting. Check licensing for pretrained weights and Ultralytics commercial deployments.

## Sequence models and forecasting

TensorFlow/Keras motor classifier, input 256 samples × 3 channels:

```python
import tensorflow as tf
m = tf.keras.Sequential([tf.keras.Input((256,3)),tf.keras.layers.Conv1D(32,7,activation='relu'),tf.keras.layers.MaxPooling1D(2),tf.keras.layers.Conv1D(64,5,activation='relu'),tf.keras.layers.GlobalAveragePooling1D(),tf.keras.layers.Dense(1,activation='sigmoid')])
m.compile(optimizer='adam',loss='binary_crossentropy')
# m.fit(X_train, y_train, validation_data=(X_val,y_val))
# converter = tf.lite.TFLiteConverter.from_keras_model(m)
# open('motor.tflite','wb').write(converter.convert())
```

GRU is a simpler recurrent alternative; TCN uses dilated causal convolution. RUL regression needs censored lifetime handling; XGBoost AFT supports lower/upper label bounds, with infinity for right censoring. Use NASA C-MAPSS, UCI hydraulic condition monitoring and CWRU bearing data. Compare against persistence, logistic regression, isolation forest and boosted lag features.

NeuralForecast N-HiTS: `df` must have unique_id, ds, y, monthly observations and sufficient history.

```python
from neuralforecast import NeuralForecast
from neuralforecast.models import NHITS
nf = NeuralForecast(models=[NHITS(h=12,input_size=48,max_steps=500,n_pool_kernel_size=[4,2,1],n_freq_downsample=[4,2,1])],freq='MS')
# nf.fit(df=train_df,val_size=12)
# forecast = nf.predict()
```

GluonTS DeepAR: prepare ListDataset entries with start and target, train on history excluding final test horizon. Student-t is continuous; use count distributions where justified.

```python
from gluonts.torch.model.deepar import DeepAREstimator
estimator=DeepAREstimator(freq='M',prediction_length=12,context_length=36,num_layers=2,hidden_size=64,trainer_kwargs={'max_epochs':20})
# predictor=estimator.train(training_data)
# samples = next(predictor.predict(test_context)).samples
# lead_time_demand = samples[:,:3].sum(axis=1)
```

TFT: use PyTorch Forecasting TimeSeriesDataSet with group IDs, static category, known future month/maintenance, unknown demand/utilization; fit GroupNormalizer on training only. Hold out final 12 months and use a separate validation period.

```python
from pytorch_forecasting import TemporalFusionTransformer
from pytorch_forecasting.metrics import QuantileLoss
# model=TemporalFusionTransformer.from_dataset(training_dataset,
#     hidden_size=32,attention_head_size=4,output_size=3,
#     loss=QuantileLoss([.1,.5,.9]),learning_rate=.001)
# lightning.Trainer(max_epochs=20,gradient_clip_val=.1).fit(model,train_loader,val_loader)
```

Darts: compare NaiveSeasonal, ExponentialSmoothing, XGBModel and NBEATSModel on identical rolling origins. StatsForecast provides CrostonClassic, CrostonSBA, TSB and AutoETS. Demand zeros caused by stockouts are censored demand, not necessarily true zeros. Use M5/M4 or Monash datasets. Evaluate WAPE, MASE, bias, pinball loss and interval coverage; optimize inventory with lead-time demand trajectories and service costs, not just point forecasts.

## Optimization

Gurobi and OR-Tools alternatives to SciPy MILP. CP-SAT job shop: create interval variables for each welding, painting and assembly task; enforce precedence and AddNoOverlap per machine; minimize maximum completion time. Jobs A=(4,3,5), B=(3,2,4) have a feasible 15-hour B-first schedule. For inventory allocation use integer quantities, budget and capacity constraints, and service floors. For uncertain demand use scenarios or robust optimization.

## LLM, VLM and RAG

Retrieve only authorized manuals; separate untrusted document text from instructions. The following local retrieval snippet is deliberately small.

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
manuals=['Inspect hydraulic filters according to approved procedure.','Verify electrical connector seating.']
v=TfidfVectorizer(); index=v.fit_transform(manuals)
query=v.transform(['hydraulic filter inspection'])
print(manuals[cosine_similarity(query,index).argmax()])
```

Replace TF-IDF with SentenceTransformer embeddings and a governed vector index if retrieval evaluation supports it. A language model can explain a risk score using retrieved passages, but must not invent the score. Use structured output schemas, citations, abstention, prompt-injection tests and tool authorization. Hugging Face Qwen2.5-VL or LLaVA can process service photos; use the model's documented processor/chat template and validate visible findings. A hosted VLM example (requires credentials, approved image and permitted data transfer):

```python
import base64
from openai import OpenAI
# Set OPENAI_API_KEY securely; select a supported vision-capable model.
image=base64.b64encode(open('approved_component.jpg','rb').read()).decode()
response=OpenAI().responses.create(model='gpt-4o',input=[{'role':'user','content':[{'type':'input_text','text':'Describe visible damage only. State uncertainty; do not certify safety.'},{'type':'input_image','image_url':'data:image/jpeg;base64,'+image}]}])
print(response.output_text)
```

## Data engineering

Spark event-time aggregation (requires streaming DataFrame with event_time, asset_id, pressure_bar):

```python
from pyspark.sql import functions as F
# features = events.withWatermark('event_time','10 minutes').groupBy(
#     F.window('event_time','1 minute'),'asset_id').agg(F.avg('pressure_bar').alias('pressure_mean'))
```

Use Kafka for durable event transport, Flink for stateful low-latency windows and FFT feature extraction, Spark for lakehouse batch/stream processing, Snowflake for governed warehouse analytics. AWS IoT/Greengrass and Azure IoT/Event Hubs are alternative integration patterns. Use object storage, private networking, managed identity, secrets management and per-tenant access policies. SQL example in data-platform.sql.

## Serving and edge

Export a trained PyTorch model in eval mode with representative input and verify numerical parity:

```python
import torch
# torch.onnx.export(model.eval(),example,'model.onnx',opset_version=17,
#                   input_names=['telemetry'],output_names=['score'])
import onnxruntime as ort
# session=ort.InferenceSession('model.onnx',providers=['CPUExecutionProvider'])
# score=session.run(None,{'telemetry':example.numpy()})
```

OpenVINO: `ov.Core().compile_model(ov.convert_model('model.onnx'),'CPU')`. TensorRT: `trtexec --onnx=model.onnx --saveEngine=model.engine --fp16` (dynamic shapes require profiles). Benchmark accuracy after quantization and p95 end-to-end latency. TensorRT engines may be hardware-specific. LiteRT: use representative training samples for INT8 calibration and respect input/output scale and zero point. DeepStream: RTSP/GigE acquisition → decode → nvstreammux → nvinfer → tracker → event broker; custom YOLO parser and model config required. Use triggered OpenCV inspection for single precision cameras rather than forcing a video pipeline.

Triton repository layout: `model_repository/hydraulic/1/model.onnx` and `model_repository/hydraulic/config.pbtxt`. Set backend onnxruntime, correct input/output names, types and shapes, batch settings and CPU/GPU instances. KServe manages Kubernetes InferenceService lifecycle with compatible ServingRuntime, storage credentials and networking. Do not assume raw ONNX layout works for every runtime. For nightly forecasts use batch jobs rather than a permanent serving cluster.

## MLflow and monitoring

```python
import mlflow
# with mlflow.start_run():
#     mlflow.log_param('data_contract','v1')
#     mlflow.log_metric('average_precision', measured_ap)
#     mlflow.log_artifact('model.onnx')
```

Register the model using its framework flavor, capture input/output signature, version the data and code, assign candidate/champion aliases only after acceptance. An alias is not an authorization boundary. Track drift, calibration, missing inputs, latency, false alerts per asset-month, cost and delayed outcomes. Trigger retraining on validated degradation or schedule; require evaluation before promotion. Use shadow/canary and rollback.

## Robotics

ROS 2 perception node sketch (requires ROS2 environment, cv_bridge, sensor_msgs and an installed model):

```python
# In a rclpy Node constructor:
# self.sub=self.create_subscription(Image,'/camera/image_raw',self.callback,qos_profile_sensor_data)
# In callback:
# frame=self.bridge.imgmsg_to_cv2(msg,desired_encoding='bgr8')
# detections=self.model(frame)
# Publish timestamped vision_msgs detections with frame_id.
```

Fuse wheel odometry and IMU via robot_localization EKF with correct frames, covariance and timestamps. Nav2 handles navigation; independent safety-rated hardware handles emergency stops. Use Gazebo or KITTI for learning, not safety certification.

## Documentation starting points

- https://scikit-learn.org/stable/ ; https://pytorch.org/docs/stable/ ; https://www.tensorflow.org/
- https://docs.ultralytics.com/ ; https://anomalib.readthedocs.io/ ; https://mmdetection.readthedocs.io/
- https://nixtlaverse.nixtla.io/ ; https://ts.gluon.ai/ ; https://pytorch-forecasting.readthedocs.io/
- https://onnxruntime.ai/ ; https://docs.nvidia.com/ ; https://docs.openvino.ai/ ; https://kserve.github.io/website/
- https://mlflow.org/docs/latest/ ; https://docs.ros.org/ ; https://spark.apache.org/docs/latest/
