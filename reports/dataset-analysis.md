# CropShield AI dataset analysis

All four supplied archives were extracted separately, including the two nested wheat ZIPs.

| Source | Decoded images | Image folders | Decode exclusions | Formats | Most frequent dimensions |
| --- | ---: | ---: | ---: | --- | --- |
| Rice Dataset.zip | 21,305 | 19 | 0 | JPEG 20,831, PNG 474 | 1944x1944 (8,937), 500x500 (2,097), 2944x2944 (1,530) |
| Rice_and_Maize_Dataset.zip | 852 | 17 | 0 | JPEG 802, MPO 50 | 2048x2048 (98), 4896x3672 (78), 1064x2304 (63) |
| th422bg4yd-1.zip | 1,459 | 12 | 0 | JPEG 1,459 | 3024x2016 (859), 3024x4032 (600) |
| Winter Wheat Leaf Images Dataset.zip | 1,081 | 1 | 0 | JPEG 1,081 | 6144x8192 (694), 3072x4096 (181), 8192x6144 (175) |

## Duplicate and label audit

- 122 groups contain byte-identical files. Perceptual matching found 1,257 clusters with distinct encoded files.
- Rice photos supplied in the offline augmentation folders remain in this audit and are excluded from training splits.
- All winter wheat photographs are reserved for inspection with the user's approval. Their names and single folder carry no image-level condition labels.
- The labeled wheat bundle supplies both nitrogen-deficiency and leaf-rust class annotations. Control photos map to Healthy.
- The ICAR panicle-based false-smut folder and the fall-armyworm ear and silk reference folder are outside the selected leaf baseline. The separate fall-armyworm leaf-symptom folder remains eligible.
- The Rice, Insect, and Rice Stripes folders lack a verified diagnosis in the supplied labels and are excluded from supervised splits.

## Candidate class balance

These counts apply the reviewed folder mapping and quality checks. Duplicate conflicts and exact repeats are resolved during split preparation.

| Crop | Condition | Images before duplicate resolution |
| --- | --- | ---: |
| Maize | Aphid | 50 |
| Maize | Curvularia Leaf Spot | 50 |
| Maize | Fall Armyworm | 50 |
| Maize | Healthy | 50 |
| Maize | Maydis Leaf Blight | 50 |
| Maize | Sorghum Downy Mildew | 50 |
| Maize | Turcicum Leaf Blight | 50 |
| Rice | Bacterial Leaf Blight | 50 |
| Rice | Brown Spot | 50 |
| Rice | Healthy | 651 |
| Rice | Leaf Scald | 394 |
| Rice | Rice Blast | 693 |
| Rice | Rice Leaffolder | 292 |
| Rice | Rice Skipper | 50 |
| Rice | Rice Tungro | 239 |
| Rice | Sheath Blight | 50 |
| Rice | White Stem Borer | 52 |
| Rice | Yellow Stem Borer | 50 |
| Wheat | Healthy | 789 |
| Wheat | Leaf Rust | 368 |
| Wheat | Nitrogen Deficiency | 300 |

## Inspection outputs

- [Image-level audit](dataset/inspection.json)
- [Source-folder distribution](dataset/distribution.csv)
- [Rice samples](dataset/Rice%20Dataset-samples-1.png)
- [ICAR rice and maize samples](dataset/Rice_and_Maize_Dataset-samples-1.png)
- [Labeled wheat samples](dataset/th422bg4yd-1-samples-1.png)
- [Winter wheat samples](dataset/Winter%20Wheat%20Leaf%20Images%20Dataset-samples-1.png)
- [Architecture decision](architecture-decision.md)

## Frozen split v1

The `data-001` manifest contains 3,483 images and 21 canonical classes. Each of its 3,426 duplicate groups belongs to a single split. The manifest records 806 candidates withheld from perceptual groups spanning multiple canonical labels and 89 exact repeats removed after mapping. The perceptual matches indicate possible image overlap and do not establish that any individual label is wrong.

| Crop | Train | Validation | Test |
| --- | ---: | ---: | ---: |
| Maize | 244 | 56 | 49 |
| Rice | 1,516 | 327 | 323 |
| Wheat | 678 | 146 | 144 |

Every non-healthy class in this split has a sourced catalog entry. See the [processed manifest](../datasets/processed/data-001/manifest.json) for the image-level exclusions and per-class split distribution.
