# Development phase verification

All four supplied ZIPs were inspected and extracted locally, including the two nested wheat archives. See the [intake](dataset-intake.json) and [initial benchmark](model-benchmark.md). Software tests use fixtures. Crop metrics use the supplied labeled images.

| Phase | Verified locally or pending evidence |
| --- | --- |
| 1. Environment | Python 3.14 and TensorFlow 2.22 ran locally on Windows CPU. Native GPU acceleration was unavailable. |
| 2. Dataset analysis | Independent ZIP fixtures produced counts, formats, dimensions, corruption entries, overlapping folders, duplicate groups, sample grids and distribution plots. All 24,697 images decoded across the four archives. The [dataset analysis](dataset-analysis.md) lists formats, class folders, dimensions, duplicate groups, exclusions, and frozen split counts. |
| 3. Extraction and preparation | Path traversal rejection in both outer and nested ZIPs, exact and near-duplicate grouping, per-image mappings, and RGB 224 × 224 split output were exercised. |
| 4. Classification training | All nine crop and backbone combinations completed two head epochs and one fine-tuning epoch with ImageNet weights. Checkpoint recovery was used after a native CPU failure and a memory limit. Scoring used batches of four. |
| 5. Evaluation and model selection | The [architecture decision](architecture-decision.md) explains why the farmer supplies the crop. Fine-tuned ResNet50 won on validation macro F1 for each crop. See the [benchmark](model-benchmark.md) for held-out performance. |
| 6. Severity | Independent area calculation, severity bands and poor-image abstention passed on fixtures. Severity validation requires manually annotated leaf masks. |
| 7. Monitoring | API tests verified owner-only history, first upload as baseline and refusal to infer changes from uncertain or incomparable images. |
| 8. Recommendations | All 18 non-healthy classes have crop-specific sourced entries. Local agricultural review is still advisable. |
| 9. Uncertainty | Tests passed for the calibrated acceptance gate, embedding-distance rejection despite high softmax confidence, crop routing, and public hiding of uncertain labels. |
| 10. Unknown cases | Authenticated upload creates an unknown case, validates image content, preserves original bytes, and defaults to no training consent. |
| 11. Expert review | Role restrictions, original-photo access for authorized reviews, supplemental uploads, review revisions and verified labels passed. |
| 12. Continuous learning | Verified consented originals entered only the training split. Duplicate exclusion and withdrawn-consent removal passed. |
| 13. API and database | OpenAPI loads and the SQLite/API workflow tests passed using FastAPI's in-process HTTP test client. |
| 14. Mobile export | All three crops passed 32 comparisons each. An initial wheat decision changed at a rounding boundary. Recalibration using validation score midpoints preserved validation coverage and test results. See the benchmark for per-model export evidence. |
| 15. System verification | The full local suite passed 19 tests in 97.55 seconds with 85 warnings. Tests include checkpoint restore and actual TensorFlow Lite conversion. Field validation and independent unknown-image evaluation remain open. |

The first test attempt stalled on Windows loopback inside the sandbox. The local HTTP suite passed with loopback available. Starlette emitted one deprecation warning from its AnyIO test-client adapter.
