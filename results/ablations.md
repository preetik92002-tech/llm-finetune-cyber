# Ablation results

Each run: 1 epoch, same seed and evaluation settings. `not run` means no result file exists.
Macro-F1 is shown for all samples (all), NVD labels only and CNA labels only.

| Run | Group | LoRA rank | Severity examples | CNA share in train | Natural test: all | NVD | CNA | Balanced test: all | ATT&CK exact |
|---|---|---|---|---|---|---|---|---|---|
| abl_r8_n4000 | rank | 8 | 4000 | main data (about 16%) | 0.381 | 0.397 | 0.352 | 0.480 | 0.066 |
| abl_r16_n4000 | rank | 16 | 4000 | main data (about 16%) | 0.383 | 0.394 | 0.356 | 0.466 | 0.176 |
| abl_r32_n4000 | rank | 32 | 4000 | main data (about 16%) | 0.375 | 0.392 | 0.349 | 0.473 | 0.270 |
| abl_r16_n2000 | size | 16 | 2000 | main data (about 16%) | 0.381 | 0.425 | 0.334 | 0.458 | 0.116 |
| abl_r16_n1000 | size | 16 | 1000 | main data (about 16%) | 0.285 | 0.297 | 0.266 | 0.362 | 0.113 |
| abl_cna16 | label_source | 16 | 1600 | 16% | 0.334 | 0.383 | 0.287 | 0.421 | 0.109 |
| abl_cna50 | label_source | 16 | 1600 | 50% | 0.303 | 0.360 | 0.262 | 0.405 | 0.113 |
