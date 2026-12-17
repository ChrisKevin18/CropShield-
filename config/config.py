import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "datasets"
RAW = DATASETS / "raw"
EXTRACTED = DATASETS / "extracted"
PROCESSED = DATASETS / "processed"
VERIFIED = DATASETS / "verified_unknown_cases"
MODELS = Path(os.getenv("CROPSHIELD_MODELS", ROOT / "models")).resolve()
VERSIONS = MODELS / "versions"
ACTIVE = Path(os.getenv("CROPSHIELD_ACTIVE_REGISTRY", MODELS / "active.json")).resolve()
REPORTS = ROOT / "reports"
HOSTED = os.getenv("VERCEL") == "1" or os.getenv("CROPSHIELD_HOSTED") == "1"
RUNTIME = Path(os.getenv("CROPSHIELD_RUNTIME", "/tmp/cropshield" if HOSTED else ROOT / "var")).resolve()
DATABASE_URL = os.getenv("CROPSHIELD_DATABASE_URL", f"sqlite:///{(RUNTIME / 'cropshield.db').as_posix()}")
RECOMMENDATIONS = ROOT / "recommendations" / "disease_recommendations.json"
EXPECTED_ARCHIVES = (
    "ICAR_Rice_Maize.zip", "Rice_Leaf_Disease.zip",
    "Winter_Wheat_Images.zip", "Wheat_Nitrogen_Rust.zip",
)
IMAGE_SIZE = (224, 224)
MAX_UPLOAD = 12 * 1024 * 1024
MAX_PIXELS = 30_000_000
MAX_DATASET_JPEG_PIXELS = 80_000_000
MIN_DIMENSION = 80
MIN_SHARPNESS = 20.0
MAX_EXPOSURE_CLIPPED_FRACTION = 0.65
DARK_PIXEL_THRESHOLD = 30
BRIGHT_PIXEL_THRESHOLD = 245
MIN_COLOR_FOREGROUND_FRACTION = 0.025
MIN_FOREGROUND_CHROMA = 28
SEVERITY_MIN_LEAF_COVERAGE = 0.045
SEVERITY_MAX_LEAF_COVERAGE = 0.80
MONITORING_CHANGE_POINTS = 5
MONITORING_DISTANCE_RATIO = 1.20
MONITORING_GEOMETRY_RATIO = 1.25
MONITORING_BRIGHTNESS_DELTA = 22
MONITORING_HU_DELTA = 0.12
NEAR_DISTANCE = 5
SEED = 42
IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".jfif", ".png", ".bmp", ".webp", ".tif", ".tiff",
                              ".gif", ".mpo", ".ppm", ".heic", ".heif", ".avif", ".dng"})
IMAGE_FORMATS = frozenset({"JPEG", "PNG", "WEBP", "BMP", "TIFF", "GIF", "MPO", "PPM"})
UPLOAD_FORMATS = frozenset({"JPEG", "PNG", "WEBP"})


def configure_tensorflow():
    if os.name == "nt":
        os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

    import tensorflow as tf

    for gpu in tf.config.list_physical_devices("GPU"):
        try:
            tf.config.experimental.set_memory_growth(gpu, True)
        except RuntimeError:
            pass
    return tf
