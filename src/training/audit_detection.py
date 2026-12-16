"""Replay the local scan decisions on the verified test originals without storing cases."""
from collections import Counter
from hashlib import sha256

import numpy as np
from config.config import EXTRACTED, REPORTS, UPLOAD_FORMATS, MAX_UPLOAD, VERSIONS, configure_tensorflow
from config.io import read_json,write_json
from config.images import image_quality, decode_image
from src.prediction.confidence_handler import assess
from src.prediction.leaf_check import narrow_blade
from src.prediction.confirmation import confirmed
from src.severity.severity_estimator import analyze_severity
from src.training.cache_features import manifest
from src.training.model_builder import inference_model
from src.training.train import predict_batches


def audit():
    cases = []
    images = []
    observations = read_json(manifest)["records"]
    for row in observations:
        if row["split"] != "test":
            continue
        raw = (EXTRACTED / row["dataset"] / row["path"]).read_bytes()
        assert sha256(raw).hexdigest() == row["sha256"]
        r = dict(truth=row["label"], source=row["dataset"], path=row["path"])
        cases.append(r)
        try:
            if len(raw)>MAX_UPLOAD:
                raise ValueError("oversize")
            image,_=decode_image(raw,UPLOAD_FORMATS)
        except ValueError:
            r["reason"]="upload"
            continue
        if image_quality(image)["issues"]:
            r["reason"]="quality"
            continue
        if analyze_severity(image).get("reason")=="leaf_region_unreliable":
            if not narrow_blade(image):
                r["reason"]="leaf"
                continue
            r["thin"]=True
        r["index"]=len(images)
        images.append(np.asarray(image.resize((224,224)),dtype=np.float32))
    tf=configure_tensorflow()
    for scope in ("router","maize","rice","wheat"):
        rows=[r for r in cases if "index" in r and (scope=="router" or r.get("crop")==scope)]
        version="crop-router-001" if scope=="router" else scope+"-cpu-001"
        meta=read_json(VERSIONS/version/"model.json")
        model=inference_model(tf,tf.keras.models.load_model(VERSIONS/version/"classifier.keras",compile=False))
        ds=tf.data.Dataset.from_tensor_slices((np.stack([images[r["index"]] for r in rows]),np.arange(len(rows))))
        outputs,features,_=predict_batches(model,ds.batch(4))
        for r,z,x in zip(rows,outputs,features):
            top,score,_,reasons,_=assess(z,x,meta["calibration"])
            label=meta["labels"][top]
            if reasons:
                r["reason"]=scope+" "+",".join(reasons)
            elif scope=="router":
                r["crop"]=label
            else:
                r["primary"]=label
                if (r.get("thin") or label.endswith("::healthy")) and not confirmed(VERSIONS,scope+"-refit-002",meta,x,label):
                    r["reason"]="healthy_unconfirmed" if label.endswith("::healthy") else "leaf_presence_uncertain"
                else:
                    r["returned"]=label
        del model
        tf.keras.backend.clear_session()
        print(scope,len(rows),flush=True)
    for r in cases:
        if not r.get("thin") and r.get("primary"):
            r["before"]=r["primary"]
    for k in ("before","returned"):
        for crop in ("rice","maize","wheat","all"):
            subset=[r for r in cases if crop=="all" or r["truth"].startswith(crop+"::")]
            print(k,crop,Counter("unknown" if not r.get(k) else "correct" if r[k]==r["truth"] else "wrong"
                                 for r in subset), "false healthy",sum(r.get(k,"").endswith("::healthy")
                                 and r[k]!=r["truth"] for r in subset))
    write_json(REPORTS/"audit-reviewed.json",cases)


if __name__=="__main__":
    audit()
