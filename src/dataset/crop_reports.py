from collections import Counter
from config.config import REPORTS, PROCESSED
from config.io import read_json


def crop(row):
    if row["dataset"] == "Rice_and_Maize_Dataset":
        return row["path"].split("/")[0].lower()
    return {"Rice Dataset":"rice","Winter Wheat Leaf Images Dataset":"wheat","th422bg4yd-1":"wheat"}[row["dataset"]]


def generate():
    data = read_json(PROCESSED/"data-001/manifest.json")
    seen = {}
    for r in data["records"]:
        assert seen.setdefault(r["group"], r["split"]) == r["split"]
    for name in ("rice","maize","wheat"):
        kept = [r for r in data["records"] if crop(r)==name]
        excluded = [r for r in data["exclusions"] if crop(r)==name]
        rows = kept+excluded
        lines = [f"# {name.title()} dataset audit", "",f"{len(rows)} original archive entries, including derivatives. {len(kept)} retained. {len(excluded)} excluded.",
                 "", "| Source | Images | Repeated bytes beyond first | Quality flags | Retained |","|---|---:|---:|---|---:|"]
        for source in sorted({r["dataset"] for r in rows}):
            group = [r for r in rows if r["dataset"]==source]
            issues = Counter(i for r in group for i in r["quality"]["issues"])
            lines.append(f"| {source} | {len(group)} | {len(group)-len({r['sha256'] for r in group})} | {dict(issues)} | {sum(r['dataset']==source for r in kept)} |")
        lines+=["","## Suitable labeled images","","| Condition | Train | Validation | Test | Total |","|---|---:|---:|---:|---:|"]
        for label in sorted(set(r["label"] for r in kept)):
            c = Counter(r["split"] for r in kept if r["label"]==label)
            lines.append(f"| {label} | {c['train']} | {c['validation']} | {c['test']} | {sum(c.values())} |")
        lines+=["","## Exclusions and label uncertainty","","Duplicate groups never cross splits. Image similarity cannot establish a wrong label. Excluded and unmapped images are unsuitable for supervised training without review.",""]
        lines.extend(f"- {n} — {reason}" for reason,n in Counter(r["reason"] for r in excluded).most_common())
        (REPORTS/f"{name}-dataset.md").write_text("\n".join(lines), encoding="utf8")

if __name__=="__main__":
    generate()
