"""Summarize completed matched evaluations without changing any model registry."""
from config.config import MODELS, VERSIONS
from config.io import read_json
from src.dataset.verify_field import folder


def publish():
    lines = ["# Field 003 selected classifiers", "",
             "Only completed tests with matching holdouts. Raw accuracy uses the correct crop. Returned results also use embedding, confidence and margin checks. Automatic crop routing and camera quality checks are separate. No automatic deployment.", "",
             "|Crop|Model|Test n|Raw accuracy|Macro F1|Weighted F1|Returned|Correct among returned|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    details = []
    for crop in ("maize","rice","wheat"):
        path = VERSIONS/(crop+"-field-003")/"evaluation.json"
        if not path.exists():
            continue
        new = read_json(path)
        old = read_json(VERSIONS/(crop+"-cpu-001")/"evaluation.json")
        if old["test_fingerprint"] != new["test_fingerprint"]:
            raise ValueError("Holdouts differ")
        for d in (old,new):
            c = d["classification_report"]
            meta = read_json(VERSIONS/d["version"]/"model.json")
            acc = d["accepted_accuracy"]
            accepted = f"{acc:.2%}" if acc is not None else "Unavailable"
            lines.append(f"|{crop}|[{d['version']}](../../models/versions/{d['version']}/evaluation.json) {meta['backbone']}|"
                         f"{d['observations']}|{d['accuracy']:.2%}|{c['macro avg']['f1-score']:.3f}|"
                         f"{c['weighted avg']['f1-score']:.3f}|{d['accepted']}|{accepted}|")
        labels = new["labels"]
        errors = sorted(((n,labels[i],labels[j]) for i,row in enumerate(new["confusion_matrix"])
                         for j,n in enumerate(row) if i!=j and n),reverse=True)
        details.extend(["","## "+crop.title(),"",
                        f"False healthy {new['false_healthy']} before and {new['accepted_false_healthy']} after screening. "
                        f"False disease {new['false_disease']} before and {new['accepted_false_disease']} after screening. "
                        f"Rejected {new['rejection']:.2%}.","",
                        "|Class|Old recall|New recall|New precision|New F1|","|---|---:|---:|---:|---:|"])
        for label in labels:
            entry = new["classification_report"][label]
            details.append(f"|{label}|{old['classification_report'][label]['recall']:.3f}|"
                           f"{entry['recall']:.3f}|{entry['precision']:.3f}|{entry['f1-score']:.3f}|")
        details.extend(["","Frequent errors and all false healthy errors",""] +
                       [f"- {a} → {b} ({n})" for i,(n,a,b) in enumerate(errors) if i<5 or b.endswith("::healthy")])
        parity = MODELS/"tensorflow_lite"/new["version"]/"parity.json"
        if parity.exists():
            check = read_json(parity)
            if check["model_sha256"] != new["model_sha256"] or not check["all_top_classes_and_acceptance_match"]:
                raise ValueError("Stale or failed parity")
            details.extend(["",f"TensorFlow Lite agreement on {check['samples']} validation images. "
                            f"[Checksums](../../models/tensorflow_lite/{new['version']}/parity.json)."])
    (folder/"selected.md").write_text("\n".join(lines+details)+"\n",encoding="utf8")


if __name__=="__main__":
    publish()
