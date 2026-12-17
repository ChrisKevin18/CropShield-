# CropShield AI project status

## Five-photo Weekly Crop Check

Weekly is the only entry point for the five-photo camera. The first frame is immediate and the other four follow at five-second intervals. The preview has a countdown, progress, a cancel control and individual retakes. Existing plants keep their ID. Choosing New plant creates a linked plant and saves the first observation in the same transaction. The single-photo Home scan remains available and saves to an already registered plant.

The camera records frame times and requests GPS once at the start. If GPS fails, an available registered field location is used as an approximate fallback. The report displays location availability only. Coordinates and accuracy are stored with private observations. A weekly condition is shown only with agreement from a majority of the photos and no conflicting accepted condition. Its confidence summarizes the agreeing model outputs. Automatic frames lack verified leaf angle, lighting and distance, so the app does not use them to infer a growth or disease trend. Weekly History still lets farmers inspect those images side by side.

## Conversational farming assistant

The top-bar microphone opens chat. Register a plant remains in the same dialog. Speech input fills the question box for review before sending. Follow-ups use the most recent eight turns from the current browser session and language. The assistant can use a current scan and an owner-checked plant's profile, two latest scan results and latest weekly report. Recently retrieved weather can be included. OpenAI sharing requires the in-dialog checkbox and a backend OPENAI_API_KEY. With sharing disabled or the service unavailable, the assistant can give local scan guidance and clearly identifies the limits of that fallback.

Web search uses the existing OpenAI Responses API integration and renders only citations from completed search output. Answers without a completed search carry a knowledge or local guidance label. The header speaker reads the latest assistant answer and stops on a second tap. A separate result speaker reads only the compact scan result. Leaf Scan remains in the source with its navigation entry removed.

Set OPENAI_API_KEY in the backend process environment before launching the server. OPENAI_MODEL remains optional. No key is required for scan prediction, registration, history or local speech. No external provider call was verified with a real key in the local test environment.

Verification passed 43 Python tests. Headless Edge at 320 and 1,280 pixels checked the header, short prediction, exact prediction audio request, typed and simulated voice chat, follow-up context, Tamil response and speech request, source links, registration and the notification panel. The separate weekly mobile check passed. Browser chat used simulated OpenAI answers and speech audio requests. The Python suite exercised the existing local speech engine.

## Top-bar assistant

The microphone in the header opens the existing registration conversation. **Ask about scans** in the same dialog uses the selected plant and the existing owner-protected history API. It reads the latest saved prediction, the previous result for comparison, or a reviewed next step. Unrecognized questions prompt the farmer to clarify. The five requested languages share the existing speech controls and localized text. Read Aloud remains available in Help, and the header bell still opens weather alerts and weekly reminders.

Scan questions are handled locally with intent matching and saved prediction data. General agricultural questions and open-ended OpenAI conversation are outside this flow. The existing opt-in OpenAI advice for individual saved scans remains available. No history is sent to OpenAI by the header assistant.

## Voice registration and weekly updates

Open Talk to CropShield from the dashboard. The assistant asks one question at a time and confirms the recognized value before moving on. The final review is the only step that calls the existing farmer-authenticated POST /crops endpoint. Use Back to revise earlier responses, Skip for optional details and Close to pause. Confirmed draft answers stay in this browser. Browser speech recognition may use an online service. Typed answers and crop and stage options are available whenever speech fails. Exact planting dates require a year. Age is calculated when an exact date is available. Existing scan forms remain available.

English, Tamil, Telugu, Kannada and Malayalam conversation flows passed in Edge using simulated recognition. These checks do not establish microphone or dialect accuracy. Speech output uses the existing local WAV endpoint. The existing database now adds one optional profile row tied to the crop. The profile retains the confirmed values. Stable identity details carry into scans and weekly checks, while current observations remain editable. Opt-in OpenAI guidance can include crop variety with the existing structured scan details.

Manual weekly uploads accept 2–4 pictures in the dashboard. The existing five-frame automatic camera option is retained. Use separate photos of different views for stronger evidence. Guided automatic leaf colour matching requires a horizontal six-shade reference above a horizontal leaf and can abstain. Synthetic positive and incomplete-card cases passed. Physical card and field calibration remain pending.

Weather alerts use forecast data from the location selected on the weather page. Heat screening uses provisional crop and stage thresholds, with separate heavy rain, wind, humidity and dry forecast notices. Notification preferences and same-day suppression are browser-local. This feature checks while the app is running. It has no scheduled background delivery or server alert history. Forecast and deduplication checks use simulated data.

The local [architecture comparison](reports/field-003/architecture.md) is complete. The [selected model results](reports/field-003/selected.md) show rice accuracy 69.66% versus 65.33% baseline, with macro F1 0.720 versus 0.722. Maize selected accuracy fell to 63.27% from 65.31%. Wheat reached 97.92% versus 97.22%. These use the supplied held-out data. An independent field cohort is still missing. No model was promoted in this update.

## 17 December 2026 · Field 003

### Verification and measurements

The split test runs passed 30 non-ML and 2 TensorFlow tests. The Node quality and colour tests passed, including dark, yellow, brown and obscured fixtures. Headless Edge on a 360-pixel viewport tested a virtual camera, uploaded validation wheat photo, automatic prediction, estimated heading, manual flowering correction, Plot A history, two saves, uncomparable photos, manual LCC, GPS denial, live Mysuru weather, speech playback with pause/resume/replay/stop for six languages, the Tulu fallback and simulated microphone and permission denial. Desktop overflow was checked at 1350 pixels. No physical phone or GPS acquisition was tested. OpenAI was tested with simulated success, unavailable service, missing credentials, unsupported output, wrong language, uncertain diagnosis and isolation between accounts. A real API key was unavailable.

See [matched classifier results](reports/field-003/selected.md) for completed crops. The validation-selected maize ResNet50 scored 63.27% on 49 test images versus 65.31% previously. Only 1 of 7 Maydis cases was classified correctly. Its 31 accepted estimates included six errors. Its export matched on all 32 validation parity checks. It remains offline. After a host interruption the preview returned HTTP 200 and the run resumed from the saved maize and rice checkpoints. Follow the [resumed log](reports/field-003/resume.log) and [phase](reports/field-003/progress.json). The additional architecture benchmark runs after exports. Its score-only comparison uses a different rejection rule from the deployed preview. The command `python -u -m src.training.field_run --compare` resumes both jobs after interruptions. Do not run it while the current job is active.

### What changed

The [implementation audit](reports/implementation-audit.md) and December 16 measurements below describe the previous preview. The server at [127.0.0.1:8000](http://127.0.0.1:8000/) uses the existing FastAPI, SQLAlchemy and SQLite stack, crop router and cpu-001 heads with local secondary checks. The local registry remains separate from production. The original 12 tables, user roles, protected images, consent, expert review, manual deployment process and rollback remain in place. The local database passed SQLite quick and foreign-key checks. No schema migration was necessary.

1. **Scanner.** Five independent views share the same camera and browser session. The home view shows only language, scanning, upload, instructions and navigation. The camera requests the rear lens, displays a frame, samples motion, exposure, shadows, framing and texture, and requests stable transient predictions. The centre obstruction check and leaf screen are heuristics. Gallery and capture start a preview. Confirm the crop and use Save to create a monitoring record. Preview frames never enter history. An uncertain saved scan enters expert review. Training consent is a separate choice. Existing direct API endpoints such as /predict retain their own storage behavior.
2. **Growth and history.** Choose a plant ID and optionally enter field, variety, age and planting date. Under Growth stage, choose a visible whole-plant sign or a manual stage. The manual choice overrides the estimate. The estimate uses reported structures, never a guessed age or a leaf-only image classifier. Growth observations are stored in DailyMonitoring.capture. The history shows the first and latest results, previous recommendations by opening the record, dated photos and expert status. Area changes require matched framing, leaf, capture, diagnosis, method and field context. The values describe experimental visible discoloration. They cannot establish recovery or deterioration independently. See [IRRI](https://education.irri.org/wp-content/uploads/2022/10/RKB-v2.pdf), [maize growth](https://extension.umn.edu/agriculture/crop-production/corn/growth-and-development) and [wheat growth](https://extension.umn.edu/agriculture/crop-production/small-grains/spring-wheat-growth-and-development-guide). Local phenology and regional recommendations still require validation.
3. **Weather and leaf colour.** The weather view uses Open-Meteo GPS or town search with timestamps, hourly information, current versus peak rain, wind and advisory risk windows. The lowest-risk time still requires checking local conditions and the product label. The leaf page uses a separate camera mode without disease inference. Capture a flat leaf and six-panel reference in even shade, tap the six panels in sequence, then the leaf. Lab distances, sample variation, clipping and ambiguous matches control whether an estimate is shown. The manual scale is unvalidated. No coin or white-paper correction, fertilizer quantities or soil-moisture inference.
4. **Languages and audio.** English, Hindi, Kannada, Telugu, Malayalam and Tamil use the central src/api/languages.js catalog. Non-English recommendations use localized reviewed summaries. Tulu has a partial Kannada-script vocabulary and a visible English fallback. Native speakers have not verified translations. Tulu playback and dictation show an unsupported message. No silent voice substitution. Speech playback uses the matching browser voice or server eSpeak. Browser microphone recognition may use an internet service. The farmer controls play, pause, resume, replay and stop.
5. **Optional OpenAI guidance.** The API route POST /crop-monitoring/{crop_id}/advice/{scan_id} requires a farmer token and ownership. It prioritizes recommended actions for identified conditions with existing guidance. The backend sends structured text only when Share is checked and the farmer requests advice. This can include symptom notes, recent weather, irrigation, prior fertilizer, stage, previous condition, temperature and experimental area. Avoid personal details in notes. No photo, raw coordinates, field IDs, user IDs or keys are sent as observation fields. The [Responses API](https://developers.openai.com/api/docs/quickstart) uses store=false and [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs). Only approved action IDs in the requested language are rendered from local text. The service never displays model-written chemical instructions or diagnoses. Explanation, symptoms, precautions and prevention remain local. Errors, unknown scans, missing consent or missing credentials keep local guidance. This is constrained prioritization, not an open-ended agricultural chatbot.

### Local setup and offline training

See README.md for dependency installation. From D:\CropShieldAI use the existing environment or install requirements.txt, requirements-ml.txt and requirements-test.txt. Start one server with `./Start-CropShield.ps1`. Set OPENAI_API_KEY in the backend process environment only if wanted. OPENAI_MODEL defaults to gpt-4.1-mini. [.env.example](.env.example) documents names only. The launcher does not parse dotenv files. Use localhost on this machine. Phone camera and GPS require a secure context and an authenticated deployment. Do not expose the loopback auto-login to the LAN.

The original ZIPs, unlabeled winter wheat archive and frozen holdouts remain unchanged. [Class and split report](reports/field-003/dataset.md), [review sheet](reports/field-003/review/similar.jpg), [quality flags](reports/field-003/review/flagged.json), [excluded conflicts](reports/field-003/review/label-conflicts.json), [effective split manifest](datasets/processed/data-clean-001/field-003.json) and [alternate views](reports/field-003/review/alternate-views.json) document the audit. Visual review of the sheet found recurring backgrounds and thin leaves. The dark flagged wheat image still contains a leaf and was retained. No class was reassigned. Group sampling with seed 42 selects 2,381 training images and reserves 55 alternate views without deleting them. Validation has 529 images and test has 516. The model fingerprint refers to data-clean-001 plus the group sampling setting. The derived manifest records effective membership. Grouping cannot guarantee independence of farms or plants without source IDs.

The classifier uses RGB 224 × 224 inputs, backbone-specific normalization, training-only horizontal flips, small rotation, translation, zoom, brightness and contrast. Class-weighted Adam uses 0.001 for three head epochs then 0.00001 for two fine-tuning epochs, with the last 30 backbone layers eligible except batch normalization. Batch size is 8 for maize and 12 otherwise. This is a bounded CPU comparison. Early stopping, learning-rate reduction and restart checkpoints remain enabled. Each backbone's best validation loss checkpoints compete by validation macro F1, breaking ties by loss. Temperature, confidence and distance calibration use training and validation only. The shared test benchmark has been examined in previous work, so collect a fresh external field cohort before release. The policy requires independent OOD samples and a manual decision.

~~~powershell
$env:PYTHONPATH="$PWD\.dev-deps;$PWD\.test-deps;$PWD"
$env:KERAS_HOME="$PWD\models\.keras-cache"
$env:TF_ENABLE_ONEDNN_OPTS="0"
python -m src.dataset.verify_field
python -m src.dataset.field_manifest
python -u -m src.training.field_run
python -u -m src.training.field_compare
python -m pytest -q
node tests/field.cjs
python tests/browser.py
~~~

Run these sequentially. Do not start a duplicate training process. The browser test uses installed Edge, playwright-core from .install-temp/browser/node_modules and temporary SQLite. It exercises actual local inference, virtual video, simulated permission denial and speech input. Hardware, production credentials, physical chart, native translations and external field performance have not been verified. [Training phase](reports/field-003/progress.json) and [epoch log](reports/field-003/train.log) show actual background progress. Derived reports are under reports/field-003, reports/runs and models/tensorflow_lite. Nothing here changes production automatically.

## Cleaned training set

Use [data-clean-001](datasets/processed/data-clean-001/manifest.json) for the next training run. The existing models and the historical evaluation below still use data-001. No raw files, farmer images or benchmark records were deleted.

Of 24,697 decoded source images, data-001 already excluded 21,214 including 18,536 offline augmentations, 1,081 unlabeled winter wheat pictures, 806 possible duplicate-group label conflicts, 89 exact repeats, 39 quality issues and 663 ambiguous or out-of-scope images. Those are mutually exclusive intake categories.

For the new version, src/dataset/clean_training.py screened the 50 multi-image training groups. It kept the sharper example first using the existing Laplacian score and compared RGB pixels at training resolution. The conservative rule requires mean absolute channel difference at most 4/255 overall and at most 15/255 in every 16 × 16 tile within the same label and group. Two likely repeats were excluded, one rice leaffolder and one healthy wheat. [Pair-level decisions](reports/training-cleanup.json) include the retained filenames. Similar backgrounds, classification errors and low prediction confidence alone were not exclusion criteria. This heuristic cannot detect every bad label.

The new version contains 2,436 training, 529 validation and 516 test images across 21 classes. Use `python main.py train --manifest datasets/processed/data-clean-001/manifest.json --scope rice --version rice-clean-001` in the project environment, changing both crop and model version for maize and wheat. Check with `python -m pytest -q tests/test_dataset.py tests/test_clean_training.py`. Training and performance comparisons are separate steps. No gain is assumed.

## December 16, 2026 · Local dashboard audit and verification

The [before-change audit](reports/implementation-audit.md) covers all 29 requested features, evidence, missing capabilities, dependencies and recommended work. The existing FastAPI, SQLite, Keras, browser dashboard, expert review, opt-in data expansion and model registries were retained. No new training, production promotion, schema change or reclassification of farmer records. The 1,081 unlabeled Winter Wheat photos remain inspection-only.

### Detection on the supplied images

The [fresh TensorFlow Lite evaluation](reports/audit-mobile.json) measures the classifier given the correct crop on processed test images. Accuracy and macro F1 were 65.33% and .722 for rice, 65.31% and .627 for maize, 97.22% and .958 for wheat. See the [audit](reports/implementation-audit.md) for precision, recall and leakage checks. These numbers exclude camera, crop selection and abstention. The mobile exports do not include the new review step.

The [automatic scan replay](reports/audit-reviewed.json) checks original file hashes, input restrictions, leaf screening, the crop router and condition models. Each outcome counts once. False healthy is a subset of wrong answers. The comparison uses the same 516 test originals for each policy.

|Crop|Images|Correct before → now|Wrong before → now|Unresolved before → now|False healthy before → now|
|---|---:|---:|---:|---:|---:|
|Rice|323|77 → 89|9 → 10|237 → 224|7 → 3|
|Maize|49|14 → 14|3 → 2|32 → 33|1 → 0|
|Wheat|144|111 → 111|2 → 1|31 → 32|1 → 0|
|Total|516|202 → 214|14 → 13|300 → 289|9 → 3|

The updated preview answered 227/516 (44.0%). Of these, 214/227 were correct (94.3%). Only 41.5% of **all** photos received a correct answer. Unresolved outcomes include 7 unsupported uploads, 25 leaf checks, 39 crop routing checks, 202 condition checks and 16 second-opinion failures. The test set contains known classes. It cannot measure rejection of genuinely new diseases.

Seven errors involved rice blast, including all three false healthy results, two scald and two tungro predictions. The other rice mistakes involved scald, tungro and yellow stem borer. Both maize mistakes were Maydis leaf blight called Turcicum blight or fall armyworm. One healthy wheat leaf was called nitrogen deficient. Prioritize new independently labeled field images for these classes, including difficult negative examples and unfamiliar crops.

**Exploratory results.** Requiring both heads for healthy results reduced validation errors among healthy calls from 8/131 to 1/121. The [first test replay](reports/audit-originals.json) also allowed narrow blades and produced 215 correct, 18 wrong and 283 unresolved. After seeing that result I required agreement for all recovered blades. The final replay therefore reuses an observed test set. Validate on fresh farms and devices before release. Both heads share features and can make the same mistake.

### Changes and checks

- The local cpu-001 preview uses the existing refit-002 heads for confirmation in src/prediction/confirmation.py, predict.py and local_dashboard.py. Weight fingerprints and model, label and dataset compatibility are checked. The leaf_check.py fallback uses geometry, texture and color. It cannot certify plant identity or estimate an affected area. Severity remains experimental.
- In src/api/dashboard.html, dashboard.js, field.js and languages.js the scan control is central, secondary controls appear when needed, and a retake and manual crop choice are available. Motion and framing guidance, delayed camera responses, uncertain scores, playback during dictation and stale location requests were addressed. Results show source links, reported symptoms, expandable context and optional weather separately. History explains comparison failures. The forecast distinguishes the current hour and peak rain chance. LCC remains qualitative, with no fertilizer rate. Soil moisture stays reserved for hardware.
- Python suite passed 26 tests with 85 warnings, including new tests/test_audit.py. Node tests/field.cjs passed, including blade positioning and comparison labels. Edge at 360 pixels exercised a virtual camera, simulated permission denials, an actual validation wheat file, temporary SQLite history, manual chart selection, live Mysuru lookup and five-language playback with pause, resume and replay. Speech recognition was simulated. Real microphones, GPS acquisition, rear cameras, native-language quality and physical chart calibration remain unverified. Expert review is API-based. Guidance still needs regional expert review.

### Run locally

From PowerShell in D:\CropShieldAI with the installed project dependencies, use the commands below. Open [the local dashboard](http://127.0.0.1:8000/) after starting the server. Run checks separately, especially on memory-constrained Windows systems. See README.md for a clean install, roles and offline training. Local inference needs no cloud key. Open-Meteo needs network access. Browser recognition depends on browser support and may use a network service. Local fallback audio needs the configured speech executable.

~~~powershell
$env:PYTHONPATH = "$PWD\.dev-deps;$PWD\.test-deps;$PWD"
$env:TF_ENABLE_ONEDNN_OPTS = '0'
python -m pytest -q --disable-warnings
node tests/field.cjs
python -m src.training.audit_detection
python local_dashboard.py
~~~

## Historical results

## Detection experiment 002 and dashboard update

On 516 original test files the automatic baseline returned 202 correct, 14 wrong and 300 unresolved outcomes. The refits returned 242 correct, 21 wrong and 253 unresolved. Of the latter, 95 failed leaf checks, 7 were unsupported uploads, 39 failed crop selection and 112 failed the condition gate. Accuracy among returned answers fell from 93.5% to 92.0%. All three crops improved raw top-choice accuracy on this benchmark. Maize still frequently confused blights, with 100% train accuracy versus 73.47% test accuracy. Do not interpret those gains as proof of reliability in a new field. Retain the default versions. Prioritize independent field photos, audited leaf localization and better maize rejection calibration.

Verification for 002 passed 24 Python tests with 85 warnings and `node tests/field.cjs` on synthetic image and colour inputs. The first concurrent export and test attempt exceeded Windows memory. Sequential evaluation succeeded. All three saved Keras candidate confusion matrices matched the cached analysis. All 96 mobile parity checks passed. A separate Edge test exercised the refits at 390 px, desktop overflow at 1350 px, virtual camera, simulated permission denials and speech input, saved wheat image and history in temporary SQLite, automatic detection, manual LCC with stage validation, live Mysuru forecast, five languages and actual local WAV playback. No physical LCC, farmer phone, microphone or field calibration trial was performed. The local dashboard on port 8000 was verified with cpu-001 models.

Read the [paired comparison](reports/detection-comparison.md) first. The initial models below are still the default. To review the refits locally, stop the existing server and run `python local_dashboard.py --refit` with the documented environment. The isolated refit registry checks all three evaluated bundles and mobile exports. No candidate replaces a production model. The measurements below from the original project inspection are historical.

1. `python -m src.training.cache_features` verifies the split groups and model and manifest fingerprints. It runs the frozen Keras feature extractors on all three splits.
2. `python -m src.training.refit` compares regularized balanced and unweighted heads using validation macro F1 and loss. Keep the version names unique for new experiments. Run the existing evaluate and export commands on each refit version. Do not modify an evaluated version in place.
3. `python -m src.training.field_audit` tests original held-out images with upload restrictions, quality checks, automatic crop routing and both condition heads. `python -m src.training.comparison` checks matching confusion matrices and holdout fingerprints and generates the comparison. Only the provided in-domain data was used. The three original architecture comparisons are reused. No new crop labels or augmented derivatives were added.

### Farmer tools

The dashboard now groups history, context, help and leaf colour controls into expandable sections. History searches plant identifiers and crop names, then pages newest-first observations ten at a time. Opening a record retrieves its image and case details with owner authorization. Voice playback includes weather and the open colour chart. The weather checkbox saves time and temperature only. The camera coach uses a small local preview for exposure, edges, apparent motion, shadow and framing guidance. It pauses automatic analysis for motion, blur or poor exposure. Its color and edge checks are approximate, especially with multiple leaves and backgrounds. Capture and gallery upload still pass through backend validation.

The experimental digital colour chart compares seven user-selected areas in one photograph using CIE Lab. Use a known standard six-panel chart ordered light to dark and a leaf in the same diffuse light. Ordinary paper, coins and screen shades are not calibration standards. Inconsistent, clipped or ambiguous samples fall back to manual comparison. The six screen colours are illustrative. No physical calibration, nitrogen threshold or regional fertilizer rate was verified. Confirm local sampling practice for maize and wheat. [IRRI describes the rice chart](https://www.ricetoday.irri.org/fertile-progress/).

The weather panel uses [Open-Meteo](https://open-meteo.com/en/docs) and compares the current hour and next 23 hours. The advisory flags wind above 15 km/h and rain amounts above zero or probability at least 50%. It shows the longest subsequent contiguous period with wind 5–15 km/h, no forecast precipitation and probability below 20%. These are screening choices, not product limits. The forecast retrieval time is distinct from the model observation time. Check heat, local wind, inversion, label restrictions and product-specific rainfast interval before any decision. No pesticide recommendation or guaranteed safe time is issued. [Extension guidance on drift](https://extension.umn.edu/agriculture/crop-production/weed-management/avoiding-herbicide-drift).

## Baseline inspection before edits

The working system is a Python FastAPI app with SQLAlchemy and SQLite, a single HTML/CSS/JavaScript dashboard, and separate offline training tools. The local launcher selects an isolated registry. The standard service uses a separate production registry. The browser provisions a farmer account on loopback and keeps the key in its profile. Staff review uses bearer credentials through the API.

I checked the source tree, parsed the Python modules, inspected the API handlers, tests, local server logs, archive inventory, processed manifest, report files, model checksums and read-only database. The four original ZIPs are present. The prior 19-test run, model inference checks and successful monitoring requests provide runtime evidence. No new training or extraction was performed for this audit.

### Working features

- The upload flow saved three observations, predictions, severity rows and unknown cases across three crop records. SQLite quick check passed with no foreign key violations. The 12 tables cover farmers, crops, uploaded images, predictions, severity, daily monitoring, unknown cases, additional photos, reviews, labels, verified training images and model versions.
- Existing API tests cover role restrictions, original photo access, case updates, expert decisions and consent-aware training expansion. The live database had no expert reviews or verified training images. A real expert workflow has yet to be demonstrated.
- The dashboard offered gallery upload, confidence, visible-area estimates, and baseline and previous comparisons. Comparison checks require matching capture metadata and sufficient image quality. All three stored observations were rejected for uncertain leaf presence. No real longitudinal comparison was evidenced.
- [Data audit](reports/dataset-analysis.md) and [benchmark](reports/model-benchmark.md) document 24,697 inspected photos and 3,483 selected in data-001. Rice Dataset and Rice_and_Maize_Dataset supply rice, the latter also supplies maize. The nested th422bg4yd-1 bundle supplies wheat. Unlabeled Winter Wheat remains inspection only. All model and manifest hashes matched evaluation records.

| Crop | Test images | Accuracy | Macro F1 | Accepted fraction |
|---|---:|---:|---:|---:|
| Rice |323|65.3%|0.722|40.6%|
| Maize |49|65.3%|0.627|53.1%|
| Wheat |144|97.2%|0.958|86.8%|

TensorFlow/Keras compared MobileNetV2, EfficientNetB0 and ResNet50 with two head epochs and one fine-tuning epoch. All winners were ResNet50. Keras and TFLite agreed on 32 validation examples per crop. OpenCV, Pillow and NumPy handle image checks and segmentation. Scikit-learn, Pandas and Matplotlib support reporting. No independent unfamiliar-image benchmark or manual severity masks are available. Rice and maize also miss performance targets. Production promotion remains off.

### Partial and missing capabilities

The sourced JSON contains causes, symptoms, prevention and actions, but the dashboard only showed symptoms and actions. No environmental reasoning, confirmation distinction, live camera, microphone, playback controls or localization was present. A file chooser alone does not establish live scanning. Unknown-case details and consent were API-only. The first 50 records could hide newer scans. The color mask conflates unreliable severity framing with leaf absence. A lost local browser credential can disconnect history. A photo cannot establish an environmental cause.

### Implementation plan

1. Keep the existing services and add transient camera analysis without saving preview frames.
2. Extend sourced guidance with tentative causes and farmer context. Preserve abstention.
3. Extend the existing dashboard with a prominent camera control, localized text, speech, consent and history.
4. Recheck the API, database, inference, translations and browser behavior. Distinguish simulated media from physical device results.

## Implementation update

The existing local dashboard now opens a rear-preferred scanner, or accepts a JPEG, PNG or WebP upload. It checks one frame at a time, waits two seconds after each reply, and requires two matching crop and condition decisions before showing a live estimate. Capture freezes a photo. Preview requests are authenticated and transient. Only the save action creates a monitoring observation and, when uncertain, an expert case. Existing API upload routes retain their original storage semantics.

The optional [crop selector](reports/crop-router.json) uses frozen ImageNet MobileNetV2 features with a balanced multinomial classifier exported as a Keras head. It trained on 2,438 images, calibrated on 529 and ranked the correct crop first on 516 of 516 test images. Its confidence, margin and embedding checks retained 465 and rejected 51. The test distribution shares collection conditions with training. Source and background shortcuts could explain the unusually high result. This measures crop ranking separately from end-to-end detection. It does not establish field reliability. Manual crop selection remains available and the farmer confirms the crop before saving.

See separate [rice](reports/rice-dataset.md), [maize](reports/maize-dataset.md) and [wheat](reports/wheat-dataset.md) audits. Recreate with `python -m src.dataset.crop_reports`. Run `python -m src.training.crop_router` only for an unused version. Registered disease models and production settings were preserved. Weak classes include maize Turcicum and Maydis blights and rice leaffolder.

### Farmer workflow

- Use the language menu for English, Hindi, Kannada, Telugu or Malayalam. Select a crop or detect it, choose Scan Now or upload, and review the tentative result. For the same plant, reuse the crop and plant identifier. History now reads all pages, retrieves the original image with authorization and reopens saved cases. The consent switch is separate from saving. Final expert diagnoses appear when reopening reviewed cases.
- The cause explanation combines model results and the existing [sourced guidance](recommendations/disease_recommendations.json). Symptoms are signs to check, not independently segmented findings. Structured observations about wet leaves, standing water and nitrogen can highlight related risks. Other notes prompt timing checks or review. Free text is recorded, not interpreted as a causal diagnosis. No new chemical advice is generated. English shows detailed guidance. Other languages use concise summaries. User notes, source documents, the developer API console and expert free text remain in their original languages.
- GPS is opt-in. The backend sends coordinates rounded to two decimal places, or a typed location, to [Open-Meteo](https://open-meteo.com/en/docs). Manual entry uses the first [geocoding match](https://open-meteo.com/en/docs/geocoding-api). Check the displayed place. The service estimates current air temperature. The time shown is the provider timestamp in the device time zone. Refresh is manual and every 15 minutes while visible after a location is set. Weather is a comparison prompt only. It cannot establish stress or a causal temperature threshold. No weather key is configured. Internet access is required for weather. Check provider terms before commercial deployment.
- Speech recognition uses browser microphone permission and may send audio to a browser service. Typed symptoms remain available. Speech output uses available browser voices or authenticated local eSpeak NG synthesis. Install the updated requirements. No private API key is needed. Review translations and pronunciation with native agricultural speakers before field use.
- Soil moisture has only the requested coming-soon message. Future integration should append authenticated hardware observations keyed by sensor ID, field ID, crop foreign key and UTC sample time, with percentage constrained to 0–100 and a unique sensor/time key. Keep history separate from photo observations. No sensor database migration, readings or inference inputs were introduced.

### Run locally

From D:\CropShieldAI run `./Start-CropShield.ps1` or `python local_dashboard.py` with the documented dependencies. Open [the dashboard](http://127.0.0.1:8000/) in the same browser profile. Stop an existing listener before starting another. The first scan loads model weights on CPU. The loopback service is for this computer. An actual phone deployment needs a secure origin, authenticated access and device testing. Run `python -m pytest -q` for automated checks.

### Remaining limitations

The final Python run passed 23 tests with 85 warnings in 68.53 seconds. A separate headless Edge run at 390 pixels used a temporary SQLite database, a virtual camera and real Keras inference. It exercised capture, camera denial, manual weather lookup after simulated GPS denial, upload, history, automatic routing and manual wheat classification on a validation photo. All five locales rendered within 390 pixels. Playback time advanced for locally generated audio in every language, including replay. Pause and resume controls were exercised. English browser synthesis completed. Speech recognition callbacks used a simulated transcript. No physical microphone, camera, phone GPS, speaker audibility or native-speaker review was verified. The updated loopback service returned healthy and served the page, scripts, session and crop list successfully.

Leaf presence uses color, shape, coverage and texture heuristics. A textured close-up may reach classification even when the frame is unsuitable for area estimation. Neither this heuristic nor the color-based severity estimator has annotated field validation. Unseen plants may pass the checks. GPS and microphone behavior depend on permission and platform support. The application does not infer soil moisture, detect specific environmental stress classes from images or automatically promote retrained models.
