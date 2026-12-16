"""Reproduce automatic routing and photo checks on the original held-out files."""
from collections import Counter
from hashlib import sha256
import numpy as np
from config.config import EXTRACTED, UPLOAD_FORMATS, MAX_UPLOAD, VERSIONS, configure_tensorflow
from config.images import decode_image,image_quality
from config.io import read_json,write_json
from src.severity.severity_estimator import analyze_severity
from src.training.refit import ROOT,manifest
from src.training.model_builder import inference_model
from src.prediction.confidence_handler import assess
from src.training.train import predict_batches


def audit():
    tf=configure_tensorflow()
    cases=[]
    images=[]
    for row in read_json(manifest)["records"]:
        if row["split"]!="test": continue
        result=dict(truth=row["label"],source=row["dataset"],path=row["path"])
        cases.append(result)
        raw=(EXTRACTED/row["dataset"]/row["path"]).read_bytes()
        assert sha256(raw).hexdigest()==row["sha256"]
        if len(raw)>MAX_UPLOAD:
            result["stop"]="upload_limit"
            continue
        try:
            img,_=decode_image(raw,UPLOAD_FORMATS)
        except ValueError:
            result["stop"]="unsupported_upload"
            continue
        issues=image_quality(img)["issues"]
        if issues or analyze_severity(img).get("reason")=="leaf_region_unreliable":
            result["stop"]=issues[0] if issues else "leaf_presence_uncertain"
            continue
        result["index"]=len(images)
        images.append(np.asarray(img.resize((224,224)),dtype=np.uint8))
    def classify(version,subset,key):
        if not subset:return
        folder=VERSIONS/version
        meta=read_json(folder/"model.json")
        model=inference_model(tf,tf.keras.models.load_model(folder/"classifier.keras",compile=False))
        ds=tf.data.Dataset.from_tensor_slices((np.stack([images[r["index"]] for r in subset]),np.arange(len(subset))))
        logits,features,_=predict_batches(model,ds.batch(4).map(lambda x,y:(tf.cast(x,tf.float32),y)))
        for r,z,x in zip(subset,logits,features):
            top,conf,_,reasons,_=assess(z,x,meta["calibration"])
            r[key]=None if reasons else meta["labels"][top]
            r[key+"_reasons"]=reasons
            r[key+"_confidence"]=conf
        del model
        tf.keras.backend.clear_session()
        print(version,len(subset),flush=True)
    classify("crop-router-001",[r for r in cases if "index" in r],"route")
    for crop in ["maize","rice","wheat"]:
        routed=[r for r in cases if r.get("route")==crop]
        for key,suffix in (("old","cpu-001"),("new","refit-002")):
            classify(crop+"-"+suffix,routed,key)
        write_json(ROOT/"originals.json",cases)
    for crop in ["maize","rice","wheat"]:
        rows=[r for r in cases if r["truth"].startswith(crop+"::")]
        for key in ("old","new"):
            print(crop,key,Counter(r.get("stop") or ("router" if not r.get("route") else
                "abstain" if not r[key] else "correct" if r[key]==r["truth"] else "wrong") for r in rows))


if __name__=="__main__":
    audit()
