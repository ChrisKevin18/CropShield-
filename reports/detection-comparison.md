# Disease detection comparison · data-001

The baseline is the local cpu-001 preview. There is no promoted production release. All scores use the same group-separated splits. These are repeated evaluations of a known benchmark, not a fresh external trial.

Frozen ResNet50 features came from the existing two head epochs and one fine-tuning epoch. Eight multinomial logistic heads compared plain and balanced loss at C = 0.001, 0.01, 0.1 and 1. The original head remained eligible. Validation macro F1 selected the head with log loss breaking ties. Only training rows fit weights. Validation set temperature, confidence and distance gates. The test rows did not fit weights or thresholds. Two rice solver runs hit the 800-iteration limit. The selected coefficients are evaluated as saved.

## Raw classifier results

|Crop and version|Train accuracy|Validation macro F1|Test n|Accuracy|Macro precision|Macro recall|Macro F1|Calibration error|Rejected by model|Correct among accepted|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|rice baseline|74.7%|0.689|323|65.33%|0.715|0.753|0.722|0.047|59.4%|80.9%|
|rice candidate|97.4%|0.794|323|70.59%|0.760|0.768|0.758|0.071|42.4%|86.0%|
|maize baseline|83.2%|0.716|49|65.31%|0.624|0.653|0.627|0.125|46.9%|88.5%|
|maize candidate|100.0%|0.857|49|73.47%|0.780|0.735|0.741|0.118|28.6%|82.9%|
|wheat baseline|95.3%|0.947|144|97.22%|0.958|0.958|0.958|0.018|13.2%|97.6%|
|wheat candidate|99.9%|0.958|144|97.92%|0.964|0.975|0.969|0.020|13.2%|98.4%|

Calibration error uses ten confidence bins. Rejection above covers classifier confidence, margin and distance. No independent unfamiliar-image set was available.

## Original photo pipeline

All original test file hashes were checked. Upload restrictions, decoding, quality, leaf checks, crop selector and disease rejection apply in sequence. Batched inference reproduces the same models and decision rules. Abstentions count as unresolved.

|Source|Crop|Version|Photos|Upload or photo blocked|Crop rejected|Condition rejected|Correct returned|Wrong returned|
|---|---|---|---:|---:|---:|---:|---:|---:|
|All|rice|old|323|90|22|125|77|9|
|All|rice|new|323|90|22|87|110|14|
|Rice Dataset|rice|old|266|74|0|118|66|8|
|Rice Dataset|rice|new|266|74|0|82|97|13|
|Rice_and_Maize_Dataset|rice|old|57|16|22|7|11|1|
|Rice_and_Maize_Dataset|rice|new|57|16|22|5|13|1|
|All|maize|old|49|12|2|18|14|3|
|All|maize|new|49|12|2|9|20|6|
|Rice_and_Maize_Dataset|maize|old|49|12|2|18|14|3|
|Rice_and_Maize_Dataset|maize|new|49|12|2|9|20|6|
|All|wheat|old|144|0|15|16|111|2|
|All|wheat|new|144|0|15|16|112|1|
|th422bg4yd-1|wheat|old|144|0|15|16|111|2|
|th422bg4yd-1|wheat|new|144|0|15|16|112|1|

[Per-file decisions](detection-002/originals.json). These collections are also represented in training. Differences between field and controlled backgrounds may inflate performance. Preserve the separate local registry until independently sourced crops, non-leaves and unfamiliar conditions have been evaluated. Prioritize fresh images for weak classes and review cross-label duplicate groups before expanding training.


## Rice · linear-balanced-0.1

[Scores and confusion matrices](detection-002/rice/metrics.json) · [Head selection](detection-002/rice/selection.json) · [Test photos and predictions](detection-002/rice/test-images.csv) · [Keras evaluation](runs/rice-refit-002/evaluation.json)

Earlier fine-tuning comparison on validation images, best macro F1 per backbone

- MobileNetV2 0.642
- EfficientNetB0 0.615
- ResNet50 0.689

|Class|Test n|Old recall|New recall|New F1|Most frequent mistake|
|---|---:|---:|---:|---:|---|
|rice::bacterial leaf blight|7|85.7%|85.7%|0.857|rice::brown spot (1)|
|rice::brown spot|7|85.7%|85.7%|0.750|rice::bacterial leaf blight (1)|
|rice::healthy|81|80.2%|85.2%|0.793|rice::rice blast (7)|
|rice::leaf scald|51|56.9%|66.7%|0.660|rice::rice blast (9)|
|rice::rice blast|83|54.2%|60.2%|0.645|rice::healthy (17)|
|rice::rice leaffolder|39|48.7%|59.0%|0.667|rice::leaf scald (6)|
|rice::rice skipper|7|100.0%|85.7%|0.857|rice::healthy (1)|
|rice::rice tungro|27|59.3%|59.3%|0.542|rice::healthy (4)|
|rice::sheath blight|7|85.7%|100.0%|0.933|—|
|rice::white stem borer|7|85.7%|85.7%|0.800|rice::rice leaffolder (1)|
|rice::yellow stem borer|7|85.7%|71.4%|0.833|rice::rice skipper (1)|

![Candidate top choices and abstentions](detection-002/rice/examples.jpg)

Examples are selected in manifest order. A wrong top choice can be hidden by abstention. Blank tiles indicate fewer than four examples in that category.

## Maize · linear-balanced-0.01

[Scores and confusion matrices](detection-002/maize/metrics.json) · [Head selection](detection-002/maize/selection.json) · [Test photos and predictions](detection-002/maize/test-images.csv) · [Keras evaluation](runs/maize-refit-002/evaluation.json)

Earlier fine-tuning comparison on validation images, best macro F1 per backbone

- MobileNetV2 0.691
- EfficientNetB0 0.707
- ResNet50 0.716

|Class|Test n|Old recall|New recall|New F1|Most frequent mistake|
|---|---:|---:|---:|---:|---|
|maize::aphid|7|100.0%|100.0%|1.000|—|
|maize::curvularia leaf spot|7|42.9%|57.1%|0.615|maize::maydis leaf blight (3)|
|maize::fall armyworm|7|100.0%|100.0%|0.933|—|
|maize::healthy|7|71.4%|85.7%|0.923|maize::maydis leaf blight (1)|
|maize::maydis leaf blight|7|28.6%|42.9%|0.316|maize::curvularia leaf spot (2)|
|maize::sorghum downy mildew|7|100.0%|100.0%|1.000|—|
|maize::turcicum leaf blight|7|14.3%|28.6%|0.400|maize::maydis leaf blight (5)|

![Candidate top choices and abstentions](detection-002/maize/examples.jpg)

Examples are selected in manifest order. A wrong top choice can be hidden by abstention. Blank tiles indicate fewer than four examples in that category.

## Wheat · linear-balanced-0.1

[Scores and confusion matrices](detection-002/wheat/metrics.json) · [Head selection](detection-002/wheat/selection.json) · [Test photos and predictions](detection-002/wheat/test-images.csv) · [Keras evaluation](runs/wheat-refit-002/evaluation.json)

Earlier fine-tuning comparison on validation images, best macro F1 per backbone

- MobileNetV2 0.922
- EfficientNetB0 0.911
- ResNet50 0.947

|Class|Test n|Old recall|New recall|New F1|Most frequent mistake|
|---|---:|---:|---:|---:|---|
|wheat::healthy|77|97.4%|97.4%|0.980|wheat::nitrogen deficiency (2)|
|wheat::leaf rust|47|100.0%|100.0%|1.000|—|
|wheat::nitrogen deficiency|20|90.0%|95.0%|0.927|wheat::healthy (1)|

![Candidate top choices and abstentions](detection-002/wheat/examples.jpg)

Examples are selected in manifest order. A wrong top choice can be hidden by abstention. Blank tiles indicate fewer than four examples in that category.