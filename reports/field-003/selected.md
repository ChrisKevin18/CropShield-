# Field 003 selected classifiers

Only completed tests with matching holdouts. Raw accuracy uses the correct crop. Returned results also use embedding, confidence and margin checks. Automatic crop routing and camera quality checks are separate. No automatic deployment.

|Crop|Model|Test n|Raw accuracy|Macro F1|Weighted F1|Returned|Correct among returned|
|---|---|---:|---:|---:|---:|---:|---:|
|maize|[maize-cpu-001](../../models/versions/maize-cpu-001/evaluation.json) ResNet50|49|65.31%|0.627|0.627|26|88.46%|
|maize|[maize-field-003](../../models/versions/maize-field-003/evaluation.json) ResNet50|49|63.27%|0.617|0.617|31|80.65%|
|rice|[rice-cpu-001](../../models/versions/rice-cpu-001/evaluation.json) ResNet50|323|65.33%|0.722|0.649|131|80.92%|
|rice|[rice-field-003](../../models/versions/rice-field-003/evaluation.json) ResNet50|323|69.66%|0.720|0.695|166|81.93%|
|wheat|[wheat-cpu-001](../../models/versions/wheat-cpu-001/evaluation.json) ResNet50|144|97.22%|0.958|0.972|125|97.60%|
|wheat|[wheat-field-003](../../models/versions/wheat-field-003/evaluation.json) ResNet50|144|97.92%|0.969|0.979|128|97.66%|

## Maize

False healthy 1 before and 0 after screening. False disease 1 before and 0 after screening. Rejected 36.73%.

|Class|Old recall|New recall|New precision|New F1|
|---|---:|---:|---:|---:|
|maize::aphid|1.000|0.857|0.857|0.857|
|maize::curvularia leaf spot|0.429|0.286|0.333|0.308|
|maize::fall armyworm|1.000|1.000|0.700|0.824|
|maize::healthy|0.714|0.857|0.857|0.857|
|maize::maydis leaf blight|0.286|0.143|0.143|0.143|
|maize::sorghum downy mildew|1.000|1.000|1.000|1.000|
|maize::turcicum leaf blight|0.143|0.286|0.400|0.333|

Frequent errors and all false healthy errors

- maize::turcicum leaf blight → maize::maydis leaf blight (3)
- maize::maydis leaf blight → maize::curvularia leaf spot (3)
- maize::curvularia leaf spot → maize::maydis leaf blight (3)
- maize::maydis leaf blight → maize::turcicum leaf blight (2)
- maize::turcicum leaf blight → maize::fall armyworm (1)
- maize::aphid → maize::healthy (1)

TensorFlow Lite agreement on 32 validation images. [Checksums](../../models/tensorflow_lite/maize-field-003/parity.json).

## Rice

False healthy 27 before and 8 after screening. False disease 13 before and 4 after screening. Rejected 48.61%.

|Class|Old recall|New recall|New precision|New F1|
|---|---:|---:|---:|---:|
|rice::bacterial leaf blight|0.857|0.857|0.750|0.800|
|rice::brown spot|0.857|0.857|0.500|0.632|
|rice::healthy|0.802|0.840|0.716|0.773|
|rice::leaf scald|0.569|0.588|0.732|0.652|
|rice::rice blast|0.542|0.651|0.675|0.663|
|rice::rice leaffolder|0.487|0.615|0.686|0.649|
|rice::rice skipper|1.000|0.857|0.750|0.800|
|rice::rice tungro|0.593|0.630|0.567|0.596|
|rice::sheath blight|0.857|0.429|1.000|0.600|
|rice::white stem borer|0.857|0.857|1.000|0.923|
|rice::yellow stem borer|0.857|0.714|1.000|0.833|

Frequent errors and all false healthy errors

- rice::rice blast → rice::healthy (16)
- rice::healthy → rice::rice blast (9)
- rice::leaf scald → rice::rice tungro (7)
- rice::leaf scald → rice::rice blast (7)
- rice::rice blast → rice::leaf scald (6)
- rice::rice tungro → rice::healthy (4)
- rice::rice leaffolder → rice::healthy (3)
- rice::leaf scald → rice::healthy (3)
- rice::rice skipper → rice::healthy (1)

TensorFlow Lite agreement on 32 validation images. [Checksums](../../models/tensorflow_lite/rice-field-003/parity.json).

## Wheat

False healthy 1 before and 1 after screening. False disease 2 before and 2 after screening. Rejected 11.11%.

|Class|Old recall|New recall|New precision|New F1|
|---|---:|---:|---:|---:|
|wheat::healthy|0.974|0.974|0.987|0.980|
|wheat::leaf rust|1.000|1.000|1.000|1.000|
|wheat::nitrogen deficiency|0.900|0.950|0.905|0.927|

Frequent errors and all false healthy errors

- wheat::healthy → wheat::nitrogen deficiency (2)
- wheat::nitrogen deficiency → wheat::healthy (1)

TensorFlow Lite agreement on 32 validation images. [Checksums](../../models/tensorflow_lite/wheat-field-003/parity.json).
