from config.config import RECOMMENDATIONS
from config.io import read_json
from src.dataset.preprocessing import class_id

FIELDS = ("symptoms", "possible_causes", "management", "prevention", "precautions", "sources")

# Localized summaries of the reviewed catalog, keyed by the exact model label.
GUIDANCE = {
    "maize::maydis leaf blight": "spots fungus watch resist",
    "maize::turcicum leaf blight": "spots fungus watch resist",
    "maize::curvularia leaf spot": "spots fungus watch rotate",
    "maize::sorghum downy mildew": "stripes infection verify resist",
    "maize::aphid": "colonies sap watch protect",
    "maize::fall armyworm": "holes feed watch protect",
    "rice::bacterial leaf blight": "edges bacteria watch resist",
    "rice::brown spot": "spots fungus watch balance",
    "rice::sheath blight": "gray density watch balance",
    "rice::rice skipper": "holes feed watch protect",
    "rice::white stem borer": "stem feed watch protect",
    "rice::yellow stem borer": "stem feed watch protect",
    "rice::rice blast": "gray wet watch resist",
    "rice::leaf scald": "edges wet verify balance",
    "rice::rice leaffolder": "holes feed watch balance",
    "rice::rice tungro": "yellow virus watch resist",
    "wheat::leaf rust": "rust fungus watch resist",
    "wheat::nitrogen deficiency": "yellow nitrogen test balance",
}


def explain(outcome, context):
    label = (outcome.get("classification") or {}).get("label")
    guidance = outcome.get("recommendation")
    hints = []
    if context.get("spreading") or context.get("other_leaves_affected"):
        hints.append("watch")
    if any(context.get(key) is not None for key in ("observations", "previous_treatment", "duration_days", "symptoms",
                                                    "irrigation", "fertilizer", "recent_weather","soil_notes","stage")):
        hints.append("timeline")
    if context.get("excess_nitrogen") and label in ("rice::sheath blight","rice::rice blast","rice::rice leaffolder"):
        hints.append("excess_nitrogen")
    if label == "wheat::nitrogen deficiency" and context.get("waterlogged"):
        hints.append("nitrogen")
    if label in ("rice::rice blast", "rice::leaf scald") and context.get("wet_leaves"):
        hints.append("wet")
    return {"confirmed": False, "context_checks": hints,
            "summary": GUIDANCE[label].split() if label in GUIDANCE and guidance else [],
            "possible_causes": guidance["possible_causes"] if guidance else [],
            "sources": guidance["sources"] if guidance else []}


class RecommendationEngine:
    def __init__(self, path=RECOMMENDATIONS):
        catalog = read_json(path)
        if catalog.get("schema_version") != 1:
            raise ValueError("Unsupported recommendation schema.")
        self.entries = catalog["entries"]
        for key, entry in self.entries.items():
            if key != class_id(entry["crop"], entry["disease_name"]):
                raise ValueError(f"Recommendation key does not match its crop and condition: {key}")
            if any(not isinstance(entry[field], list) or not entry[field]
                   or any(not isinstance(value, str) or not value.strip() for value in entry[field])
                   for field in FIELDS):
                raise ValueError(f"Incomplete recommendation for {key}")
            if any(not source.startswith("https://") for source in entry["sources"]):
                raise ValueError(f"Verified source URLs required for {key}")

    def lookup(self, crop, condition):
        return self.entries.get(class_id(crop, condition))

    def search(self, condition, crop=None):
        return [entry for entry in self.entries.values()
                if entry["disease_name"].casefold() == condition.strip().casefold()
                and (crop is None or entry["crop"].casefold() == crop.strip().casefold())]

    def missing(self, classes):
        return [key for key, entry in classes.items() if entry["category"] != "healthy" and key not in self.entries]
