# CropShield AI project status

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
