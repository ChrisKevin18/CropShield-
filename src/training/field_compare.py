"""Post-selection benchmark. No writes to model bundles, checkpoints or the active registry."""
import sys
import subprocess
from hashlib import sha256
from time import perf_counter

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from config.config import MODELS, VERSIONS, configure_tensorflow
from config.io import read_json, write_json
from src.dataset.verify_field import folder, source
from src.prediction.confidence_handler import probabilities
from src.training.data import dataset, records_for
from src.training.model_builder import BACKBONES, inference_model
from src.training.train import predict_batches


def evaluate(crop, name):
    version=crop+"-field-003"
    meta=read_json(VERSIONS/version/"model.json")
    data=read_json(source)
    if meta["manifest_sha256"]!=sha256(source.read_bytes()).hexdigest():
        raise ValueError("Training manifest changed")
    if name=="baseline":
        path=VERSIONS/(crop+"-cpu-001")/"classifier.keras"
        baseline=read_json(path.parent/"model.json")
        stage=baseline["stage"]
        backbone=baseline["backbone"]
        if baseline["labels"]!=meta["labels"]:
            raise ValueError("Baseline classes differ")
    else:
        backbone=name
        scores=meta["selection"][name]
        stage=max(scores,key=lambda k:(scores[k]["validation_macro_f1"],-scores[k]["validation_loss"]))
        path=MODELS/"checkpoints"/version/name/stage/"best.keras"
    tf=configure_tensorflow()
    model=inference_model(tf,tf.keras.models.load_model(path,compile=False))

    def infer(part):
        labels,rows=records_for(data,part,crop)
        if labels!=meta["labels"]:
            raise ValueError("Model label order changed")
        ds=dataset(tf,source,rows,labels,4)
        logits,_,y=predict_batches(model,ds)
        return logits,y,rows

    # Apply a common validation-only score and margin screen for raw architecture comparisons.
    # The released bundle uses its own calibrated embedding-distance checks as well.
    z,y,_=infer("validation")
    temperature=min(np.geomspace(.25,5,61),key=lambda t:
                    -np.log(np.maximum(1e-12,probabilities(z,t)[np.arange(len(y)),y])).mean())
    def screen(values):
        p=probabilities(values,temperature)
        gap=p.max(1)-np.sort(p,axis=1)[:,-2]
        return np.where(gap>=.15,p.max(1),0)
    score=screen(z)
    hit=z.argmax(1)==y
    threshold=next((float(x) for x in sorted(set(score)) if x>=.55 and
                    (score>=x).sum()>=8 and hit[score>=x].mean()>=.90),1.01)
    labels=meta["labels"]
    healthy=next(i for i,k in enumerate(labels) if k.endswith("::healthy"))
    # Harder healthy screen based exclusively on validation errors. Never relax the general screen.
    errors=score[(y!=healthy)&(z.argmax(1)==healthy)]
    healthy_floor=max(threshold,float(np.nextafter(errors.max(),np.inf)) if errors.size else 0.)
    z,y,rows=infer("test")
    pred=z.argmax(1)
    accepted=screen(z)>=np.where(pred==healthy,healthy_floor,threshold)
    keys=sorted((r["sha256"],r["processed_sha256"],r["label"]) for r in rows)
    if sha256(repr(keys).encode()).hexdigest()!=read_json(VERSIONS/version/"evaluation.json")["test_fingerprint"]:
        raise ValueError("Wrong test set")
    # Warm single-image timing on validation data, including the embedding output.
    _,images=records_for(data,"validation",crop)
    batch=next(iter(dataset(tf,source,images[:1],labels,1)))[0]
    step=tf.function(lambda x:model(x,training=False))
    step(batch)[0].numpy()
    times=[]
    for _ in range(10):
        start=perf_counter()
        step(batch)[0].numpy()
        times.append((perf_counter()-start)*1000)
    def count(mask):
        return dict(total=int(mask.sum()),returned=int((mask&accepted).sum()))
    return dict(crop=crop,name=name,backbone=backbone,stage=stage,sha256=sha256(path.read_bytes()).hexdigest(),
                bytes=path.stat().st_size,median_ms=float(np.median(times)),
                labels=labels,classification=classification_report(y,pred,target_names=labels,output_dict=True,zero_division=0),
                confusion=confusion_matrix(y,pred).tolist(),temperature=float(temperature),
                score_floor=threshold,healthy_floor=healthy_floor,
                unknown_rate=float(1-accepted.mean()),returned=int(accepted.sum()),
                correct_returned=int(((pred==y)&accepted).sum()),
                false_healthy=count((pred==healthy)&(y!=healthy)),false_disease=count((pred!=healthy)&(y==healthy)),
                errors=[dict(file=r["path"],truth=r["label"],top=labels[j],accepted=bool(a))
                        for r,j,a in zip(rows,pred,accepted) if r["label"]!=labels[j]])


def report():
    lines=["# Field 003 architecture benchmark","",
           "One stage per architecture chosen by validation macro F1 and loss. Baseline uses cpu-001. Fixed crop and processed images. No model promotion.",
           "Unknown uses a common validation-only margin and confidence screen with a stricter healthy floor. This comparison excludes image quality and embedding rejection. See each bundle evaluation for actual classifier rejection.",
           "Time is median warm batch-one Keras CPU latency over ten calls, excluding file I/O. Size includes checkpoint optimizer state where present. Counts of false healthy and false disease are before rejection.","",
           "|Crop|Model|Test n|Accuracy|Macro P|Macro R|Macro F1|Weighted F1|False healthy|False disease|Unknown|MiB|ms|",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for path in sorted((folder/"architecture").glob("*.json")):
        d=read_json(path)
        c=d["classification"]
        avg=c["macro avg"]
        lines.append(f"|{d['crop']}|[{d['name']} {d['stage']}](architecture/{path.name})|{int(avg['support'])}|"
                     f"{c['accuracy']:.2%}|{avg['precision']:.3f}|{avg['recall']:.3f}|{avg['f1-score']:.3f}|"
                     f"{c['weighted avg']['f1-score']:.3f}|{d['false_healthy']['total']}|{d['false_disease']['total']}|"
                     f"{d['unknown_rate']:.2%}|{d['bytes']/2**20:.1f}|{d['median_ms']:.1f}|")
    (folder/"architecture.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    if len(sys.argv)==3:
        crop,name=sys.argv[1:]
        write_json(folder/"architecture"/f"{crop}-{name}.json",evaluate(crop,name))
    else:
        for crop in ("maize","rice","wheat"):
            for name in ("baseline",*BACKBONES):
                if not (folder/"architecture"/f"{crop}-{name}.json").exists():
                    print(crop,name,flush=True)
                    subprocess.run([sys.executable,"-m",__spec__.name,crop,name],check=True)
                report()
