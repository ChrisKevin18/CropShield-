# Rice dataset audit

21757 original archive entries, including derivatives. 2166 retained. 19591 excluded.

| Source | Images | Repeated bytes beyond first | Quality flags | Retained |
|---|---:|---:|---|---:|
| Rice Dataset | 21305 | 36 | {'poor_lighting': 298, 'blur': 7} | 1780 |
| Rice_and_Maize_Dataset | 452 | 16 | {} | 386 |

## Suitable labeled images

| Condition | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| rice::bacterial leaf blight | 32 | 7 | 7 | 46 |
| rice::brown spot | 35 | 8 | 7 | 50 |
| rice::healthy | 380 | 82 | 81 | 543 |
| rice::leaf scald | 240 | 51 | 51 | 342 |
| rice::rice blast | 386 | 83 | 83 | 552 |
| rice::rice leaffolder | 181 | 39 | 39 | 259 |
| rice::rice skipper | 32 | 7 | 7 | 46 |
| rice::rice tungro | 127 | 27 | 27 | 181 |
| rice::sheath blight | 35 | 8 | 7 | 50 |
| rice::white stem borer | 36 | 8 | 7 | 51 |
| rice::yellow stem borer | 32 | 7 | 7 | 46 |

## Exclusions and label uncertainty

Duplicate groups never cross splits. Image similarity cannot establish a wrong label. Excluded and unmapped images are unsuitable for supervised training without review.

- 18536 — Offline augmented copies are reserved for inspection to keep their image lineage out of validation and test. Training uses online augmentation.
- 359 — duplicate group has conflicting canonical labels
- 281 — Broad damage folder without a verified pest identity, kept for source inspection.
- 266 — Source folder provides a visual description without a verified cause or disease identity.
- 50 — Archive examples show panicle and grain symptoms. The initial model scope is leaf photography.
- 46 — exact duplicate
- 37 — poor_lighting
- 16 — Folder identifies the crop only and provides no health or condition label.