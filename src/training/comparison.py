from collections import Counter
from config.io import read_json
from config.config import REPORTS,VERSIONS
from src.training.refit import ROOT


def report():
    lines=["# Disease detection comparison · data-001", "",
           "The baseline is the local cpu-001 preview. There is no promoted production release. All scores use the same group-separated splits. These are repeated evaluations of a known benchmark, not a fresh external trial.",
           "", "Frozen ResNet50 features came from the existing two head epochs and one fine-tuning epoch. Eight multinomial logistic heads compared plain and balanced loss at C = 0.001, 0.01, 0.1 and 1. The original head remained eligible. Validation macro F1 selected the head with log loss breaking ties. Only training rows fit weights. Validation set temperature, confidence and distance gates. The test rows did not fit weights or thresholds. Two rice solver runs hit the 800-iteration limit. The selected coefficients are evaluated as saved.",
           "", "## Raw classifier results", "",
           "|Crop and version|Train accuracy|Validation macro F1|Test n|Accuracy|Macro precision|Macro recall|Macro F1|Calibration error|Rejected by model|Correct among accepted|",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    details=[]
    originals=read_json(ROOT/"originals.json")
    assert len(originals)==516 and all("new" in r for r in originals if r.get("route"))
    for crop in ("rice","maize","wheat"):
        m=read_json(ROOT/crop/"metrics.json")
        old=read_json(VERSIONS/(crop+"-cpu-001")/"evaluation.json")
        new=read_json(VERSIONS/(crop+"-refit-002")/"evaluation.json")
        assert old["test_fingerprint"]==new["test_fingerprint"]
        for key,actual in (("baseline",old),("candidate",new)):
            test=m["test"][key]
            assert test["confusion"]==actual["confusion_matrix"]
            avg=actual["classification_report"]["macro avg"]
            lines.append(f"|{crop} {key}|{m['train'][key]['accuracy']:.1%}|{m['validation'][key]['macro_f1']:.3f}|{test['n']}|{actual['accuracy']:.2%}|{avg['precision']:.3f}|{avg['recall']:.3f}|{avg['f1-score']:.3f}|{test['ece']:.3f}|{1-actual['accepted_coverage']:.1%}|{actual['accepted_accuracy']:.1%}|")
        d="detection-002/"+crop
        details.extend(["",f"## {crop.title()} · {m['winner']}","",
             f"[Scores and confusion matrices]({d}/metrics.json) · [Head selection]({d}/selection.json) · [Test photos and predictions]({d}/test-images.csv) · [Keras evaluation](runs/{crop}-refit-002/evaluation.json)","",
             "Earlier fine-tuning comparison on validation images, best macro F1 per backbone",""])
        for name,stages in read_json(REPORTS/"runs"/(crop+"-cpu-001")/"candidate_scores.json").items():
            details.append(f"- {name} {max(s['validation_macro_f1'] for s in stages.values()):.3f}")
        details.extend(["","|Class|Test n|Old recall|New recall|New F1|Most frequent mistake|","|---|---:|---:|---:|---:|---|"])
        for i,k in enumerate(new["labels"]):
            a,b=old["classification_report"][k],new["classification_report"][k]
            row=new["confusion_matrix"][i].copy()
            row[i]=0
            mistake=new["labels"][row.index(max(row))]+f" ({max(row)})" if max(row) else "—"
            details.append(f"|{k}|{int(b['support'])}|{a['recall']:.1%}|{b['recall']:.1%}|{b['f1-score']:.3f}|{mistake}|")
        details.extend(["",f"![Candidate top choices and abstentions]({d}/examples.jpg)","",
            "Examples are selected in manifest order. A wrong top choice can be hidden by abstention. Blank tiles indicate fewer than four examples in that category."])
    lines+=["","Calibration error uses ten confidence bins. Rejection above covers classifier confidence, margin and distance. No independent unfamiliar-image set was available.","",
           "## Original photo pipeline","","All original test file hashes were checked. Upload restrictions, decoding, quality, leaf checks, crop selector and disease rejection apply in sequence. Batched inference reproduces the same models and decision rules. Abstentions count as unresolved.","",
           "|Source|Crop|Version|Photos|Upload or photo blocked|Crop rejected|Condition rejected|Correct returned|Wrong returned|","|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for crop in ("rice","maize","wheat"):
        subset=[r for r in originals if r["truth"].startswith(crop+"::")]
        for source in ["All"]+sorted({r["source"] for r in subset}):
            rows=[r for r in subset if source=="All" or r["source"]==source]
            for k in ("old","new"):
                counts=Counter("blocked" if r.get("stop") else "router" if not r.get("route") else "abstain" if not r[k] else "correct" if r[k]==r["truth"] else "wrong" for r in rows)
                lines.append(f"|{source}|{crop}|{k}|{len(rows)}|{counts['blocked']}|{counts['router']}|{counts['abstain']}|{counts['correct']}|{counts['wrong']}|")
    lines+=["","[Per-file decisions](detection-002/originals.json). These collections are also represented in training. Differences between field and controlled backgrounds may inflate performance. Preserve the separate local registry until independently sourced crops, non-leaves and unfamiliar conditions have been evaluated. Prioritize fresh images for weak classes and review cross-label duplicate groups before expanding training.",""]
    (REPORTS/"detection-comparison.md").write_text("\n".join(lines+details),encoding="utf8")


if __name__=="__main__":
    report()
