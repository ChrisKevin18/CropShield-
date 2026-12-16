from hashlib import sha256
from pathlib import Path

from config.config import IMAGE_SIZE, SEED


def records_for(manifest, part, scope):
    architecture = manifest["architecture"]
    classes = manifest["classes"]
    if architecture == "unified" and scope != "unified":
        raise ValueError("Use scope unified for this manifest.")
    if architecture != "unified" and scope == "unified":
        raise ValueError("Choose an individual crop scope or the hierarchical router.")
    if scope == "router" and architecture != "hierarchical":
        raise ValueError("A crop router requires hierarchical architecture.")
    if scope == "router":
        labels = sorted({entry["crop"].casefold() for entry in classes.values()})
        records = [dict(row, verified_label=row["label"], label=classes[row["label"]]["crop"].casefold())
                   for row in manifest["records"] if row["split"] == part]
    else:
        labels = sorted(label for label, entry in classes.items()
                        if scope == "unified" or entry["crop"].casefold() == scope)
        records = [row for row in manifest["records"] if row["split"] == part and row["label"] in labels]
    if len(labels) < 2 or not records or {row["label"] for row in records} != set(labels):
        raise ValueError(f"Scope {scope!r} needs at least two labels with examples in {part}.")
    return labels, records


def dataset(tf, manifest_path, rows, labels, batch, shuffle=False):
    root = Path(manifest_path).resolve().parent
    paths = []
    for row in rows:
        path = (root / row["image"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Manifest image path leaves the dataset directory.")
        if "processed_sha256" in row and sha256(path.read_bytes()).hexdigest() != row["processed_sha256"]:
            raise ValueError(f"Processed image changed: {path.name}")
        paths.append(str(path))
    index = {label: i for i, label in enumerate(labels)}
    data = tf.data.Dataset.from_tensor_slices((paths, [index[row["label"]] for row in rows]))
    if shuffle:
        data = data.shuffle(len(paths), seed=SEED)

    def load(path, label):
        values = tf.io.decode_png(tf.io.read_file(path), channels=3)
        values = tf.ensure_shape(values, (*IMAGE_SIZE, 3))
        return tf.cast(values, tf.float32), label

    return data.map(load, num_parallel_calls=tf.data.AUTOTUNE).batch(batch).prefetch(tf.data.AUTOTUNE)
