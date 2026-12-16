"""Paired, validation-selected regularized heads on frozen Keras features."""
import csv
from hashlib import sha256
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, log_loss
from threadpoolctl import threadpool_limits
from config.config import REPORTS, VERSIONS, configure_tensorflow
from config.io import read_json,write_json
from src.training.cache_features import cache, manifest
from src.training.data import records_for
from src.prediction.confidence_handler import assess,calibrate,probabilities
from src.severity.severity_estimator import analyze_severity
from config.images import image_quality

ROOT=REPORTS/"detection-002"


def score(y,z):
    return {"macro_f1":float(f1_score(y,z.argmax(1),average="macro")),
            "accuracy":float((z.argmax(1)==y).mean()),
            "loss":float(log_loss(y,probabilities(z,1)))}


def choose(train,val):
    x,y=train["x"],train["y"]
    choices={"baseline":score(val["y"],val["logits"])}
    best=None
    def rank(k):
        return choices[k]["macro_f1"],-choices[k]["loss"]
    winner="baseline"
    with threadpool_limits(limits=2):
        for weight in (None,"balanced"):
            for strength in (.001,.01,.1,1.):
                clf=LogisticRegression(C=strength,class_weight=weight,max_iter=800).fit(x,y)
                w,b=clf.coef_.T.astype("float32"),clf.intercept_.astype("float32")
                name=f"linear-{weight}-{strength}"
                choices[name]=score(val["y"],val["x"]@w+b)
                if rank(name)>rank(winner):
                    winner,best=name,(w,b)
    return winner,best,choices


def metrics(split,z,cal,labels,mask):
    y=split["y"]
    pred=z.argmax(1)
    hits=pred==y
    decisions=[assess(a,b,cal) for a,b in zip(z,split["x"])]
    confidence=np.array([d[1] for d in decisions])
    accepted=np.array([not d[3] for d in decisions])
    healthy=next(i for i,label in enumerate(labels) if label.endswith("::healthy"))
    def gate(allow):
        return dict(accepted=int(allow.sum()),rejection=float(1-allow.mean()),
                    accuracy=float(hits[allow].mean()) if allow.any() else None,
                    correct_returned=int((hits&allow).sum()),errors_returned=int((~hits&allow).sum()),
                    unhealthy_as_healthy=int(((y!=healthy)&(pred==healthy)&allow).sum()),
                    healthy_as_unhealthy=int(((y==healthy)&(pred!=healthy)&allow).sum()),
                    per_class={label:dict(accepted=int(((y==i)&allow).sum()),
                                correct=int(((y==i)&allow&hits).sum())) for i,label in enumerate(labels)})
    bins=[]
    for lo in range(0,100,10):
        use=(confidence>=lo/100)&(confidence<((lo+10)/100 if lo<90 else 1.01))
        if use.any():
            bins.append(dict(lower=lo,count=int(use.sum()),confidence=float(confidence[use].mean()),
                             accuracy=float(hits[use].mean())))
    stats=dict(**score(y,z),n=len(y),labels=labels,
               classification=classification_report(y,pred,target_names=labels,output_dict=True,zero_division=0),
               confusion=confusion_matrix(y,pred).tolist(),confidence_bins=bins,
               ece=sum(item["count"]*abs(item["accuracy"]-item["confidence"]) for item in bins)/len(y),
               model_gate=gate(accepted),photo_and_model=gate(mask&accepted))
    return stats,decisions


def examples(folder,rows,labels,decisions,y,mask):
    sheet=Image.new("RGB",(760,3*205),"white")
    draw=ImageDraw.Draw(sheet)
    with (folder/"test-images.csv").open("w",newline="",encoding="utf8") as f:
        writer=csv.writer(f)
        writer.writerow(["source","file","true","top_candidate","confidence","rejection_reasons"])
        counts=[0]*3
        for i,(top,conf,_,reasons,_) in enumerate(decisions):
            reasons=list(reasons)+([] if mask[i] else ["photo_gate"])
            row=rows[i]
            truth,guess=labels[y[i]].split("::")[1],labels[top].split("::")[1]
            writer.writerow([row["dataset"],row["path"],truth,guess,conf," ".join(reasons)])
            kind=2 if "insufficient_confidence" in reasons else int(top!=y[i])
            if counts[kind]>=4:continue
            x,j=counts[kind]*190,kind*205
            counts[kind]+=1
            with Image.open(manifest.parent/row["image"]) as image:
                sheet.paste(image.resize((137,137)),(x,j))
            draw.multiline_text((x,j+138),f"{['Correct top','Wrong top','Low confidence'][kind]} {conf:.0%}\nTrue: {truth}\nTop: {guess}\n{'Abstained' if reasons else 'Returned'}",fill="black")
    sheet.save(folder/"examples.jpg",quality=94)


def run(crop):
    source=VERSIONS/(crop+"-cpu-001")
    meta=read_json(source/"model.json")
    digest=sha256((source/"classifier.keras").read_bytes()).hexdigest()
    data=read_json(manifest)
    folder=ROOT/crop
    folder.mkdir(parents=True,exist_ok=True)
    def load(part):
        labels,rows=records_for(data,part,crop)
        with np.load(cache/f"{crop}-{part}.npz") as saved:
            assert saved["manifest"]==sha256(manifest.read_bytes()).hexdigest()==meta["manifest_sha256"]
            assert saved["model"]==digest and labels==meta["labels"]
            assert [labels[i] for i in saved["y"]]==[r["label"] for r in rows]
            return dict(saved),rows
    train,_=load("train")
    val,_=load("validation")
    winner,weights,choices=choose(train,val)
    def logits(split):
        return split["x"]@weights[0]+weights[1] if weights else split["logits"]
    cal=calibrate(train["x"],train["y"],logits(val),val["x"],val["y"],min_precision=.90)
    write_json(folder/"selection.json",dict(winner=winner,validation=choices))
    version=crop+"-refit-002"
    target=VERSIONS/version
    if not target.exists():
        tf=configure_tensorflow()
        model=tf.keras.models.load_model(source/"classifier.keras",compile=False)
        if weights:model.get_layer("logits").set_weights(list(weights))
        target.mkdir()
        model.save(target/"classifier.keras")
        del model
        tf.keras.backend.clear_session()
        write_json(target/"labels.json",meta["labels"])
        write_json(target/"model.json",dict(meta,version=version,source_version=meta["version"],stage="refit",
                   calibration=cal,selection=choices,refit=winner))
    test,rows=load("test")
    def allowed(row):
        with Image.open(manifest.parent/row["image"]) as image:
            return not image_quality(image)["issues"] and analyze_severity(image).get("reason")!="leaf_region_unreliable"
    mask=np.array([allowed(r) for r in rows])
    report={"winner":winner,"held_out_photo_pass":int(mask.sum())}
    for name,split in [("train",train),("validation",val),("test",test)]:
        report[name]={}
        for key,z,policy in [("baseline",split["logits"],meta["calibration"]),("candidate",logits(split),cal)]:
            stats,decisions=metrics(split,z,policy,meta["labels"],mask if name=="test" else np.ones(len(z),bool))
            if name!="test": stats.pop("photo_and_model")
            report[name][key]=stats
    examples(folder,rows,meta["labels"],decisions,test["y"],mask)
    write_json(folder/"metrics.json",report)
    print(crop,winner,[(v["accuracy"],v["macro_f1"],v["photo_and_model"]["correct_returned"],
                         v["photo_and_model"]["errors_returned"]) for v in report["test"].values()],flush=True)


if __name__=="__main__":
    import sys
    for name in sys.argv[1:] or ("maize","rice","wheat"):run(name)
