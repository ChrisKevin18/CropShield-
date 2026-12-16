# CropShield AI

## Local dashboard

Open [CropShield](http://127.0.0.1:8000/) while the preview server is running. To restart it from PowerShell after shutdown, use `./Start-CropShield.ps1` from this directory or `python local_dashboard.py` in the installed environment. Only one server can occupy port 8000 at a time.

The loopback preview uses the evaluated `rice-refit-002` and `wheat-refit-002` candidates when their verified bundles are available, while retaining `maize-cpu-001` because the maize refit had lower accepted accuracy on the held-out set. It falls back to cpu-001 bundles when a refit is unavailable. Use `python local_dashboard.py --refit` to preview all three refits. These choices affect only the local preview; the standard `main.py serve` command and production registry are unchanged. The preview also uses the optional crop-router-001 selector with an isolated registry. It creates a separate farmer account per browser profile and origin. Clearing local site data loses the access key. Anyone using the same browser profile can access its scans. Select the crop and the original plant name to retrieve history. Match the capture details for comparisons. Saving an uncertain scan opens a review case. Future training consent defaults to off. See [current status and operating guide](PROJECT_STATUS.md).

## Mobile weekly checks

Install the HTTPS dashboard as a PWA from the browser menu. In **Weekly**, select a registered crop, frame the same leaf inside the outline, and hold steady while the camera captures five frames over five seconds. The five photos are saved and reported together. Manual uploads are also supported; use the same leaf and matching view, side, lighting, and distance for comparisons. Weekly history opens to the report, capture date, save date, and photos. The separate **Disease** and **Health** history filters keep unresolved scans under Health and label them “Unable to assess.”

New plant IDs are created on the first saved scan from the crop type, capture date, and a salted hash of coarse GPS when location is available. Raw coordinates are not stored; if location is unavailable, the ID uses a no-GPS marker. The ID stays attached to the crop for later checks.

See the [dataset audit](reports/dataset-analysis.md), [initial CPU results](reports/model-benchmark.md) and [phase checks](reports/phase-verification.md). These candidates are available for offline evaluation. Supply the crop when using a crop-specific release.

CropShield AI is a local Python backend for crop-leaf classification, experimental visible-area estimation, repeated leaf observations, and expert review. The FastAPI service can run while the model registry is empty. In this mode it collects unidentified cases and returns the requested follow-up message.

The inference service and offline training workflow share a versioned model bundle.

```mermaid
flowchart LR
    Upload[Farmer upload] --> Predict[Quality and classification checks]
    Upload --> Area[Experimental leaf area]
    Predict -->|Identified| Guidance[Crop-specific guidance]
    Area --> History[Crop history]
    Predict --> History
    Predict -->|Uncertain| Case[Unknown case]
    Case --> Review[Expert review]
    Review -->|Verified and consented| Data[Versioned training data]
    Data --> Candidate[Train and evaluate candidate]
    Candidate -->|Explicit promotion after checks| Registry[Active model registry]
    Registry --> Predict
```

## Current dataset status

All four supplied ZIPs are now readable. The [archive intake](reports/dataset-intake.json) records their actual filenames and directory structure. The approved [folder mapping](config/dataset_mapping.json) reserves the unlabeled winter wheat photographs for inspection. See the [environment report](reports/phase-01-environment.md) and [architecture decision record](reports/architecture-decision.md). Generated images in the automated tests exercise software behavior.

## Install locally

Run the commands below in PowerShell from the project folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt -r requirements-test.txt
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

When C: has limited free space, set the PowerShell session’s temporary directory and pip cache to D: before installing TensorFlow.

```powershell
New-Item -ItemType Directory -Force D:/CropShieldAI/.install-temp
$env:TEMP = 'D:/CropShieldAI/.install-temp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = 'D:/CropShieldAI/.pip-cache'
```

Use the full interpreter path in the commands below if PowerShell activation is restricted. Install `requirements.txt` for the API and non-training utilities. Use `requirements-test.txt` for the API and dataset tests. Modern TensorFlow on native Windows uses the CPU. Local WSL2 with a compatible NVIDIA setup or a Linux machine can use CUDA. On supported WSL2/Linux hardware use `python -m pip install "tensorflow[and-cuda]>=2.20,<2.23"` in the selected environment. Verify devices with `python -c "import tensorflow as tf; print(tf.config.list_physical_devices('GPU'))"`. First use of an ImageNet backbone can download weights into the project’s Keras cache under `models/.keras-cache`. The entire workflow runs from ordinary Python commands. [TensorFlow platform installation](https://www.tensorflow.org/install/pip)

## Inspect and prepare the four archives

Place the original ZIPs in `datasets/raw` as `ICAR_Rice_Maize.zip`, `Rice_Leaf_Disease.zip`, `Winter_Wheat_Images.zip`, and `Wheat_Nitrogen_Rust.zip`. Use repeatable `--archive` arguments with absolute paths for files with other names. ZIPs are independently extracted and identified by filename stem and SHA-256. Nested ZIPs are extracted into separately named `.zip.contents` folders with the same validation and cumulative extraction limits.

```powershell
python main.py inventory
python main.py extract --archive "datasets/raw/Rice_and_Maize_Dataset.zip" --archive "datasets/raw/Rice Dataset.zip" --archive "datasets/raw/Winter Wheat Leaf Images Dataset.zip" --archive "datasets/raw/th422bg4yd-1.zip"
python main.py inspect
```

Inspect `reports/dataset/inspection.json`, `distribution.csv`, and the per-source sample sheets and distributions. Use `python main.py inspect --reuse` to reuse previously decoded rows from unchanged extracted ZIPs and retry screened files. Large JPEGs are decoded to a smaller preview while preserving their original dimensions in the report. Dataset MPO photos use their primary frame. The JSON records recognized formats, decoded dimensions, raw folder counts and imbalance, suspect exposure and blur, corrupt or unsupported files, possible annotation files, byte-identical files, perceptual duplicate clusters, and overlapping raw folder names. Labels inferred from folders are candidates. Inspect the samples, any original metadata, and duplicate conflicts before assigning canonical labels. Overlapping folder names can denote distinct conditions or crops.

The current archives have a reviewed `config/dataset_mapping.json`. For different or updated archives, start from the newly generated `reports/dataset/mapping.template.json`. Complete each folder mapping with crop, condition, and one of `healthy`, `disease`, `pest`, or `nutrient_deficiency`. Use `exclude_reason` for artifacts or out-of-scope images. For flat or mixed folders, translate the source annotations into exact per-image entries under `paths` using `dataset`, archive-relative POSIX `path`, and the same crop, condition, category, and exclusion fields. Per-image mappings take precedence over folder mappings. Correct suspected labels only after checking the source annotation or expert review; model predictions are not ground truth and are never applied as automatic label changes. Record the architecture decision and rationale before training using the [decision record](reports/architecture-decision.md).

```powershell
python main.py preprocess --mapping config/dataset_mapping.json --version data-001
python main.py register-labels --manifest datasets/processed/data-001/manifest.json
```

The preprocessing manifest uses stratification within canonical labels and assigns each cross-source duplicate cluster wholly to one split. It aims for 70/15/15 by image count, with deviations possible when groups are large or sparse. Exact copies are logged and a representative is retained. Conflicting canonical labels within a duplicate cluster are logged and excluded together. An image can also be excluded due to documented quality checks. Perceptual hashing is approximate. Review duplicate previews and acquisition metadata for repeated leaves before relying on the test set. Images are converted to RGB and resized to 224 × 224. Architecture-specific numeric normalization is built into the Keras model. Augmentation runs during training.

## Train, evaluate and export

Training includes calibration. To recalibrate existing weights separately, run `python main.py calibrate --manifest $manifest --source-version wheat-cpu-001 --version wheat-cal-002 --batch 4 --ood-calibration D:/ood/calibration` after setting the manifest variable below. This creates a new candidate. Evaluate and export that version independently before registration. Keep calibration images separate from test images.

Choose one of `unified`, `crop_specific`, or `hierarchical` in the reviewed mapping. Use scope `unified` for the joint model. For crop-specific training, run each crop with a distinct model version and the case-folded crop name as scope. For the hierarchy add the `router` scope. A crop-specific API request needs a crop hint. A hierarchical request checks the router before routing to a crop classifier.

Prepare distinct OOD calibration and testing folders with real non-leaf scenes, images of unsupported crops, and independently identified out-of-scope conditions. Use acceptable image quality to exercise the learned OOD gate. Keep test images independent of calibration and training. A train run needs the frozen dataset manifest. A release also needs OOD evidence.

```powershell
$manifest = 'datasets/processed/data-001/manifest.json'
python main.py train --manifest $manifest --version maize-001 --scope maize --ood-calibration D:/ood/calibration
python main.py evaluate --manifest $manifest --version maize-001 --ood-test D:/ood/test
python main.py export --manifest $manifest --version maize-001
python main.py register-model --version maize-001

```

The current archive review selected crop-specific scopes. Repeat the training, evaluation and export commands for rice and wheat with their own version identifiers. Once the full release passes the policy, use `python main.py promote --version maize-001 --version rice-001 --version wheat-001`. MobileNetV2, EfficientNetB0, and ResNet50 each start from ImageNet, train a classification head, and then fine-tune upper layers. Validation macro F1 and loss select the candidate and stage. Class weights, Adam, learning-rate scheduling, early stopping and phase checkpoints apply to all three backbones. Rerun the same version with identical settings to resume an interrupted run. Use `--batch` to suit available memory. Keep one training process per model version. The project defaults to oneDNN disabled on native Windows. The local comparison resumed from its checkpoints with that setting after a native CPU crash.

Training and evaluation reports in `reports/runs/<version>` include candidate metrics, histories, learning curves, test accuracy, macro F1, balanced accuracy, per-class precision, recall, F1 and support, a confusion matrix, in-domain acceptance coverage and accepted accuracy, and OOD false acceptance. They also report calibrated confidence expected calibration error, Brier score, negative log-likelihood, and the temperature used. These are test-set measurements, not tuning targets; calibration is fit using training and validation data only. Acceptance metrics apply to each scope’s calibrated model gate. The deployed API also applies image, routing, and crop-consistency checks. Check the support for rare classes and abstention rates. The Keras bundle is in `models/versions/<version>`. The mobile bundle is in `models/tensorflow_lite/<version>` and includes the model, class labels, metadata, guidance, evaluation copies, and inference example. Run the export after evaluation.

Promotion is explicit. The [policy file](config/promotion_policy.json) governs minimum test results, coverage, OOD behavior, and acceptable regression from the previous release on the same benchmark. A release includes all scopes from a single dataset manifest. Repeat `--version` to activate every scope together. Promotion also checks sourced recommendation coverage and verified TensorFlow Lite parity. Registry changes affect new requests and preserve model version history. The default training command can produce an offline candidate without OOD calibration, but the default release policy requires OOD calibration and test samples.

## Start the API and provision access

```powershell
python main.py account farmer local-farmer
python main.py account expert local-expert
python main.py serve
```

Open [API documentation](http://127.0.0.1:8000/docs). Enter the appropriate token in Swagger's Authorize dialog, or send `Authorization: Bearer <token>`. Provisioning prints a token once and a repeat command rotates it. Store farmer and expert tokens as secrets. Only an operator with local CLI access should provision accounts. The local bind address defaults to loopback. Use HTTPS and restrictive network access when connecting a real mobile device. Configure request-size limits and rate limits at the hosting layer for shared deployments.

SQLite and private uploads use `var/` by default. Set `CROPSHIELD_RUNTIME` to a protected absolute path to choose another root. `CROPSHIELD_DATABASE_URL` selects a SQLAlchemy URL and requires the driver for the chosen database. SQLite is the local tested backend. The SQLAlchemy schema can target PostgreSQL with an installed driver and a separately managed migration and backup process. Protect the runtime and derived training directories with filesystem access controls.

### Install and deploy on a phone

The dashboard is an installable Progressive Web App (PWA). The `render.yaml` blueprint enables the dashboard on Render, serves it and the API from the same HTTPS origin, and stores the SQLite database and uploaded images on a persistent disk. Create a Render Blueprint from this repository and deploy the `cropshield-ai` web service. The blueprint uses a paid Standard instance and a 2 GB persistent disk; do not switch to a free ephemeral instance for real farmer data. Set up backups and access controls before inviting users.

On the first visit to the deployed HTTPS address, open the browser menu and choose **Install app** or **Add to Home Screen**. In the deployed dashboard, enter a farmer token created by an administrator in the Render Shell with `python main.py account farmer <handle>`. Keep the token private; the PWA stores it in that browser profile. The localhost preview continues to provision a local token automatically. Expert accounts should be provisioned separately and never used in the farmer app.

Model files are intentionally excluded from Git. A deployment without a verified active model bundle reports `model_configured: false` and cannot provide crop classifications. Before public launch, transfer the approved `models/versions` bundles and matching `models/active.json` to `/var/data/models`, run the existing release checks, and confirm `/health` reports the expected model versions. No model weights, training data, or private farmer images are uploaded by the Render blueprint. The persistent disk must have enough space for model bundles, database backups, and private uploads. Review the current model evaluation and limitations before relying on predictions.

The service worker caches only the public app shell and static assets; it does not cache API responses or private images. Scanning, weather, history, and model inference require an online connection. Camera and location access require HTTPS and explicit browser permission. Do not put farmer tokens, `OPENAI_API_KEY`, or private data in the repository or a public issue.

### Mobile request flow

| Request | Usage |
| --- | --- |
| `GET /health` | Returns service status and configured model scopes. |
| `POST /predict` | Multipart `file` and optional `crop_type`. The farmer response contains a classification only when confidence, margin, image checks and embedding distance pass. Unknown responses include a `case_id`. |
| `POST /severity` | Multipart `file`. Returns experimental affected area in percent, severity band, or the reason segmentation was unavailable. |
| `POST /crops` and `GET /crops` | Register and list crops for the authenticated farmer. Create with JSON containing `name` and `crop_type`. |
| `POST /crop-monitoring/upload` | Multipart `crop_id`, `file`, and optional JSON text `capture`. Capture fields are `leaf_tag`, `view`, `leaf_side`, `lighting`, and `distance_cm`. |
| `GET /crop-monitoring/history/{crop_id}` | Returns the initial photograph and a paginated history of analyzed images. |
| `GET /crop-monitoring/progress/{crop_id}` | Compares the latest record to the baseline and previous record. Reasons are returned when comparison is unavailable. |
| `GET /recommendations/{disease_name}?crop=Wheat` | Looks up sourced educational guidance. The catalog covers the two named wheat conditions and sourced rice and maize conditions from the archive intake. Complete coverage follows review of the canonical class list. |
| `POST /unknown-cases/submit` | Multipart `file` and optional JSON text `metadata` for a new case. |
| `PATCH /unknown-cases/{case_id}` | Update a farmer-owned case using its current `revision` and the fields below. |
| `POST /unknown-cases/{case_id}/images` | Attach a supplemental photograph as multipart `file`. |
| `GET /images/{image_id}` | Downloads the preserved bytes with owner or expert-case access. |
| `GET /model/versions` | Lists registered versions and active status. |

Farmer uploads accept static JPEG, PNG, and WebP images with byte and pixel limits. Use the returned confidence as a fraction between 0 and 1. Display the unknown message, the additional-information fields, and photography suggestions from the response. Display management guidance when an identified classification includes it. Preserve the distinct experimental label for severity, including the 0% category. A 0% estimate means the segmentation identified zero affected pixels within the visible leaf mask. Unknown cases hold internal candidate labels for authorized expert review.

For monitoring, take repeat images of the same tagged leaf, same side, similar lighting and distance, and record the angle. The comparison checks the capture metadata, image brightness, segmentation geometry, model revision and diagnosis. It can return `Improving`, `Stable`, `Worsening`, or `Not comparable`. These terms describe changes in photographed visible tissue. The color-based segmenter uses a visible green region and discoloration cues, so field performance varies with background, shadows, lesions, crop condition and how much green tissue is visible. Validate it against manually annotated masks before using it to make agronomic decisions. Implement the `Segmenter` interface to integrate a dedicated segmentation model.

For local TensorFlow Lite inference, resize an EXIF-oriented RGB image to 224 × 224 and send float32 values in the 0–255 range with a batch dimension. The exported signature uses `rgb` and returns `logits` and `embedding`. Reproduce the image-quality checks, crop routing, temperature, margin and centroid-distance checks in the client. The bundled Python script and its accompanying files run a single model scope from the exported folder. Install its `requirements-mobile.txt` to use the LiteRT runtime for local testing. Use the API for complete routing, authenticated history, expert review, and live model configuration. If the installed TensorFlow version moves the Lite interpreter out of `tf.lite`, install `ai-edge-litert` on a supported Python platform.

```powershell
$bundle = "models/tensorflow_lite/wheat-cpu-001"
python "$bundle/predict_tflite.py" $bundle D:/photos/wheat.jpg
```

Use the matching crop bundle for each photograph. The other initial identifiers are `maize-cpu-001` and `rice-cpu-001`. Each candidate has an offline Keras file at `models/versions/<version>/classifier.keras`. The crop-specific script assumes you supplied the right crop. It cannot verify that choice.

The service and this CLI command use the active release. Before promotion, expect an unknown result.

```powershell
python main.py predict D:/photos/wheat.jpg --crop wheat
```

## Expert review and continuous learning

Use a farmer token to submit or augment an unknown case. Document `crop_type`, `symptoms`, `duration_days`, `spreading`, `other_leaves_affected`, `previous_treatment`, and `observations`. Ask for explicit consent for training. Send `consent_for_training: true` only after the farmer opts in. The case stores the consent timestamp. Additional images are retained for review and the primary image is the one eligible for dataset expansion.

With an expert token use `GET /unknown-cases`, `GET /unknown-cases/{case_id}`, `GET /images/{image_id}`, and `GET /expert/labels`. To review, call `POST /unknown-cases/{case_id}/verify` with the current `revision`, `status`, and `comments`. A verified diagnosis additionally needs a canonical `label`. Set `training_suitable` after inspecting the primary image. Cases can progress through `Pending Review`, `Under Expert Review`, `Verified`, `Unusable Image`, and `Insufficient Information`.

```powershell
python main.py expand --manifest datasets/processed/data-001/manifest.json --version data-002
python main.py train --manifest datasets/processed/data-002/manifest.json --version model-002 --scope maize --ood-calibration D:/ood/calibration
python main.py evaluate --manifest datasets/processed/data-002/manifest.json --version model-002 --ood-test D:/ood/test
python main.py export --manifest datasets/processed/data-002/manifest.json --version model-002
python main.py register-model --version model-002
```

Expansion only selects consented, currently verified, suitable originals which pass integrity, image quality and duplicate checks. It creates a new dataset version, appends eligible images to training, and freezes the existing validation and test rows. Revoked cases are removed from future expansions and rejected if a stale manifest is submitted for training. Retention and remediation of already exported models and historical dataset versions remain operator responsibilities. A new class needs independently curated validation and test images plus sourced crop-specific recommendations before a new model can be considered for release. Similar-condition labels remain separate unless source evidence supports merging. A new benchmark or architecture needs a separately benchmarked initial release. Set `CROPSHIELD_ACTIVE_REGISTRY` to a separate path for review, then point the API at that registry when the new release is approved. The active model changes only through the explicit promotion command after review and evaluation.

## Configuration and tests

Path and upload settings live in `config/config.py`. Use CLI flags for batch and epoch counts, validation precision and minimum support, confidence floor, and OOD folders. Image quality and monitoring thresholds live in that configuration file. The experimental severity bands are defined in the severity module. Versioned model metadata records resolved validation thresholds and training settings. Recommendation entries use canonical `crop::condition` keys plus symptoms, causes, management, prevention, precautions, and source URLs. Review each entry for the farming region before adding it to the catalog.

```powershell
python -m pytest -q -m "not ml"
python -m pytest -q -m ml
```

The test suite includes malicious ZIP paths, corrupt inputs, cross-source duplicate grouping, disjoint splits, image quality, severity, cautious monitoring, uncertainty, private access, expert transitions, consent and dataset expansion, and production release criteria. The TensorFlow smoke tests exercise model construction, checkpoint restore and conversion of a generated MobileNetV2 fixture. Use per-run parity reports to verify exported production models.
