"""TensorFlow-only conversion process; no PyTorch/ORT import required.

Weights come from the locally trained fixture, not an external checkpoint.
Separate conversion and runtime environments avoid native dependency clashes.
"""
import argparse
from pathlib import Path
import numpy as np

def convert(weights,output):
    import tensorflow as tf
    with np.load(weights,allow_pickle=False) as a:
        mean=tf.constant(a["mean"]);scale=tf.constant(a["scale"])
        matrices=[tf.constant(a[f"w{i}"].T) for i in (0,2,4)]
        biases=[tf.constant(a[f"b{i}"]) for i in (0,2,4)]
        calibration=a["calibration"].copy()
    class Model(tf.Module):
        def __init__(self, normalized=False):
            super().__init__()
            self.normalized=normalized
        @tf.function(input_signature=[tf.TensorSpec([None,4],tf.float32,name="telemetry")])
        def serve(self,raw):
            h=raw if self.normalized else (raw-mean)/scale
            for i,(w,b) in enumerate(zip(matrices,biases)):
                h=tf.matmul(h,w)+b
                if i<2: h=tf.nn.relu(h)
            return tf.sigmoid(h)
    def converter(model):
        return tf.lite.TFLiteConverter.from_concrete_functions([model.serve.get_concrete_function()],model)
    output.mkdir(parents=True,exist_ok=True)
    (output/"fp32.tflite").write_bytes(converter(Model()).convert())
    # Compare raw INT8 to a distinct, versioned normalized-input contract.
    # All feature normalization parameters were fitted on training data only.
    # The representative dataset and inference path must use the same transform.
    for normalized,name in ((False,"int8"),(True,"int8_normalized")):
        model=Model(normalized)
        c=converter(model)
        c.optimizations=[tf.lite.Optimize.DEFAULT]
        representative_rows=((calibration-mean.numpy())/scale.numpy()
                             if normalized else calibration)
        def representative():
            for row in representative_rows: yield [row.reshape(1,4)]
        c.representative_dataset=representative
        c.target_spec.supported_ops=[tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        c.inference_input_type=tf.int8;c.inference_output_type=tf.int8
        (output/f"{name}.tflite").write_bytes(c.convert())
    print(tf.__version__)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("weights",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();convert(a.weights,a.output)
