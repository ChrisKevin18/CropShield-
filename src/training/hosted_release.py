"""Prepare a pinned LiteRT release from existing evaluated models."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np

from config.config import MODELS, PROCESSED, VERSIONS, configure_tensorflow
from config.io import read_json, safe_id
from src.prediction.confidence_handler import assess
from src.prediction.mobile_predict import lite_interpreter


def export_router(version, destination):
    from src.training.model_builder import inference_model
    from PIL import Image

    meta = read_json(VERSIONS/version/"model.json")
    tf = configure_tensorflow()
    model = inference_model(tf, tf.keras.models.load_model(VERSIONS/version/"classifier.keras",compile=False))
    def serve(rgb):
        logits, embedding = model(rgb, training=False)
        return {"logits":logits,"embedding":embedding}
    archive = tf.keras.export.ExportArchive()
    archive.track(model)
    archive.add_endpoint("serving_default",serve,
        input_signature=[tf.TensorSpec([1,224,224,3], tf.float32, name="rgb")])
    with tempfile.TemporaryDirectory() as temp:
        archive.write_out(temp,verbose=False)
        data=tf.lite.TFLiteConverter.from_saved_model(temp).convert()
    interpreter=lite_interpreter(tf,model_content=data,num_threads=1)
    runner=interpreter.get_signature_runner("serving_default")
    manifest=PROCESSED/"data-001"/"manifest.json"
    if sha256(manifest.read_bytes()).hexdigest()!=meta["manifest_sha256"]:
        raise ValueError("Router validation manifest does not match.")
    rows=read_json(manifest)["records"]
    samples=0
    for crop in meta["labels"]:
        subset=[r for r in rows if r["split"]=="validation" and r["label"].startswith(crop+"::")][:12]
        if len(subset)!=12:
            raise ValueError("Insufficient router parity examples.")
        for row in subset:
            path=manifest.parent/row["image"]
            if sha256(path.read_bytes()).hexdigest()!=row["processed_sha256"]:
                raise ValueError("Validation image digest mismatch.")
            with Image.open(path) as image:
                rgb=np.array(image,dtype=np.float32)[None,...]
            reference=serve(rgb)
            lite=runner(rgb=rgb)
            expected=assess(reference["logits"].numpy()[0],reference["embedding"].numpy()[0],meta["calibration"])
            observed=assess(lite["logits"][0],lite["embedding"][0],meta["calibration"])
            if (expected[0],bool(expected[3]))!=(observed[0],bool(observed[3])) or not all(
                np.allclose(lite[key],reference[key].numpy(),atol=.002,rtol=.001) for key in reference
            ):
                raise ValueError("Router Lite parity failed.")
            samples+=1
    destination.write_bytes(data)
    return meta,samples


def build(output, versions, router):
    output.mkdir(parents=True)
    manifest={"architecture":"crop_specific","models":versions,"selector":router,
              "crops":sorted(versions),"artifacts":{}}
    for scope, version in versions.items():
        folder=MODELS/"tensorflow_lite"/safe_id(version)
        data=folder/"classifier.tflite"
        meta=read_json(folder/"model.json")
        parity=read_json(folder/"parity.json")
        digest=sha256(data.read_bytes()).hexdigest()
        if (meta["scope"]!=scope or meta["version"]!=version or parity["mobile_sha256"]!=digest
                or not parity["all_top_classes_and_acceptance_match"] or parity["samples"]<1):
            raise ValueError(f"Invalid evaluated export: {version}")
        shutil.copyfile(data,output/(version+".tflite"))
        manifest["artifacts"][version]={"bytes":data.stat().st_size,"sha256":digest,"metadata":meta,
                                       "parity_samples":parity["samples"]}
    router=safe_id(router)
    path=output/(router+".tflite")
    meta,samples=export_router(router,path)
    manifest["artifacts"][router]={"bytes":path.stat().st_size,"sha256":sha256(path.read_bytes()).hexdigest(),
                                   "metadata":meta,"parity_samples":samples}
    raw=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()
    (output/"release.json").write_bytes(raw)
    release=sha256(raw).hexdigest()
    print(f"CROPSHIELD_RELEASE_SHA256={release}")
    return release,manifest


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("output",type=Path)
    cli.add_argument("--rice",default="rice-refit-002")
    cli.add_argument("--maize",default="maize-cpu-001")
    cli.add_argument("--wheat",default="wheat-refit-002")
    cli.add_argument("--upload",action="store_true")
    args=cli.parse_args()
    release,manifest=build(args.output,{crop:getattr(args,crop) for crop in ("rice","maize","wheat")},"crop-router-001")
    if args.upload:
        from src.api.object_storage import PrivateObjects
        store=PrivateObjects()
        for name in manifest["artifacts"]:
            file=args.output/(name+".tflite")
            store.put(f"releases/{release}/{file.name}",file.read_bytes(),"application/octet-stream")
        store.put(f"releases/{release}/release.json",(args.output/"release.json").read_bytes(),"application/json")


if __name__=="__main__":
    main()
