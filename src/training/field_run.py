"""Sequential, restartable CPU benchmark. No registry changes."""
import subprocess
import sys
from hashlib import sha256
from config.config import MODELS, VERSIONS
from config.io import read_json, write_json
from src.dataset.verify_field import source, folder


def run():
    checked = read_json(folder/"verified.json")
    if checked["manifest"] != sha256(source.read_bytes()).hexdigest():
        raise ValueError("Recheck dataset")
    for crop in ("maize","rice","wheat"):
        version = crop+"-field-003"
        for phase,path in (("train",VERSIONS/version/"model.json"),
                           ("evaluate",VERSIONS/version/"evaluation.json"),
                           ("export",MODELS/"tensorflow_lite"/version/"parity.json")):
            if path.exists():
                continue
            print(version,phase,flush=True)
            write_json(folder/"progress.json",dict(version=version,phase=phase))
            subprocess.run([sys.executable,"-u","-m",__spec__.name,phase,crop],check=True)
        report=read_json(VERSIONS/version/"evaluation.json")
        old=read_json(VERSIONS/(crop+"-cpu-001")/"evaluation.json")
        if report["test_fingerprint"] != old["test_fingerprint"]:
            raise ValueError("Inconsistent holdout")
        write_json(folder/(crop+".json"),dict(baseline=old,selected=report,
                   validation=read_json(VERSIONS/version/"model.json")["selection"]))
    write_json(folder/"progress.json",dict(phase="complete"))


if __name__=="__main__":
    if len(sys.argv)==1:
        run()
    elif sys.argv[1:]==["--compare"]:
        run()
        subprocess.run([sys.executable,"-u","-m","src.training.field_compare"],check=True)
    else:
        phase,crop=sys.argv[1:]
        version=crop+"-field-003"
        if phase=="train":
            from src.training.train import train_models
            train_models(source,version,crop,8 if crop=="maize" else 12,3,2,group_sampling=True)
        elif phase=="evaluate":
            from src.training.evaluate import evaluate_model
            evaluate_model(source,version,4)
            from src.training.field_summary import publish
            publish()
        elif phase=="export":
            from src.training.export import export_tflite
            export_tflite(source,version,32)
            from src.training.field_summary import publish
            publish()
