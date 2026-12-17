import math

from src.monitoring.crop_monitor import compare_observations


def summarize_week(photos, previous_photos=()):
    healthy = []
    reported_symptoms = False
    attention = False
    for photo in photos:
        prediction = photo["prediction"]
        classification = prediction.get("classification") or {}
        severity = photo["severity"]
        quality = prediction.get("quality") or {}
        is_healthy = (
            prediction.get("status") == "identified"
            and prediction.get("confidence_band") == "high"
            and classification.get("category") == "healthy"
            and not quality.get("issues")
        )
        healthy.append(is_healthy)
        reported_symptoms |= bool((photo["capture"].get("symptoms") or "").strip())
        if prediction.get("status") == "identified" and classification.get("category") != "healthy":
            attention = True
        if severity.get("status") == "estimated" and severity.get("affected_area_percent", 0) > 0:
            attention = True

    previous_by_leaf = {photo["capture"]["leaf_tag"].casefold(): photo for photo in previous_photos}
    comparisons = []
    for photo in photos:
        previous = previous_by_leaf.get(photo["capture"]["leaf_tag"].casefold())
        if previous is None or previous.get("sha256") == photo.get("sha256"):
            continue
        comparison = compare_observations(previous, photo)
        if comparison["status"] in {"Improving", "Stable", "Worsening"}:
            comparisons.append(comparison["status"])

    if "Worsening" in comparisons:
        growth = "Needs attention"
        attention = True
    elif comparisons:
        growth = "Improving" if all(status == "Improving" for status in comparisons) else "Stable"
    else:
        growth = "Insufficient data"

    no_visible_symptoms = (
        bool(photos)
        and len(healthy) == len(photos)
        and all(healthy)
        and not reported_symptoms
    )
    if no_visible_symptoms:
        no_visible_symptoms = all(
            photo["severity"].get("status") == "estimated"
            and photo["severity"].get("affected_area_percent") == 0
            for photo in photos
        )
    disease = "No visible symptoms" if no_visible_symptoms else "Possible disease detected"

    if attention:
        condition = "Needs attention"
        next_step = "Inspect affected leaves and seek local agricultural advice."
    elif no_visible_symptoms:
        condition = "Looking healthy"
        next_step = "Continue normal care and repeat this check next week."
    else:
        condition = "Unable to assess"
        next_step = "Retake clear photos of the same tagged leaves with matching viewing conditions."

    votes = {}
    for photo in photos:
        prediction = photo["prediction"]
        condition_label = (prediction.get("classification") or {}).get("label")
        score = prediction.get("confidence")
        if (prediction.get("status") == "identified" and condition_label and isinstance(score,(int,float))
                and math.isfinite(score) and 0 <= score <= 1 and not (prediction.get("quality") or {}).get("issues")):
            votes.setdefault(condition_label, []).append((score, prediction))
    diagnosis = None
    if len(votes) == 1:
        label, matches = next(iter(votes.items()))
        if len(matches) > len(photos) / 2:
            cause = next((summary[1] for _, p in matches
                          if len(summary := (p.get("analysis") or {}).get("summary", [])) > 1), None)
            diagnosis = {"label":label, "confidence":sum(x for x,_ in matches)/len(matches),
                         "support":len(matches), "cause":cause}

    return {
        "diagnosis": diagnosis,
        "crop_condition": condition,
        "disease": disease,
        "growth": growth,
        "what_to_do_next": next_step,
    }
