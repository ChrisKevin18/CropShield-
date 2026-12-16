import math

from config.config import (MONITORING_BRIGHTNESS_DELTA, MONITORING_CHANGE_POINTS, MONITORING_DISTANCE_RATIO,
                           MONITORING_GEOMETRY_RATIO, MONITORING_HU_DELTA)


def compare_observations(reference, current):
    result = {"status": "Not comparable", "change_percentage_points": None, "reasons": [],
              "experimental": True, "baseline_id": reference["id"], "current_id": current["id"],
              "interpretation": "Comparison describes visible change in matched photographs."}
    checks = result["reasons"]
    old_capture, new_capture = reference["capture"], current["capture"]
    for field in ("field_id","planting_date","variety"):
        if old_capture.get(field) != new_capture.get(field):
            checks.append(f"capture_{field}_mismatch")
    for field in ("leaf_tag", "view", "leaf_side", "lighting"):
        if not old_capture.get(field) or old_capture.get(field) != new_capture.get(field):
            checks.append(f"capture_{field}_mismatch")
    old_distance, new_distance = old_capture.get("distance_cm"), new_capture.get("distance_cm")
    if not old_distance or not new_distance or abs(math.log(old_distance / new_distance)) > math.log(MONITORING_DISTANCE_RATIO):
        checks.append("capture_distance_mismatch")
    old_prediction, new_prediction = reference["prediction"], current["prediction"]
    if old_prediction.get("status") != "identified" or new_prediction.get("status") != "identified":
        checks.append("diagnosis_uncertain")
    elif (old_prediction.get("classification") != new_prediction.get("classification")
          or old_prediction.get("model_versions") != new_prediction.get("model_versions")):
        checks.append("prediction_or_model_changed")
    old, new = reference["severity"], current["severity"]
    if old["status"] != "estimated" or new["status"] != "estimated" or old["method"] != new["method"]:
        checks.append("severity_unavailable_or_method_changed")
        return result
    if abs(old["quality"]["brightness"] - new["quality"]["brightness"]) > MONITORING_BRIGHTNESS_DELTA:
        checks.append("brightness_changed")
    old_frame, new_frame = old["framing"], new["framing"]
    for key in ("coverage", "aspect_ratio"):
        if abs(math.log(old_frame[key] / new_frame[key])) > math.log(MONITORING_GEOMETRY_RATIO):
            checks.append(f"framing_{key}_changed")
    if abs(old_frame["hu_moments"][0] - new_frame["hu_moments"][0]) > MONITORING_HU_DELTA:
        checks.append("leaf_shape_changed")
    if checks:
        return result
    delta = round(new["affected_area_percent"] - old["affected_area_percent"], 2)
    result["change_percentage_points"] = delta
    result["status"] = "Stable"
    if delta > MONITORING_CHANGE_POINTS:
        result["status"] = "Worsening"
    elif delta < -MONITORING_CHANGE_POINTS:
        result["status"] = "Improving"
    return result
