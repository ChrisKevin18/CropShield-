# CropShield AI complete project audit

## 1. Executive Summary

CropShield is a functioning local farmer PWA with authenticated records, crop-specific inference, uncertainty handling, weekly photo sessions, weather, audio and an expert-review API. The app can report a tentative condition from a usable leaf photo. It cannot establish crop health or growth from image history alone. Rice and maize have substantial errors, especially among visually similar diseases. No production promotion, independent field cohort, physical-device validation or successful current cloud deployment was verified.

This audit was read-only for application files and project data. Its only intended project write is this report. Prior results are labelled historical. A fresh isolated test summary appears in section 17.

## 2. Project Overview

Entry points are `local_dashboard.py`, `src/api/main.py:app` and `main.py` for account, dataset, model and release commands. `src/api` contains the browser shell and HTTP service, `database` the ORM, `src/prediction` and `src/severity` the runtime image code, `src/monitoring` longitudinal logic, `src/recommendations` the guidance catalog integration and AI calls, `src/unknown_disease` expert and consent workflows, and `src/dataset` and `src/training` offline tooling. `datasets`, `models`, `reports`, `tests` and `var` contain evidence and runtime artifacts.

Git baseline at inspection was `main` tracking `origin/main`, HEAD `46323ec`. Recent history includes `b9881a9` mobile PWA, `455abe6` weekly checks, `95654cf` preview and weekly changes, `121a688` five-frame mobile scan and `0ced5ff` weekly documentation, followed by `24df360` and `46323ec`. Existing worktree changes were modified README.md and untracked Prepare-Vercel.ps1. These were preserved.

## 3. Current Technology Stack

Python, FastAPI, Starlette, Uvicorn, Pydantic, SQLAlchemy, SQLite, plain HTML/CSS/JavaScript, browser Service Worker and Web APIs, TensorFlow/Keras, TensorFlow Lite, OpenCV, Pillow, NumPy, Pandas, scikit-learn, Matplotlib, pytest, and Playwright/Edge. Local fallback speech uses eSpeak via a native loader. Optional external services are Open-Meteo and OpenAI Responses. Windows CPU training is evidenced in reports. PostgreSQL operation is NOT VERIFIED despite a configurable database URL.

## 4. Complete System Architecture

```mermaid
flowchart LR
  F[Farmer browser PWA] -->|Bearer token and multipart photos| A[FastAPI]
  E[Expert API client] -->|Expert token| A
  A --> D[(SQLite SQLAlchemy)]
  A --> I[Protected original images]
  A --> P[Decode and quality checks]
  P --> M[Local crop router and Keras classifiers]
  P --> S[OpenCV visible discoloration]
  M --> A
  S --> A
  A --> W[Open-Meteo]
  A -->|Opt-in structured text| O[OpenAI Responses and optional web search]
  A --> T[eSpeak WAV]
  F --> B[Browser speech recognition and synthesis]
  Z[Dataset ZIPs] --> G[Offline inspection deduplication and split]
  G --> K[Train calibrate evaluate and export]
  K --> R[Versioned registry selected by launcher or promotion]
  R --> M
```

The browser owns navigation, consent interaction, camera frames, GPS prompts and presentation. The API owns authentication, validation, storage and external calls. Keras inference runs in the server process. TFLite is a separate export, not the running browser inference engine. The service worker caches public shell files only and does not support offline predictions.

## 5. Actual Application Workflow

```mermaid
flowchart TD
  A[Home camera or upload] --> B[Preview without saved scan]
  B --> C[Crop selection or router]
  C --> D[Quality and model confidence gates]
  D --> E[Short estimate or unknown]
  E --> F[Farmer chooses registered plant and saves]
  F --> G[Photo prediction severity and monitoring row]
  G --> H[History and conditional comparison]
  G -->|Uncertain| J[Unknown case and optional consent]
  K[Weekly selects crop and plant] --> L[Five camera frames with optional GPS]
  L --> M[Review retake and submit]
  M --> N[One weekly report with linked photos]
  N --> H
```

Home preview uses `/scan/preview`. The stored upload performs inference again. Weekly starts with an immediate frame and four five-second gaps, allows cancellation, restart and retakes, and can create a stable child Plant ID in the same transaction. Manual gallery weekly uploads are separately supported. Reading an earlier record uses owner-protected image fetches.

## 6. Backend Implementation

Evidence is `src/api/main.py:create_app` and `schemas.py`, with service implementations named below. Testing refers to repository tests or prior explicit browser evidence. Direct live testing of every route is NOT VERIFIED.

| Method and route | Accepts → returns | Dashboard and evidence |
|---|---|---|
| GET /, /ui/{asset}, /manifest.webmanifest, /service-worker.js | Dashboard request → HTML, allowlisted assets and PWA metadata | Startup and offline shell. test_pwa, test_dashboard and Edge |
| POST /local/session | Loopback dashboard origin and header → farmer bearer token | Local startup only. Hosted mode prompts for an operator-issued token. test_pwa |
| GET /health | No input → status, configured registry, versions and auth mode | Startup. Current probe recorded below |
| POST /scan/preview | Crop and photo plus capture JSON → prediction, growth and severity | Home and camera. test_dashboard confirms no stored image |
| POST /predict | Photo, optional crop → prediction, stored image and case if unknown | API client, Home uses preview. Workflow and prediction tests |
| POST /severity | Photo → stored severity and image ID | Standalone API, dashboard estimates via preview/upload. Analysis tests cover estimator |
| POST /crops, GET /crops | Name, crop and optional profile → registrations scoped to farmer | Registration, scan picker and History. test_voice_profile |
| DELETE /crops/{crop_id} | Owned ID → 204 and hides registration | History. test_voice_profile ownership and repeat delete. Retains observations |
| POST /crop-monitoring/upload | Owned crop ID, photo and capture JSON → saved observation and optional case | Home Save. test_dashboard, test_workflow, test_field_update |
| POST /crop-monitoring/weekly | Owned source, 2–5 photos and metadata → session, report and Plant ID | Weekly. Burst requires five. test_weekly_check and virtual Edge |
| GET /crop-monitoring/weekly/{crop_id} | Owned ID and limit → dated reports and protected photo IDs | Weekly history. test_weekly_check |
| GET /crop-monitoring/history/{crop_id} | Owned ID, limit, offset and ordering → baseline, records and case status | History and local assistant. test_workflow, test_field_update |
| GET /crop-monitoring/progress/{crop_id} | Owned ID → baseline/previous comparability or insufficient data | Backend tested. Current ordinary history emphasizes dated scans and filtering |
| GET /recommendations/{disease_name} | Name and optional crop → matching catalog entries | Catalog API. Dashboard mostly uses guidance embedded in prediction. Source tests verify catalog |
| POST /crop-monitoring/{crop_id}/advice/{scan_id} | Owned scan, language and share → ranked approved action IDs | Preserved individual-scan advice. UI container currently hidden in compact result. test_field_update |
| POST /assistant/chat | Question, bounded turns, language, optional crop/preview/weather and consent → answer, source mode and links | Main chat. test_assistant_chat uses mocked provider |
| POST /weather/current | GPS coordinates or town and language → current weather and hourly advisory | Weather. test_advisory, test_dashboard and earlier live lookup |
| POST /speech | Text and supported language → WAV or 503 | Result/assistant fallback. test_dashboard and test_field_update |
| POST /unknown-cases/submit | Photo and details/consent → case | Standalone alternative. Home uses automatic case from stored upload. test_workflow |
| GET /unknown-cases; GET /unknown-cases/{case_id} | Expert list or accessible case → cases and detail | Expert list API. Detail also used by farmer dashboard. test_workflow |
| PATCH /unknown-cases/{case_id} | Owner revision, symptoms and training consent → updated case | Farmer case control. test_workflow |
| POST /unknown-cases/{case_id}/images | Owner and supplemental photo → attachment | API workflow. Direct dashboard entry NOT VERIFIED |
| POST /unknown-cases/{case_id}/verify; GET /expert/labels | Expert revision, label and suitability; label lookup → review result/catalog | Expert API. No dedicated expert UI. test_workflow |
| GET /images/{image_id} | Owner or authorized expert → protected original | History, Weekly, expert review. test_workflow |
| GET /model/versions | Account token → model registry summaries | API/operations. Direct farmer navigation NOT VERIFIED |

`auth.py` provisions random bearer tokens and stores SHA-256 token hashes. Role and ownership dependencies restrict crop, photo and case operations. `storage.py` validates type/content and dimensions, stores original bytes under generated names and coordinates file/DB rollback. `dataset_expansion.py` requires verified labels, consent, quality and deduplication, with current consent checked again before training. `registry.py` verifies fingerprints, metrics and mobile parity before promotion. Managing experts and promotion is an operator workflow.

## 7. Frontend Implementation

| View or behavior | Status | Evidence and limitation |
|---|---|---|
| Home camera, gallery and preview | IMPLEMENTED AND VERIFIED | dashboard.html, dashboard.js frameFrom/analyze, field.js qualityGuide. Browser virtual preview and uploads. Physical rear camera NOT VERIFIED |
| Crop and Plant ID | IMPLEMENTED AND VERIFIED | Automatic or chosen supported crop. Save targets a registered plant. Create in registration conversation or Weekly. History cards display ID/date/Delete |
| Prediction | IMPLEMENTED AND VERIFIED | Compact crop, tentative label, cause and confidence. Unknown prompts a clearer photo/confirmation. Confidence is not damage percentage |
| Severity and symptoms | EXPERIMENTAL | Severity kept in records and responses, no longer prominent in compact result. Symptoms may be entered/reported. No validated lesion segmentation |
| Recommendations and audio | PARTIALLY IMPLEMENTED | Reviewed guidance and chat, independent result/assistant audio. Live open-ended answers need OpenAI. Browser tests simulate microphone |
| History and photos | IMPLEMENTED AND VERIFIED | Disease/Health views, paginated scans, protected photos and separate Weekly history. Plant removal preserves data |
| Weekly | IMPLEMENTED AND VERIFIED | Current source includes timed capture, file alternative, progress, cancel, retake, linked plant and GPS status. Weekly virtual browser and API evidence |
| Weather and notifications | IMPLEMENTED BUT NOT FULLY TESTED | Separate view and bell. Browser-local preferences/deduplication. Physical permissions and background delivery NOT VERIFIED |
| Navigation and Help | IMPLEMENTED AND VERIFIED | go() switches sections. Home, History, Weekly, Weather and Help. No Leaf Scan navigation |
| Leaf Colour Chart | EXPERIMENTAL | Retained source, hidden page. No normal farmer entry |
| Multilingual controls | PARTIALLY IMPLEMENTED | Central translations and fallbacks. Free text, locations, some backend errors and Tulu gaps remain |

The views are sections of one document with visibility controlled by JavaScript. A new farmer must register or select a plant before saving Home photos. Registration and chat modes share a dialog. These transitions, the five-frame wait on mobile and comparison explanations merit farmer usability trials. Hosted token paste is friction for new users.

## 8. Machine Learning Implementation

`config/images.py:decode_image,image_quality` does bounded image decoding, orientation, RGB, resizing and blur/exposure checks. Training data is RGB 224 × 224; model-specific normalization and train-only random flip, rotation, zoom, contrast and later brightness/translation are in `model_builder.py`. MobileNetV2, EfficientNetB0 and ResNet50 start from ImageNet weights. `train.py` uses class-weighted Adam, checkpoints, early stopping and learning-rate reduction. Offline CLI phases are independent of the web server.

`crop_router.py` trains the three-crop MobileNetV2 selector. `Predictor.predict` uses quality and leaf gating, router when automatic, then a specialized model. `confidence_handler.py` calibrates softmax temperature and checks score, class margin and embedding distance. `confirmation.py` and `leaf_check.py` add local-preview checks for selected models. Unknown and unsupported outputs abstain. `severity_estimator.py` estimates visible discoloration via OpenCV heuristics. It is not a pathogen measurement. Its zero estimate does not establish health.

Read-only SHA-256 verification matched the evaluation fingerprint for 9 of 9 saved Keras classifiers with evaluation hashes.

Available Keras bundles are `crop-router-001` and nine per-crop condition bundles: `cpu-001`, `refit-002`, `field-003` each for rice, maize and wheat. Saved condition heads use ResNet50 features. The comparison includes other backbones in checkpoints. The initial benchmark used two head and one fine-tune epoch. Field-003 used three and two, seed 42, batch 8 maize and 12 otherwise, validation macro F1 for selection. Refit-002 uses regularized class-balanced/unweighted alternatives on frozen features. `evaluate.py` and `export.py` produce metrics, confusion matrices, checksums and Lite parity. Float32 mobile artifacts exist; real phone inference latency and memory are NOT VERIFIED. TFLite export parity does not cover every server-side preview gate.

## 9. Dataset Cleaning and Training

The intake reports identify 24,697 decoded photos: Rice Dataset 21,305; Rice and Maize 852; labeled wheat bundle 1,459 from two nested ZIPs; unlabeled Winter Wheat 1,081. The live ZIP directory lists 21,331, 875, 2, 1,081 outer members respectively, including directories and nested archives. These are inventory counts, not a new full decode. Existing detailed formats and dimensions are in [dataset analysis](dataset-analysis.md) and [intake](dataset-intake.json).

`extraction.py` bounds extraction and handles nested archives; `inspection.py`, `duplicates.py:HashIndex,duplicate_groups` and `preprocessing.py:group_splits` create mappings and hash-grouped splits before augmentation. Reports document 122 byte-identical groups and 1,257 perceptual clusters with different encodings across intake. Those are group counts, not exclusion counts. `data-001` excluded 18,536 offline augmentations, 1,081 unlabeled wheat, 806 rows in conflicting groups, 89 exact repeats, 39 quality failures and 663 ambiguous/out-of-scope rows. A conflicting group does not establish which label is wrong. Wrong-label count from human adjudication is NOT VERIFIED.

|Manifest|Train|Validation|Test|Total|Use|
|---|---:|---:|---:|---:|---|
|data-001|2438|529|516|3483|Baseline and refits|
|data-clean-001|2436|529|516|3481|Two conservative training near-repeats removed|
|field-003 effective selection|2381|529|516|3426|55 alternate views withheld with seeded group sampling|

The field-003 model metadata references the cleaned parent manifest plus group sampling settings. Its runs completed and were evaluated on the existing fixed test partition. No new independent farm cohort or promoted production deployment was verified. Relationship leakage beyond perceptual hashes, such as a shared farm, plant or capture session, is NOT VERIFIED. The unlabeled archive remains inspection-only.

### Verified split inventory

|Class|Clean train|Effective train|Validation|Test|
|---|---:|---:|---:|---:|
|maize::aphid|34|32|8|7|
|maize::curvularia leaf spot|35|34|8|7|
|maize::fall armyworm|35|35|8|7|
|maize::healthy|35|35|8|7|
|maize::maydis leaf blight|35|35|8|7|
|maize::sorghum downy mildew|35|35|8|7|
|maize::turcicum leaf blight|35|35|8|7|
|rice::bacterial leaf blight|32|32|7|7|
|rice::brown spot|35|35|8|7|
|rice::healthy|380|374|82|81|
|rice::leaf scald|240|234|51|51|
|rice::rice blast|386|376|83|83|
|rice::rice leaffolder|180|179|39|39|
|rice::rice skipper|32|32|7|7|
|rice::rice tungro|127|126|27|27|
|rice::sheath blight|35|35|8|7|
|rice::white stem borer|36|34|8|7|
|rice::yellow stem borer|32|31|7|7|
|wheat::healthy|360|342|77|77|
|wheat::leaf rust|221|216|48|47|
|wheat::nitrogen deficiency|96|94|21|20|

- baseline manifest split overlaps by group, source hash, processed hash and identical perceptual hash [0, 0, 0, 0]. Cross-partition perceptual hash pairs within radius 5 = 0.
- clean manifest split overlaps by group, source hash, processed hash and identical perceptual hash [0, 0, 0, 0]. Cross-partition perceptual hash pairs within radius 5 = 0.
- effective manifest split overlaps by group, source hash, processed hash and identical perceptual hash [0, 0, 0, 0]. Cross-partition perceptual hash pairs within radius 5 = 0.
- Inspection contains 24,697 decoded image rows, 0 decode exclusions, 122 exact and 1257 near-duplicate sets.
- Validation and test record lists are identical across the three manifests: True.

## 10. Model Performance

All figures below come from the saved evaluation bundles, with the crop given. Macro averages give each class equal weight. Rejection uses that bundle’s confidence, margin and embedding gate. False healthy and false disease are raw counts from the confusion matrix before rejection. False disease includes a healthy leaf labelled as any nonhealthy class.

|Bundle and full confusion matrix|n|Accuracy|Macro P|Macro R|Macro F1|Weighted F1|Reject|Correct among accepted|False healthy|False disease|Keras MiB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|[maize-cpu-001](../models/versions/maize-cpu-001/evaluation.json)|49|65.31%|0.624|0.653|0.627|0.627|46.94%|88.46%|4|2|200.9|
|[maize-field-003](../models/versions/maize-field-003/evaluation.json)|49|63.27%|0.613|0.633|0.617|0.617|36.73%|80.65%|1|1|200.9|
|[maize-refit-002](../models/versions/maize-refit-002/evaluation.json)|49|73.47%|0.780|0.735|0.741|0.741|28.57%|82.86%|0|1|90.7|
|[rice-cpu-001](../models/versions/rice-cpu-001/evaluation.json)|323|65.33%|0.715|0.753|0.722|0.649|59.44%|80.92%|34|16|201.0|
|[rice-field-003](../models/versions/rice-field-003/evaluation.json)|323|69.66%|0.761|0.718|0.720|0.695|48.61%|81.93%|27|13|201.0|
|[rice-refit-002](../models/versions/rice-refit-002/evaluation.json)|323|70.59%|0.760|0.768|0.758|0.704|42.41%|86.02%|24|12|90.7|
|[wheat-cpu-001](../models/versions/wheat-cpu-001/evaluation.json)|144|97.22%|0.958|0.958|0.958|0.972|13.19%|97.60%|2|2|200.8|
|[wheat-field-003](../models/versions/wheat-field-003/evaluation.json)|144|97.92%|0.964|0.975|0.969|0.979|11.11%|97.66%|1|2|200.8|
|[wheat-refit-002](../models/versions/wheat-refit-002/evaluation.json)|144|97.92%|0.964|0.975|0.969|0.979|13.19%|98.40%|1|2|90.6|

The benchmark reproduces rice 65.33%, maize 65.31% and wheat 97.22% for cpu-001. Field-003 raises rice accuracy to 69.66%, while macro F1 slips from .722 to .720. Maize falls to 63.27%; wheat rises to 97.92%. The validation-selected maize ResNet50 underperforms. Its EfficientNetB0 alternative hit 75.51% on the same examined test set, which calls for fresh evaluation before selection. Validation and test results cannot be mixed.

The [full architecture comparison](field-003/architecture.md) links every checkpoint comparison and provides warm batch-one Keras CPU latency and artifact sizes. The baseline timings were 140.7 ms rice, 135.7 ms maize and 159.0 ms wheat. The field-003 ResNet50 timings were 138.2, 337.7 and 196.3 ms. Those are measurement-run latencies, not browser end-to-end or device promises. Every evaluation JSON linked above includes ordered labels, the complete numeric confusion matrix and individual class support, precision, recall and F1. [Per-class deltas and Lite parity](field-003/selected.md) are also published separately.

Most concerning classes include maize Maydis leaf blight (field-003 recall 14.3%) and maize Curvularia and Turcicum (28.6% each). Rice sheath blight dropped to 42.9%, rice blast rose to 65.1% but 16 of its 83 examples ranked healthy, and leaf scald recall was 58.8%. Rice field-003 still returned eight false healthy answers after gating. Wheat field-003 returned one false healthy case. Class support is small on several conditions, so one error materially changes metrics.

Historical [original-photo replay](detection-comparison.md) tested the full path on 516 images. A later [reviewed replay](audit-reviewed.json) recorded 214 correct, 13 wrong and 289 unresolved versus 202 correct, 14 wrong and 300 unresolved for the earlier policy. That revisited benchmark supports the reported run only. The current mixed preview is a different combination. Independently sourced performance and a fresh end-to-end replay are NOT VERIFIED.

## 11. Crop Growth Monitoring

| Capability | Status | Evidence and boundaries |
|---|---|---|
| Stable plant and repeat photos | IMPLEMENTED AND VERIFIED | Crop identity and profile; weekly child ID creation and atomic save in weekly_upload. Existing ID is reused |
| Plant dates and growth stages | PARTIALLY IMPLEMENTED | CaptureInput and stage_of use farmer-reported stage or observable whole-plant signs. No image-trained stage model |
| Timeline | IMPLEMENTED AND VERIFIED | Dated Home scans and distinct weekly observations, with older images and protected original retrieval |
| Previous/current photo comparison | PARTIALLY IMPLEMENTED | compare_observations checks leaf tag, side, angle, light, distance, class/model, brightness and framing. Both views can be displayed. Timed bursts do not supply independently verified leaf correspondences |
| Disease or physiological progression | EXPERIMENTAL | Comparable masks can support visible-area change only. Weekly consensus requires a majority and rejects conflicting accepted labels. No proven biological progression or growth-rate measurement |

## 12. Weather and GPS

`weather.py:current_weather,advisory` consumes manual town search or GPS from `dashboard.js:lookup`. Open-Meteo supplies time, temperature and hourly forecast. Rain, wind, humidity and high-temperature signals feed browser advisories. Smart Spray Window uses forecast risk and product-label reminders; it does not guarantee safe conditions. Earlier live town lookup is evidenced; live service and physical phone GPS were NOT VERIFIED during this audit.

Temperature may be saved by opting into the preview weather reading on a Home scan. It is not mandatory or attached to every scan. Weekly captures GPS and accuracy at start when available, with registered field fallback. Exact coordinates are stored in private capture JSON; summaries show availability. Browser notifications require permission and an open app to evaluate weather. Preferences/deduplication are local. There is no push infrastructure, background scheduler, physical sensor, IoT integration or actual soil-moisture measurement.

## 13. OpenAI Integration

**IMPLEMENTED BUT NOT FULLY TESTED.** `src/recommendations/advice.py:prioritize,chat_answer` calls the backend Responses API using environment-only OPENAI_API_KEY and optional OPENAI_MODEL, default gpt-4.1-mini. The browser sends its bounded recent turns and explicit share choice to FastAPI. The server may enrich a selected owned crop with variety, planting date, stage, two latest results, latest weekly report and available weather. Client preview/temperature context remains supplied data. It does not send photographs or raw GPS in this path. API requests use store=false, a timeout and a constrained agriculture prompt. Chat returns answer, source mode and validated HTTPS links from completed search annotations. The legacy per-scan endpoint ranks approved action IDs. Local catalog guidance and scan summaries are available without an external key. A real current OpenAI request, language quality, live web citations and an authorized production key are NOT VERIFIED. No credentials are included in this report.

## 14. Languages and Audio

`languages.js` centralizes English, Kannada, Telugu, Malayalam and Tamil farmer-facing strings. Hindi remains selectable. Tulu has partial Kannada-script text plus an explicit English fallback, with no verified Tulu voice. Scientific labels still use canonical model IDs internally. Remaining scope includes free-text and server errors, external locality names, regional phrasing, and native-speaker validation. Full translation coverage is **PARTIALLY IMPLEMENTED**.

`assistant.js` uses browser SpeechRecognition or webkitSpeechRecognition and fills the text field for review. The registration flow also reads one question and accepts spoken confirmation. `dashboard.js:speak` selects browser synthesis by locale and falls back to authenticated `/speech` when needed. `speech.py:synthesize` generates WAV with eSpeak. Prediction Listen has pause/resume/replay/stop; assistant has separate playback/toggle. Hardware microphone recognition and real pronunciation quality across target phones are NOT VERIFIED. Simulations and local synthesis tests establish software plumbing only. Recognition can use an external browser service.

## 15. Leaf Colour Scanner

**EXPERIMENTAL.** `field.js:autoChart,matchChart,scoreChart` and preserved chart HTML implement guided capture, a fixed-layout six-reference sample, CIE Lab comparison, frame variation/clipping screening and manual fallback. The automatic path assumes a reference strip and leaf at expected coordinates. It is not a general chart/leaf detector. A controlled physical card trial and camera/comparable white-balance calibration are NOT VERIFIED. A score 1–6 is a colour estimate, not diagnosed nitrogen deficiency. Crop/stage notes and qualitative guidance remain. No validated kg/acre fertilizer output exists. The page is intentionally hidden from navigation.

## 16. Database Architecture

`database/database.py` uses SQLAlchemy sessions and enables SQLite foreign keys. `initialize` uses metadata create_all. Read-only PRAGMA quick_check returned ok and foreign_key_check returned no rows. The schema contained 15 tables. No migration, data values or private counts were written or exposed.

| Table | Keys and important contents |
|---|---|
| farmers | id PK; unique handle, role, token hash and active state |
| crops | id PK; farmer FK, plant name, crop type, baseline image FK |
| removed_crops | crop_id PK/FK; logical removal preserves history |
| crop_profiles | crop_id PK/FK; JSON profile and optional internal parent/field location |
| uploaded_images | id PK; owner FK, unique storage path, hash, format and timestamp |
| disease_predictions | image_id PK/FK; public outcome and private candidates |
| severity_records | image_id PK/FK; severity outcome |
| daily_monitoring | id PK; crop FK, unique image FK, capture timestamp and JSON |
| weekly_checks | id PK; crop FK, unique crop/week, report and JSON photo IDs/hashes |
| training_labels | id PK; canonical label details |
| unknown_disease_cases | id PK; farmer FK, unique image FK, symptom fields, revision, consent and verified label FK |
| additional_case_images | composite case/image PK with both FKs |
| expert_reviews | id PK; case, expert and optional label FKs; decision, suitability and reviewed time |
| verified_training_images | id PK; case and label FKs, unique case/dataset version, hash and copy path |
| model_versions | id PK; dataset version, scope, backbone, evaluation and registration time |

Weekly JSON photo IDs/internal parent links are not individual relational FK columns. The API also stores a DailyMonitoring row per weekly image. No persistent chat table, SQLite sensor table or server notification outbox exists.

## 17. Testing Results

Fresh run in temporary test databases with bytecode and pytest cache disabled. **44 passed, 0 failed, 0 skipped, 107 warnings in 198.34 seconds.** Both Node fixture scripts, tests/voice.cjs and tests/field.cjs, exited successfully. API tests cover authentication and ownership, crop/history/weekly storage, verified-case workflows, consent, OpenAI fixture responses, location fallback and weather. Dataset tests cover preparation and manifest integrity. The ML suite covers model construction, checkpoint/training fixtures and Lite conversion. Archived benchmark metrics were read and checked rather than regenerated.

Previously verified in saved reports and test scripts: virtual camera and timing, simulated location/input and notification tests, Edge at mobile and desktop sizes, five-language text/audio requests, live manual weather lookup in an earlier run, historical original-photo replay and SHA checks, actual Keras/TFLite test conversion and numerical parity. Browser camera and voice use fixtures or simulated device feeds where stated. No fresh full mobile browser run was performed during this read-only audit. Automated line coverage was not measured. Physical camera, microphone, real GPS, card, external field performance and cloud deployment are NOT VERIFIED.

The direct read-only laptop health probe was refused on port 8000. Current running loaded models are therefore NOT VERIFIED. The saved local launch registry and latest observed preview in the implementation history select rice-refit-002, maize-cpu-001 and wheat-refit-002, plus crop-router-001 and a maize secondary check. That is configuration/historical evidence, not proof of a live process. The default production registry path and local override are separate. A Vercel setup helper and Render blueprint exist; previous Vercel/Render checks did not show a working deployment.

## 18. Security and Reliability

- **Access and credentials.** Bearer hash, roles, owner filtering and original-image file containment are implemented. Browser token persistence uses localStorage. Hosted deployment needs TLS, token lifecycle management and stronger session and abuse controls. Rate-limit coverage across authenticated AI/inference endpoints is NOT VERIFIED. Browser CSP and allowlisted static assets mitigate common UI exposure. The public recommendation catalog and health metadata are intentional API surfaces.
- **Sensitive media and GPS.** Exact GPS is excluded from weekly summaries; access still depends on database/file controls. Raw original photos may retain embedded metadata, including EXIF location. Data retention, backup/restore, precise location lifecycle and a deletion workflow for stored media are incomplete. Logical crop removal keeps existing data.
- **Upload sizing.** The per-file cap is 12 MiB, while weekly middleware allows 49 MiB total. Five near-cap files cannot fit. Browser per-file checks do not fully reconcile this. Unsupported types, poor quality and compressed-image dimensions are checked with separate runtime and offline policies.
- **Reliability.** Weather and speech handle service failures; OpenAI has a fallback, web-tool rejection retry, timeouts and checked citations. File/DB rollback reduces partial saves. Worker restarts, concurrency and production backup are NOT VERIFIED. The Keras model cache can be memory heavy, and first inference can be slow on CPU.
- **Model governance.** Offline validation, versioned bundles, checksums and promotion policy exist. Local preview bypass and mixed models must remain distinguishable from production. Weak-class and OOD acceptance cannot be inferred from the health endpoint. Source-specific bias and repeated use of the same holdout remain material risks.

## 19. Implemented Features

**IMPLEMENTED AND VERIFIED** with a mixture of automated fixture tests, saved run evidence and earlier browser checks:

- Roles and owner scoping, register and hide a plant, protected image delivery and dated scan history.
- Single-photo preview/save, compact prediction and explicit uncertainty, separate weekly five-photo session and stable Plant ID.
- Weekly transaction and consent-aware cases; expert-review API and consent-gated training expansion code.
- Local model training, the original and cleaned benchmarks, checkpoint and export infrastructure.
- Current frontend separation and notifications panel. The UI shell is installable over HTTPS.

## 20. Partially Implemented Features

- **PARTIALLY IMPLEMENTED:** growth monitoring and longitudinal comparison. Capture metadata and matched-area comparisons exist. Whole-plant progression inference does not.
- **IMPLEMENTED BUT NOT FULLY TESTED:** GPS, weather and notifications on physical phones, open-ended OpenAI/web lookup, and speech interaction on target devices.
- **PARTIALLY IMPLEMENTED:** multilingual experience, Tulu, farmer onboarding and expert UI. Full translation/human terminology checks and an expert dashboard are absent.
- **EXPERIMENTAL:** severity masks, guided colour-chart scores, local preview uncertainty heuristics, and crop health inference from burst consensus.

## 21. Missing Features

| Feature | Status | Evidence and impact |
|---|---|---|
| Independent farm and unknown-image cohort | NOT IMPLEMENTED | Reports evaluate supplied collection holdouts; outside-distribution release evidence absent |
| Annotated leaf/lesion masks and longitudinal stage ground truth | NOT IMPLEMENTED | Severity and progression cannot be considered field validated |
| Expert web workbench and remote team workflow | NOT IMPLEMENTED | Role-controlled endpoints exist |
| Push/background notification delivery and alert history | NOT IMPLEMENTED | Browser preferences and active-page checks only |
| Validated fertilizer rate recommendations | NOT IMPLEMENTED | Chart gives experimental colour and qualitative guidance |
| Soil-moisture field value | UI ONLY / PLACEHOLDER | Help reserves future hardware. No sensor values are generated |
| Production rollout and operations acceptance | NOT VERIFIED | Blueprint and optional gateway script exist; previous endpoint checks blocked deployment |

## 22. Current Technical Problems

1. Weak maize and rice conditions, modest maize support and rice false-healthy risk remain significant. Unknown outcomes are frequent on original photos.
2. Automated burst frame tags are indexes and cannot establish matching leaves, distance, viewpoint or light across weeks. Repetition alone is not independent evidence.
3. The five-file weekly UX and aggregate server limits disagree. An overly long session can fail late after capture when photos exceed the total cap.
4. Current UI localizes core workflows but mixed language remains in Tulu, service errors and certain free-text paths. Device voices and GPS permissions vary.
5. Some documentation is historical. In PROJECT_STATUS.md the older Top-bar assistant entry describes the pre-chat flow and Read Aloud in Help. The current header has the speaker and chat endpoint. Its old test counts are point-in-time. Earlier locally selected model statements must not be used as current deployment evidence. PROJECT_STATUS.md was left unchanged.
6. Hosted backend, active production registry, rollout account access and model transfer need verification before a public release. Neither a project spec nor a working laptop is production proof.

## 23. Remaining Development Priorities

| Priority | Current gap and why it matters | Next work and files |
|---|---|---|
| Critical | False healthy and confusion among rice and maize conditions can mislead farmers | Lab/expert label a fresh field cohort with farm/device groups, known conditions and unfamiliar negatives. Audit rice blast/scald/tungro and maize Maydis/Turcicum/Curvularia. Use src/dataset, src/training/evaluate.py and config/promotion_policy.json |
| Critical | Public operation lacks verified hosting, model promotion and abuse/retention controls | Validate persistent backend, verified model rollout, backup, access/rate limits and HTTPS on device. render.yaml, Prepare-Vercel.ps1, auth.py, storage.py, registry.py |
| High | Scanner can reject useful narrow leaves or time out/oversize on phones | Audit framing gate decisions on new phone captures, align five-file budget, make retries resumable and test real rear-camera/GPS permissions. field.js, dashboard.js, main.py, leaf_check.py |
| High | No reliable stage trajectory or masked disease progression | Gather repeat plant/leaf IDs, controlled capture references, scale/lighting and annotation. Establish comparability and uncertainty with experts. crop_monitor.py, growth.py, weekly_check.py and severity_estimator.py |
| High | Small and uneven training sets and limited acceptance calibration | Add independent, expertly checked data and hard negatives. Compare validation-selected lightweight backbones with balanced sampling and calibrate accepted precision/coverage. train.py, confidence_handler.py, field_compare.py |
| Medium | Communication of uncertainty and regional languages remains unverified | Test native speakers, low-literacy use, TTS quality, denial paths and live OpenAI/Web calls. languages.js, assistant.js, speech.py and advice.py |
| Medium | Expert workflow is API-only and weather alerts lack background delivery | Add expert workbench and consent audit export. Evaluate opt-in notification scheduling and server delivery history before claiming push. expert_review.py, main.py, field.js |
| Low | Chart retained but hidden, provenance and visual accessibility need work | Complete controlled chart/lighting validation, translated guidance and usability iteration before restoring the entry. field.js, dashboard.html |
| Future hardware integration | Soil moisture has no real source or storage | Define device identity, authenticated telemetry, calibration, field linkage and retention when physical sensors are available. New engineering phase |

## 24. Recommended Next Development Phase

1. Collect and adjudicate a fresh, independent rice and maize field test set with unfamiliar inputs.
2. Measure raw and accepted error by class, isolate false healthy and leaf-gate failures, then improve models and recalibrate on separate data.
3. Validate the single-photo and five-photo workflows on physical phones, including permissions, upload limits and retries.
4. Pilot repeated scans with stable plant and leaf identities and manually annotated severity before advancing growth claims.
5. Establish the HTTPS backend, production release gates and operational controls, then verify end-to-end on a phone before public rollout.
