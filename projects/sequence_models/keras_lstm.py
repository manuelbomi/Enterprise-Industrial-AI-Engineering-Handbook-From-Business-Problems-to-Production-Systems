"""TensorFlow/Keras counterpart on the same four fleet partitions.

Separate environment recommended; no accelerators or remote services.
Run: python -m projects.sequence_models.keras_lstm
"""
import json
import time
import numpy as np
import tensorflow as tf
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from projects.sequence_models.data import generate, windows, normalize
from projects.structured_ml.common import select_policy, decision_value


def run():
    tf.config.threading.set_inter_op_parallelism_threads(2)
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.keras.utils.set_random_seed(42)
    folds=windows(*generate())
    xs,_,_=normalize(folds)
    ys=[f[1] for f in folds]
    train,tune,policy,test=xs
    y_train,y_tune,y_policy,y_test=ys
    # Same [batch,time,channel] layout as PyTorch recurrent input.
    model=tf.keras.Sequential([tf.keras.Input(shape=(24,4)),
                               tf.keras.layers.LSTM(24),
                               tf.keras.layers.Dense(1)])
    model.compile(optimizer=tf.keras.optimizers.Adam(.003),
                  loss=tf.keras.losses.BinaryCrossentropy(from_logits=True))
    def predict(x):
        return tf.math.sigmoid(model(x,training=False)).numpy().ravel()

    rng=np.random.default_rng(42)
    best_ap,best_weights,best_epoch=-1.,None,0
    start=time.perf_counter()
    for epoch in range(10):
        # Explicit minibatches avoid hidden tf.data worker requirements.
        order=rng.permutation(len(train))
        for i in range(0,len(order),64):
            idx=order[i:i+64]
            model.train_on_batch(train[idx],y_train[idx].astype(np.float32).reshape(-1,1))
        ap=average_precision_score(y_tune,predict(tune))
        if ap>best_ap:
            best_ap,best_weights,best_epoch=ap,model.get_weights(),epoch+1
    model.set_weights(best_weights)
    elapsed=time.perf_counter()-start
    threshold=select_policy(y_policy,predict(policy),250,8000,.6)
    p=predict(test)
    alert=p>=threshold
    tp=(alert & (y_test==1)).sum()
    return {"synthetic":True,"model":"Keras_LSTM","fold_sizes":[len(y) for y in ys],
            "AP":float(average_precision_score(y_test,p)),"ROC_AUC":float(roc_auc_score(y_test,p)),
            "raw_Brier":float(brier_score_loss(y_test,p)),"threshold":threshold,
            "precision":float(tp/max(1,alert.sum())),"recall":float(tp/y_test.sum()),
            "scenario_row_value":decision_value(y_test,p,threshold,250,8000,.6),
            "best_epoch":best_epoch,"fit_seconds":elapsed,"tensorflow_version":tf.__version__}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
