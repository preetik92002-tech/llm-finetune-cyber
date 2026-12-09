# Ablation results

Each run: 1 epoch, same seed and evaluation settings. `not run` means no result file exists.
Macro-F1 is shown for all samples (all), NVD labels only and CNA labels only.

| Run | Group | LoRA rank | Severity examples | CNA share in train | Natural test: all | NVD | CNA | Balanced test: all | ATT&CK exact |
|---|---|---|---|---|---|---|---|---|---|
| abl_r8_n4000 | rank | 8 | 4000 | main data (about 16%) | not run | | | | |
| abl_r16_n4000 | rank | 16 | 4000 | main data (about 16%) | 0.383 | 0.394 | 0.356 | 0.466 | 0.176 |
| abl_r32_n4000 | rank | 32 | 4000 | main data (about 16%) | not run | | | | |
| abl_r16_n2000 | size | 16 | 2000 | main data (about 16%) | not run | | | | |
| abl_r16_n1000 | size | 16 | 1000 | main data (about 16%) | not run | | | | |
| abl_cna16 | label_source | 16 | 1600 | 16% | not run | | | | |
| abl_cna50 | label_source | 16 | 1600 | 50% | not run | | | | |
