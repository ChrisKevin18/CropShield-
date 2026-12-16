# Initial CropShield AI CPU benchmark

Transfer learning started from official ImageNet weights. The comparison used two head epochs and one fine-tuning epoch per candidate on the frozen data-001 manifest. Validation macro F1 selected the candidate within each crop, with validation loss as the tie-breaker.

| Crop | Selected backbone | Held-out images | Accuracy | Macro F1 | Acceptance coverage | Accuracy among accepted | Mobile parity |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Maize | ResNet50 | 49 | 65.3% | 0.627 | 53.1% | 88.5% | 32 matching samples |
| Wheat | ResNet50 | 144 | 97.2% | 0.958 | 86.8% | 97.6% | 32 matching samples |
| Rice | ResNet50 | 323 | 65.3% | 0.722 | 40.6% | 80.9% | 32 matching samples |

Acceptance applies the model confidence, class-margin, and embedding-distance checks. Model accuracy uses all held-out observations. The independent out-of-distribution test set is still required for release evaluation.

## Release review

All three versions are registered offline. None passed the [local policy](../config/promotion_policy.json). No production model is active.

- Maize fell below 0.70 macro F1. Turcicum leaf blight recall was 14.3% and Maydis leaf blight recall was 28.6%. The test set was small.
- Rice fell below 90% accepted accuracy. The model accepted 131 images and classified 106 correctly. Leaffolder recall across all test images of that class was 48.7%.
- Wheat passed the in-domain metric thresholds. The calibration and independent test sets for unfamiliar images were missing for all crops. The configured minimum is 20 quality-passing images in each separate set.

Each float32 mobile file is about 94 MB. Desktop parity covered 32 validation images per crop. Device latency, memory use and field performance remain unmeasured.

## Maize

Selected ResNet50 after its fine phase. Validation macro F1 was 0.716.

- [Candidate comparison](runs/maize-cpu-001/candidate_scores.json)
- [Learning curves](runs/maize-cpu-001/learning_curves.png)
- [Held-out class metrics and coverage](runs/maize-cpu-001/evaluation.json)
- [Confusion matrix](runs/maize-cpu-001/confusion_matrix.png)
- [TensorFlow Lite verification](../models/tensorflow_lite/maize-cpu-001/parity.json)

## Wheat

Selected ResNet50 after its fine phase. Validation macro F1 was 0.947.

- [Candidate comparison](runs/wheat-cpu-001/candidate_scores.json)
- [Learning curves](runs/wheat-cpu-001/learning_curves.png)
- [Held-out class metrics and coverage](runs/wheat-cpu-001/evaluation.json)
- [Confusion matrix](runs/wheat-cpu-001/confusion_matrix.png)
- [TensorFlow Lite verification](../models/tensorflow_lite/wheat-cpu-001/parity.json)

## Rice

Selected ResNet50 after its fine phase. Validation macro F1 was 0.689.

- [Candidate comparison](runs/rice-cpu-001/candidate_scores.json)
- [Learning curves](runs/rice-cpu-001/learning_curves.png)
- [Held-out class metrics and coverage](runs/rice-cpu-001/evaluation.json)
- [Confusion matrix](runs/rice-cpu-001/confusion_matrix.png)
- [TensorFlow Lite verification](../models/tensorflow_lite/rice-cpu-001/parity.json)

