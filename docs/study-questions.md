# Study questions

Concept-check questions about fine-tuning, with short answers taken from this project. Cover the answer, try to answer, then compare. Every number comes from a file in this repo (see the [results ledger](results-ledger.md)).

Home: [README](../README.md) | Docs index: [README](README.md) | Glossary: [glossary.md](glossary.md) | Overview: [overview.md](overview.md)

> Update rule: when a result changes, check the answers that quote it.

## Data

**1. Why are the CVEs split by publication date and not at random?**
A random split puts CVEs from the same month, often written from the same template, into both train and test. The test score would then be too high. Here train is 2022-01-01 to 2024-09-30, validation is Q4 2024 and test is 2025, so the model is tested on newer CVEs than it learned from. See [stage 04](stage-04-dataset-building/README.md#why-this-works).

**2. Why are the ATT&CK examples split by group or software?**
So that no group appears in two splits. Otherwise the model could learn how one group's descriptions are written instead of learning the techniques. The splits have 594, 211 and 211 sources, and validation and test each hold 9 techniques that are not in train.

**3. What did near-duplicate removal do, and why does it matter?**
After exact duplicates were removed (7,546), MinHash LSH with a Jaccard threshold of 0.85 removed 8,574 more records, leaving 122,752. Templated CVE text often differs by a product name or a version. Near-copies in train and test would leak answers. The train-leak check after this step removed 0, because the step had already removed copies across splits.

**4. What is the label-source shift?**
A CVE score comes from the NVD or from a CNA. CNA scores are 16.0% of the final train file but 62.1% of the natural test file. A model can learn the scoring style of one source. Every severity metric is therefore reported for NVD and CNA labels separately.

## Training

**5. What does "loss only on the answer" mean?**
Each example is split into a prompt (system and user messages) and a completion (the assistant answer). The loss is computed only on the completion tokens. The model is not trained to repeat the CVE description, only to produce the label. See [stage 05](stage-05-smoke-test/README.md#why-this-works).

**6. How many parameters does the LoRA adapter train, and how do you check the number?**
8,798,208. Rank 16 on 7 projection layers in each of 24 layers. For a layer with input size `d_in` and output size `d_out`, LoRA adds `r x (d_in + d_out)` parameters. Adding up q, k, v, o, gate, up and down projections gives 366,592 per layer, and 24 layers give 8,798,208. That is the number in the training log. See [stage 06](stage-06-qlora-training/README.md#why-this-works).

**7. What do rank and alpha do?**
The rank is the size of the two small matrices of the adapter. Alpha scales the adapter's output: the update is multiplied by alpha divided by rank (here 32 / 16 = 2). A larger rank can learn more but trains more parameters.

**8. Why are the base weights in 4 bits but the adapter weights in float32?**
The frozen base weights only need to be read, so 4-bit NF4 saves memory. The adapter weights get small updates every step. In 16-bit numbers such small updates can round away. In this project the adapters were first created as bfloat16, which broke fp16 gradient clipping ([E18](errors-and-fixes.md#e18)). They are now cast to float32.

**9. Why did three training steps show `grad_norm: nan`?**
With fp16 mixed precision the loss is multiplied by a large scale before the backward pass, so small gradients do not round to zero. If a gradient becomes too large (infinite or not a number), that step is skipped and the scale is lowered. In the log the `nan` steps were 1, 3 and 16, and the learning rate did not move on the next step (step 2 shows 0, the same as step 1). This matches a skipped optimizer step. It was not confirmed in the code.

**10. What did the learning-rate schedule look like?**
Linear warmup to 0.0002 over 30 real steps (the rate grows by about 0.0000067 per step), reached at logged step 34 because 3 steps were skipped, then cosine decay to almost 0 (1.5e-8 at step 744).

**11. The plan said 750 steps, the run had 744. Why?**
Likely cause, not confirmed. 50 training examples are longer than 512 tokens, and in all 50 the prompt alone already fills the 512 tokens, so the whole answer is cut. Their labels are fully masked, and TRL's step "Dropping fully masked examples" would remove them. 5,950 examples left, 1,488 batches of 4, 372 steps per epoch, 744 for 2 epochs. The log shows epoch 1.0 at step 372 but not how many examples were dropped.

## Evaluation

**12. Why is macro-F1 reported next to accuracy?**
"Always MEDIUM" gets accuracy 0.510 on the natural test file, because half the examples are MEDIUM. Its macro-F1 is only 0.169: F1 is 0.676 for MEDIUM and 0 for the other three classes, and the mean of four numbers is 0.169. Macro-F1 gives every class the same weight.

**13. Why is there a balanced test file?**
The natural test file has only 26 LOW examples, so a score on LOW is noisy. The balanced file has 150 of each class.

**14. Why does the parser read "the first severity word"?**
The model may write more than the label. The parser takes the first whole word CRITICAL, HIGH, MEDIUM or LOW. An output without such a word is "unparseable" and counts as wrong. The fine-tuned model had 4 unparseable severity answers. All four describe Linux kernel output ("This is a stack trace from the Linux kernel ...") instead of giving a label.

**15. Why compare with TF-IDF?**
Because a simple baseline sets the bar. In this project TF-IDF with logistic regression has a higher severity macro-F1 than the fine-tuned model on both test files (0.448 against 0.400 on the natural file). Without the baseline the fine-tuned score would look better than it is.

**16. What does a paired test add?**
Both models answer the same 1,000 examples. A paired test looks only at the examples where they disagree, which removes the noise that both share. McNemar's test counts "A right, B wrong" against "A wrong, B right". Against TF-IDF on the natural file: the fine-tuned model is right where TF-IDF is wrong on 81 examples, and the other way round on 168; p = 3.7e-08. McNemar is about accuracy. The bootstrap interval is about macro-F1, so the two can disagree: for CNA labels on the natural file McNemar gives p = 0.016, while the macro-F1 interval includes 0.

**17. What is calibration, and is this model calibrated?**
A model is calibrated if its "70% sure" answers are right about 70% of the time. Expected calibration error (ECE) measures the gap. This model is overconfident: on the natural file its mean confidence is 0.590 but its accuracy 0.449 (ECE 0.141); on the balanced file 0.603 against 0.484 (ECE 0.119).

## Results

**18. What did the fine-tuned model learn?**
On ATT&CK it went from 0.000 exact match (base model) to 0.421, and 0.572 for the parent technique. On severity it went from macro-F1 0.057 (zero-shot) and 0.250 (few-shot) to 0.400 on the natural test file. It still did not beat TF-IDF there.

**19. What kind of severity mistakes did it make?**
On the natural test file, 458 of the 549 wrong answers that had a label are one level away from the gold label (3 more answers were unparseable) (for example HIGH instead of CRITICAL), counted from the confusion matrix. The largest single group is MEDIUM answered as HIGH (163).

**20. What does the made-up CVE id check show?**
All three models gave a severity for 50 of 50 CVE ids that do not exist. Fine-tuning taught the model to always answer with a label, and it did not teach it to say "unknown".

**21. What can not be concluded from one run?**
Whether the gap to TF-IDF is larger than noise, and whether another seed would give the same order. There is one training run with one seed and no confidence intervals yet.
