"""Farmer observations of the whole plant. Single leaves do not determine growth stage."""
STAGES = {
    "rice": "seedling tillering elongation booting heading flowering filling maturity",
    "maize": "emergence vegetative tasseling silking filling maturity",
    "wheat": "germination tillering elongation booting heading flowering filling maturity",
}
SIGNS = {"shoots":"tillering", "swollen":"booting", "headOut":"heading",
         "pollen":"flowering", "tassel":"tasseling", "silk":"silking", "softGrain":"filling"}


def stage_of(crop, capture):
    crop = (crop or "").casefold()
    manual = capture.get("stage")
    if manual:
        return {"stage":manual, "origin":"reported"}
    estimate = SIGNS.get(capture.get("growth_sign"))
    if estimate and estimate in STAGES.get(crop,"").split():
        return {"stage":estimate, "origin":"estimatedStage"}
    return {"stage":None, "origin":"needStage"}
