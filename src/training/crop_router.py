"""Fit the optional local crop selector on frozen MobileNetV2 features."""
from hashlib import sha256
import os
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from config.config import MODELS, PROCESSED, REPORTS, VERSIONS, configure_tensorflow
from config.io import read_json, write_json
from src.training.data import dataset
from src.training.train import predict_batches
from src.prediction.confidence_handler import calibrate, assess


def train():
    os.environ["KERAS_HOME"] = str(MODELS / ".keras-cache")
    tf = configure_tensorflow()
    manifest = PROCESSED / "data-001/manifest.json"
    data = read_json(manifest)
    version = "crop-router-001"
    out = VERSIONS / version
    if out.exists():
        raise ValueError("Use a new router version.")
    labels = sorted({v["crop"].lower() for v in data["classes"].values()})
    rgb = tf.keras.Input((224,224,3))
    base = tf.keras.applications.MobileNetV2(include_top=False, pooling="avg", input_shape=(224,224,3))
    base.trainable = False
    features = base(tf.keras.layers.Rescaling(1/127.5, offset=-1)(rgb), training=False)
    embedding = tf.keras.layers.Activation("linear", name="embedding")(features)
    encoder = tf.keras.Model(rgb, [embedding,embedding])
    def encode(split):
        rows = [dict(r,label=data["classes"][r["label"]]["crop"].lower())
                for r in data["records"] if r["split"] == split]
        _, x, y = predict_batches(encoder, dataset(tf,manifest,rows,labels,12))
        print(split,len(y),flush=True)
        return x,y
    x,y = encode("train")
    clf = LogisticRegression(class_weight="balanced",max_iter=600).fit(x,y)
    head = tf.keras.layers.Dense(len(labels))
    model = tf.keras.Model(rgb,head(embedding))
    head.set_weights([clf.coef_.T,clf.intercept_])
    val,vy = encode("validation")
    cal = calibrate(x,y,head(val).numpy(),val,vy,min_precision=.95,min_confidence=.75)
    test,ty = encode("test")
    logits = head(test).numpy()
    pred = logits.argmax(1)
    ok = np.array([not assess(a,b,cal)[3] for a,b in zip(logits,test)])
    report = dict(metrics=classification_report(ty,pred,target_names=labels,output_dict=True,zero_division=0),
                  confusion_matrix=confusion_matrix(ty,pred).tolist(),labels=labels,
                  accepted=int(ok.sum()),coverage=float(ok.mean()),
                  accepted_accuracy=float((pred[ok]==ty[ok]).mean()) if ok.any() else None)
    out.mkdir()
    model.save(out/"classifier.keras")
    write_json(out/"model.json",dict(version=version,labels=labels,calibration=cal,
                manifest_sha256=sha256(manifest.read_bytes()).hexdigest()))
    write_json(REPORTS/"crop-router.json",report)
    print(report)

if __name__ == "__main__":
    train()
