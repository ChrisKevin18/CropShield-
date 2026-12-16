# Maize dataset audit

400 original archive entries, including derivatives. 349 retained. 51 excluded.

| Source | Images | Repeated bytes beyond first | Quality flags | Retained |
|---|---:|---:|---|---:|
| Rice_and_Maize_Dataset | 400 | 1 | {} | 349 |

## Suitable labeled images

| Condition | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| maize::aphid | 34 | 8 | 7 | 49 |
| maize::curvularia leaf spot | 35 | 8 | 7 | 50 |
| maize::fall armyworm | 35 | 8 | 7 | 50 |
| maize::healthy | 35 | 8 | 7 | 50 |
| maize::maydis leaf blight | 35 | 8 | 7 | 50 |
| maize::sorghum downy mildew | 35 | 8 | 7 | 50 |
| maize::turcicum leaf blight | 35 | 8 | 7 | 50 |

## Exclusions and label uncertainty

Duplicate groups never cross splits. Image similarity cannot establish a wrong label. Excluded and unmapped images are unsuitable for supervised training without review.

- 50 — Archive reference images center on ears, silks, and larvae. Leaf-feeding symptoms are mapped from the separate FAW symptoms folder.
- 1 — exact duplicate