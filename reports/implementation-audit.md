# CropShield AI implementation audit

This is a snapshot before the audit fixes. See [current changes](../PROJECT_STATUS.md) for subsequent work. F means **fully implemented and tested** in the stated local scope. T means **implemented but not fully tested**. P means **partially implemented**. B means **present in code but not working correctly**. N means **not implemented**. H means **planned for future hardware**. Prior tests and the new audit are distinguished below. Paths are relative to the project. No production model was active. The running preview reported cpu-001 for each crop.

## A. Already Working

|# and feature|Status|Evidence and remaining work|
|---|---|---|
|8 Dataset processing|F|src/dataset/{extraction,inspection,preprocessing,duplicates}.py and tests/test_dataset.py. Four readable ZIP indexes including nested wheat archives. Read-only split scan found 3,483 records in 3,426 groups with no group, exact hash, processed hash or identical perceptual hash crossing partitions. Keep group checks on import. No field or plant IDs to prove independent capture.|
|9 Training and evaluation|F|src/training/{train,refit,evaluate,export,registry}.py and tests/test_ml.py. Saved Keras evaluations, weights and parity evidence exist. Recheck fresh field images before release. Keep CPU jobs sequential on this host.|
|14 Manual location|F|src/api/weather.py and dashboard.js. Prior live Mysuru query and test_dashboard.py city fallback. First geocoder match may be ambiguous. Confirm displayed town.|
|23 Crop history|F|src/api/main.py, dashboard.js, field.js and tests/test_workflow.py. Four real records, owner restrictions and baseline tested. Search covers plants and crops. Preserve pagination and improve discoverability.|
|25 Unknown submission|F|src/api/main.py, src/unknown_disease/unknown_case_handler.py, tests/test_dashboard.py. Four unknown rows. Only explicit upload/save persists images. Keep consent opt-in.|
|26 Expert verification|F|src/unknown_disease/expert_review.py and tests/test_workflow.py exercise role checks, unsuitable images and revision checks. API only. No field expert reviews in the database.|
|27 Consent-based expansion|F|src/unknown_disease/dataset_expansion.py, tests/test_workflow.py. Tests for approval, quality, repeat exclusion, revocation and frozen holdouts. No real farmer submissions used. Recheck eligibility at training time.|

## B. Needs Improvement

|# and feature|Status|Behavior, evidence and recommended correction|
|---|---|---|
|1 Crop identification|T|src/training/crop_router.py and src/prediction/predict.py. Prior test accepted 465/516 with 100% ranking accuracy on the same sources. Guard against collection bias, retain manual choice and evaluate unfamiliar crops.|
|2 Disease detection|P|predict.py, training/evaluate.py. All three models run, but maize blights and rice blast/scald are confused. Separate leaf presence from area quality and validate on new field sites.|
|3 Pests|T|predict.py and config/dataset_mapping.json. Labeled damage classes tested, including rice leaffolder at 48.7% recall. Independent pest photographs and larger class support needed.|
|4 Nutrient deficiency|P|Wheat nitrogen only, 18/20 raw test cases recalled. No verified rice or maize nitrogen classifiers. Obtain expert-labeled data before expanding.|
|5 Healthy classification|P|predict.py, confidence_handler.py. Healthy is an explicit class, but some accepted sick leaves are called healthy. Require stronger evidence before reassuring a farmer.|
|6 Unknown detection|P|confidence_handler.py, tests/test_prediction.py. Confidence, margin and embedding distance tested on fixtures. No external novelty cohort. Separate technical failures from low confidence.|
|7 Confidence and severity|B|severity/severity_estimator.py and predict.py. Separate numerical outputs, but unreliable color masks block inference. All four saved scans stopped at this step. Audit false rejections and avoid equating zero visible discoloration with a healthy diagnosis.|
|10 Live camera|T|src/api/dashboard.js, main.py. Prior virtual Edge camera and temporary frame tests. Verify rear camera, lifecycle, interruption and permissions on real devices.|
|11 Live quality|P|src/api/field.js and tests/field.cjs. Motion and leaf coverage proxies. Can judge unrelated objects ready. Improve framing and invalidate stale responses.|
|12 Blur and lighting|T|config/images.py, field.js, tests/test_analysis.py. Synthetic brightness, blur, white background and motion tests. Validate outdoor lighting and mixed shadows.|
|13 GPS temperature|T|weather.py and dashboard.js. Simulated denial and typed lookup passed. Device GPS unverified. Discard old asynchronous readings when location changes.|
|15 Spray forecast|P|weather.py, field.js, test_advisory.py. Wind and precipitation screening works. Current hour and future hours can be confused and data can age in a hidden tab. Show timestamps and fail closed. Product-specific advice requires local label data.|
|16 Leaf colour chart|P|field.js and tests/field.cjs. Six sampled panels, Lab comparison and manual fallback. Physical card tests missing. Reject calibration using a mismatched crop or stale photo.|
|17 Nitrogen guidance|P|field.js, recommendation_engine.py. Qualitative reminders only. Verify local chart, leaf stage, variety and regional advice before any quantitative guidance.|
|18 Root cause|P|recommendations/recommendation_engine.py. Rules combine symptoms, wetness and nitrogen flags. Environmental causes are possible only. Free-text and stage context largely prompt review. Show relevant recorded evidence.|
|19 Recommendations|T|recommendations/disease_recommendations.json, tests/test_dashboard.py. 18 nonhealthy labels map to sourced entries. No regional validation for all farms. Keep recommendations conditional.|
|20 Five languages|T|languages.js, dashboard.js. Previous Edge checks rendered all five. Non-English details are summaries, some strings reside outside the catalog. Require native review.|
|21 Voice input|T|dashboard.js. Simulated recognition passed. Browser and connectivity dependent. Keep editable fallback and check microphone permission on target phones.|
|22 Spoken results|T|speech.py and dashboard.js. Local WAV generation in all languages tested. Playback can conflict with recognition. Stop audio before recording.|
|24 Previous image comparison|P|monitoring/crop_monitor.py and tests/test_analysis.py. Compares matched capture metadata, diagnosis, mask shape and area, without image registration. No longitudinal field validation. Show reasons when comparisons fail.|
|29 Mobile dashboard|P|dashboard.html, dashboard.js, field.js. Edge at 360 × 800 showed a 1,362 px page, duplicate Scan controls and five playback controls before any audio, with Stop wrapping to a full row. The gear opens Help. Collapse secondary controls, prioritize Scan and expose histories without duplicating navigation.|

## C. Not Yet Implemented

- **28 Soil moisture · H**. No sensor, table or inferred input. Future verified hardware needs timestamped sensor, field and crop IDs, historical storage and calibration.
- **N**. Independent unknown-crop evaluation, annotated lesion-mask benchmark, verified region-specific fertilizer calculator and a dedicated expert web console. Acquire consented annotations and regional references first. Keep staff endpoints role-restricted and version benchmarks separately.

## Evidence

SQLite quick check was OK and there were no foreign-key violations. Reviewed database/models.py, API handlers and the 12-table schema. Four farmer records, four observations and zero expert reviews at inspection. No original records were modified by the audit. ZIP member counts were 21,331, 875, 2 and 1,081 in order of Rice Dataset, Rice_and_Maize_Dataset, th422bg4yd-1 and Winter Wheat. These counts include folders or nested archives. [Image-level audit](dataset-analysis.md) covers formats, labels, leakage controls and exclusions. [Existing per-class comparison](detection-comparison.md) and [fresh mobile test](audit-mobile.json) give exact matrices, false alarms, false healthy predictions and confidence counts. The latter evaluates classifier outputs before camera checks. The candidate and automatic pipeline results in the prior comparison are historical.

|Active model|n|Accuracy|Macro precision|Macro recall|Macro F1|Below confidence floor|Accepted false healthy|
|---|---:|---:|---:|---:|---:|---:|---:|
|Rice|323|65.33%|.715|.753|.722|169|7|
|Maize|49|65.31%|.624|.653|.627|16|1|
|Wheat|144|97.22%|.958|.958|.958|3|1|

The 516 processed test images matched stored SHA-256 digests. All three TFLite matrices matched Keras. The separate validation-only framing probe found 65 Rice Dataset photos below leaf area requirements with 2–50% green/yellow pixels and 23 full-field ICAR images. Preserve conservative rejection for ambiguous scenes. No new model training was warranted.
