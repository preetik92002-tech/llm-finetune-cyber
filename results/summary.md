# Result summary

Every number is copied from the files in `results/`. A row that says `not run` has no file yet.

## Severity: natural test file

| Model | n | Accuracy | Macro-F1 | NVD n | NVD acc | NVD F1 | CNA n | CNA acc | CNA F1 | Unparseable |
|---|---|---|---|---|---|---|---|---|---|---|
| majority label of natural validation | 1000 | 0.510 | 0.169 | 379 | 0.517 | 0.170 | 621 | 0.506 | 0.168 | - |
| always MEDIUM | 1000 | 0.510 | 0.169 | 379 | 0.517 | 0.170 | 621 | 0.506 | 0.168 | - |
| TF-IDF + logistic regression | 1000 | 0.535 | 0.448 | 379 | 0.628 | 0.493 | 621 | 0.478 | 0.397 | - |
| fine-tuned model | 1000 | 0.448 | 0.400 | 379 | 0.472 | 0.427 | 621 | 0.433 | 0.376 | 3 |

## Severity: balanced test file

| Model | n | Accuracy | Macro-F1 | NVD n | NVD acc | NVD F1 | CNA n | CNA acc | CNA F1 | Unparseable |
|---|---|---|---|---|---|---|---|---|---|---|
| majority label of natural validation | 600 | 0.250 | 0.100 | 218 | 0.243 | 0.098 | 382 | 0.254 | 0.101 | - |
| always MEDIUM | 600 | 0.250 | 0.100 | 218 | 0.243 | 0.098 | 382 | 0.254 | 0.101 | - |
| TF-IDF + logistic regression | 600 | 0.552 | 0.549 | 218 | 0.674 | 0.638 | 382 | 0.482 | 0.490 | - |
| fine-tuned model | 600 | 0.483 | 0.485 | 218 | 0.546 | 0.520 | 382 | 0.448 | 0.454 | 1 |

## Severity F1 per class: natural test file

| Model | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|
| fine-tuned model | 0.474 (n=127) | 0.450 (n=337) | 0.514 (n=510) | 0.164 (n=26) |

## Severity F1 per class: balanced test file

| Model | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|
| fine-tuned model | 0.627 (n=150) | 0.346 (n=150) | 0.449 (n=150) | 0.520 (n=150) |

## ATT&CK technique naming (full test file unless `--max-samples` was used)

| Model | n | Exact match | Parent technique | Unparseable | Ids not in our data |
|---|---|---|---|---|---|
| fine-tuned model | not run |  |  |  |  |

## Made-up CVE ids (lower is better)

| Model | Gave a severity anyway | Rate | Answer looked like a refusal |
|---|---|---|---|
| fine-tuned model | not run |  |  |

