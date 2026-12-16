"""Record the exact effective field-003 splits next to the shared, immutable image store."""
from collections import Counter
from hashlib import sha256

import numpy as np

from config.config import SEED
from config.io import read_json, write_json
from src.dataset.duplicates import HashIndex
from src.dataset.verify_field import source, folder
from src.training.data import records_for


def build():
    data=read_json(source)
    digest=sha256(source.read_bytes()).hexdigest()
    if read_json(folder/"verified.json")["manifest"]!=digest:
        raise ValueError("Re-run source verification")
    picked=set()
    for crop in ("maize","rice","wheat"):
        _,train=records_for(data,"train",crop)
        perm=np.random.default_rng(SEED).permutation(len(train))
        selected={train[i]["group"]:train[i] for i in perm}
        picked.update(row["sha256"] for row in selected.values())
    index=HashIndex()
    records,held=[],[]
    for row in data["records"]:
        key=int(row["phash"],16)
        for neighbor in index.find(key,data["duplicate_radius"]):
            if neighbor["split"]!=row["split"]:
                raise ValueError("Cross-split near duplicate")
        index.add(key,row)
        if row["split"]=="train" and row["sha256"] not in picked:
            held.append(dict(row,reason="Alternate view retained for review"))
        else:
            records.append(row)
    counts=Counter((r["label"],r["split"]) for r in records)
    data.update(version="field-003",parent_sha256=digest,seed=SEED,records=records,
                split_counts={k:{s:counts[k,s] for s in ("train","validation","test")} for k in data["classes"]})
    data["exclusions"].extend(held)
    path=source.with_name("field-003.json")
    if path.exists() and read_json(path)!=data:
        raise ValueError("Version conflict")
    if not path.exists():
        write_json(path,data)
    write_json(folder/"review"/"alternate-views.json",held)
    print(len(picked),len(held),len(records))


if __name__=="__main__":
    build()
