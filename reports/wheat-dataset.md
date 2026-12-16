# Wheat dataset audit

2540 original archive entries, including derivatives. 968 retained. 1572 excluded.

| Source | Images | Repeated bytes beyond first | Quality flags | Retained |
|---|---:|---:|---|---:|
| Winter Wheat Leaf Images Dataset | 1081 | 0 | {} | 0 |
| th422bg4yd-1 | 1459 | 70 | {'poor_lighting': 1, 'blur': 1} | 968 |

## Suitable labeled images

| Condition | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| wheat::healthy | 361 | 77 | 77 | 515 |
| wheat::leaf rust | 221 | 48 | 47 | 316 |
| wheat::nitrogen deficiency | 96 | 21 | 20 | 137 |

## Exclusions and label uncertainty

Duplicate groups never cross splits. Image similarity cannot establish a wrong label. Excluded and unmapped images are unsuitable for supervised training without review.

- 1081 — Unlabeled archive reserved for inspection at the user's direction.
- 447 — duplicate group has conflicting canonical labels
- 42 — exact duplicate
- 1 — poor_lighting
- 1 — blur