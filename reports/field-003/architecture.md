# Field 003 architecture benchmark

One stage per architecture chosen by validation macro F1 and loss. Baseline uses cpu-001. Fixed crop and processed images. No model promotion.
Unknown uses a common validation-only margin and confidence screen with a stricter healthy floor. This comparison excludes image quality and embedding rejection. See each bundle evaluation for actual classifier rejection.
Time is median warm batch-one Keras CPU latency over ten calls, excluding file I/O. Size includes checkpoint optimizer state where present. Counts of false healthy and false disease are before rejection.

|Crop|Model|Test n|Accuracy|Macro P|Macro R|Macro F1|Weighted F1|False healthy|False disease|Unknown|MiB|ms|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|maize|[baseline fine](architecture/maize-baseline.json)|49|65.31%|0.624|0.653|0.627|0.627|4|2|34.69%|200.9|135.7|
|maize|[EfficientNetB0 fine](architecture/maize-EfficientNetB0.json)|49|75.51%|0.726|0.755|0.733|0.733|0|0|57.14%|27.7|271.7|
|maize|[MobileNetV2 fine](architecture/maize-MobileNetV2.json)|49|67.35%|0.706|0.673|0.679|0.679|1|1|40.82%|20.8|44.4|
|maize|[ResNet50 fine](architecture/maize-ResNet50.json)|49|63.27%|0.613|0.633|0.617|0.617|1|1|26.53%|200.9|337.7|
|rice|[baseline fine](architecture/rice-baseline.json)|323|65.33%|0.715|0.753|0.722|0.649|34|16|58.20%|201.0|140.7|
|rice|[EfficientNetB0 fine](architecture/rice-EfficientNetB0.json)|323|58.82%|0.653|0.697|0.651|0.586|42|21|78.64%|27.8|119.7|
|rice|[MobileNetV2 head](architecture/rice-MobileNetV2.json)|323|56.97%|0.591|0.644|0.597|0.559|51|21|92.26%|9.4|39.2|
|rice|[ResNet50 fine](architecture/rice-ResNet50.json)|323|69.66%|0.761|0.718|0.720|0.695|27|13|61.92%|201.0|138.2|
|wheat|[baseline fine](architecture/wheat-baseline.json)|144|97.22%|0.958|0.958|0.958|0.972|2|2|12.50%|200.8|159.0|
|wheat|[EfficientNetB0 fine](architecture/wheat-EfficientNetB0.json)|144|94.44%|0.953|0.917|0.933|0.944|7|1|51.39%|27.6|79.5|
|wheat|[MobileNetV2 fine](architecture/wheat-MobileNetV2.json)|144|96.53%|0.946|0.963|0.954|0.966|2|3|30.56%|20.8|65.5|
|wheat|[ResNet50 fine](architecture/wheat-ResNet50.json)|144|97.92%|0.964|0.975|0.969|0.979|1|2|11.11%|200.8|196.3|
