"""Cache immutable Keras outputs for a paired CPU experiment."""
import os
from hashlib import sha256
import numpy as np
from config.config import VERSIONS, PROCESSED, MODELS, configure_tensorflow
from config.io import read_json
from src.training.data import dataset, records_for
from src.training.model_builder import inference_model
from src.training.train import predict_batches

manifest = PROCESSED / "data-001/manifest.json"
cache = MODELS / "checkpoints" / "refit-002"


def extract():
    data = read_json(manifest)
    fingerprint = sha256(manifest.read_bytes()).hexdigest()
    groups = {}
    for row in data["records"]:
        if groups.setdefault(row["group"],row["split"]) != row["split"]:
            raise ValueError("Overlapping groups")
    cache.mkdir(exist_ok=True, parents=True)
    tf = configure_tensorflow()
    for crop in ("maize","rice","wheat"):
        folder = VERSIONS / (crop+"-cpu-001")
        meta = read_json(folder/"model.json")
        report = read_json(folder/"evaluation.json")
        modelpath = folder/"classifier.keras"
        digest = sha256(modelpath.read_bytes()).hexdigest()
        if digest != report["model_sha256"] or fingerprint != meta["manifest_sha256"]:
            raise ValueError("Changed model or manifest")
        model = inference_model(tf,tf.keras.models.load_model(modelpath,compile=False))
        for part in ("train","validation","test"):
            labels,rows = records_for(data,part,crop)
            dest = cache/f"{crop}-{part}.npz"
            if dest.exists():
                with np.load(dest) as saved:
                    if saved["manifest"]==fingerprint and saved["model"]==digest:
                        continue
            logits,features,y = predict_batches(model,dataset(tf,manifest,rows,labels,4))
            tmp=dest.with_suffix(".partial.npz")
            np.savez(tmp,manifest=fingerprint,model=digest,logits=logits,x=features,y=y)
            os.replace(tmp,dest)
            print(crop,part,len(y),flush=True)
        del model
        tf.keras.backend.clear_session()

if __name__ == "__main__":
    extract()
