# Glossary

Simple definitions for the terms used in this repo. Home: [README](../README.md)

## Ablation
An experiment where you change one thing at a time (for example, remove deduplication) and compare results, to learn which part of the pipeline matters. Used in [stage 08](stage-08-ablations/README.md).

## API key
A secret string that identifies you to a web service. The NVD gives out a free one that allows more requests per minute. Keep it in `.env`, never in code.

## Base severity
The label CVSS gives a vulnerability: `CRITICAL`, `HIGH`, `MEDIUM` or `LOW` (`NONE` also exists for score 0). It comes from the [CVSS](#cvss) base score. This is what the severity task asks the model to predict.

## Baseline
The result you get before any fine-tuning (or from a very simple method). A fine-tuned model is only useful if it beats it.

## Chat format
Training examples written as a list of messages with roles: `system` (instructions), `user` (the input) and `assistant` (the answer the model should give). Here every line of the dataset files is `{"messages": [...]}`.

## Class balancing
Making each label appear a similar number of times in the training data, so the model does not just learn to always say the most common label. Here: a cap per severity class in the train set.

## CNA
CVE Numbering Authority. An organisation (often the software vendor) allowed to assign CVE ids. A CNA can also give its own CVSS score. See [CVE](#cve).

## CVE
Common Vulnerabilities and Exposures. A public id (like `CVE-2024-12345`) plus a short description for one known security flaw.

## CVSS
Common Vulnerability Scoring System. A way to score how serious a flaw is, from 0 to 10. Version 3.x scores give a [base severity](#base-severity). This repo uses v3.x only.

## CWE
Common Weakness Enumeration. A list of kinds of software mistakes, such as `CWE-79` (cross-site scripting). A CVE can be linked to one or more CWE ids.

## Data leakage
When information from the test data gets into the training data (for example, the same text in both). Scores then look better than they really are.

## Data split
Dividing data into three parts: **train** (the model learns from it), **validation** (used to tune choices) and **test** (used once at the end to judge the model).

## Exponential backoff
After a failed request, wait a short time, then wait twice as long after each next failure, up to a limit. This repo waits 10, 20, 40, 80, 160 seconds, then 300 seconds at most.

## Environment variable (`.env`)
A named setting kept outside the code. A `.env` file holds them for local use. Here: `NVD_API_KEY`. The file is git-ignored.

## Fine-tuning
Training an already-trained model a bit more on your own examples so it gets better at your task.

## Hallucination
When a model gives a confident answer that is wrong or made up, such as a technique id that does not exist.

## Intrusion set
MITRE's name for a group of attackers (a "threat group"), such as APT29. In the data it is the source of some `uses` relationships.

## Jaccard similarity
A score from 0 to 1 for how much two sets overlap: size of what they share divided by size of everything in either. 1 means identical sets.

## JSONL
JSON Lines. A text file with one JSON object per line. Easy to read one line at a time, so it saves memory.

## LoRA
A fine-tuning method that trains small extra matrices instead of changing all the model's weights. It needs far less memory.

## LSH
Locality-Sensitive Hashing. A trick to find similar items fast without comparing every pair. See [MinHash](#minhash).

## MinHash
A short fingerprint of a set (here, a set of word [shingles](#shingle)). Two similar texts have similar fingerprints, so [Jaccard similarity](#jaccard-similarity) can be estimated quickly.

## MITRE ATT&CK
A public knowledge base of how attackers behave, organised into tactics (goals) and techniques (ways to reach the goals). This repo uses the Enterprise matrix.

## Model card
A short document describing a model: what it was trained on, how it was tested, what it is good and bad at, and its limits. See [stage 09](stage-09-results-and-model-card/README.md).

## Near-duplicate
Two texts that are not identical but almost the same (for example, one word changed). Removed so the model does not memorise and so the test set stays fair.

## NVD
National Vulnerability Database. The US government site that adds scores and details to CVE entries and offers them through a web API.

## Overfitting
When a model learns its training examples too closely and does badly on new ones.

## QLoRA
[LoRA](#lora) on top of a model that is stored in a compressed (4-bit) form. It lets you fine-tune a model on a laptop-sized GPU.

## Quantization
Storing a model's numbers with fewer bits (for example 4 instead of 16) to save memory, at a small cost in accuracy.

## Rate limit
A cap on how many requests you may send in a time window. The NVD allows 5 requests per 30 seconds without a key and 50 with one.

## Shingle
A small piece of text used for comparing documents. Word 3-shingles are every run of 3 words in a row: "the quick brown fox" gives "the quick brown" and "quick brown fox".

## SLM
Small language model. A language model small enough to run on modest hardware.

## Smoke test
A tiny, fast run that only checks the whole pipeline works from start to end, before spending hours on the real run. See [stage 05](stage-05-smoke-test/README.md).

## STIX
Structured Threat Information Expression. A JSON format for sharing threat data. The ATT&CK download is a STIX "bundle": one file with a list of objects (techniques, groups, relationships and so on).

## Technique / sub-technique
An ATT&CK entry for one way of attacking, with an id like `T1566` (technique) or `T1566.001` (sub-technique, a more specific version).

## Virtual environment
A private folder of Python packages for one project, so its versions do not clash with other projects. Created with `python -m venv .venv`.

## Class imbalance
When some labels are much rarer than others. Here LOW is about 2% of the cleaned CVEs. Plain accuracy can look good even if the model never predicts the rare class. See [macro-F1](#macro-f1).

## Confusion matrix
A table that shows, for each true label, how often the model predicted each label. The diagonal holds the right answers.

## Epoch
One full pass over the training data. Training for 2 epochs means the model sees every example twice.

## Label source
Who gave a CVE its CVSS score: the NVD's own analysts (`nvd`) or the CNA, often the vendor (`cna`). This repo prefers the NVD score and stores which one it used.

## Macro-F1
An average of the F1 score of each class. F1 mixes precision (how many predicted items were right) and recall (how many true items were found). Every class counts the same, so a rare class is not hidden.

## Adapter
The small set of trained weights that LoRA adds to a frozen model. In this project it has 8,798,208 parameters. It is saved on its own and loaded on top of the base model, or merged into it.

## Alpha (LoRA)
A number that scales the adapter's output. The change that LoRA adds is multiplied by alpha divided by the rank. Here alpha is 32 and the rank 16, so the scale is 2. It is not a learning rate.

## Base model
The pre-trained model before fine-tuning. Here `Qwen/Qwen2.5-0.5B-Instruct`. Its weights stay frozen during LoRA training.

## Bootstrap
A way to estimate how much a score could change with a different test sample: draw the same number of examples again with replacement, compute the score, repeat many times (here 1,000) and look at the spread. The 2.5th and 97.5th percentiles give a 95% interval.

## Chat template
The fixed text format in which an instruct model was trained on conversations. It wraps each message in role markers. Training and evaluation must use the same template. See [stage 05](stage-05-smoke-test/README.md#why-this-works).

## Completion and prompt
A training example split into two parts: the prompt (system and user messages) and the completion (the assistant answer). See [label masking](#label-masking).

## Cosine schedule
A learning-rate schedule that lowers the rate along half a cosine wave, from the peak down to almost 0 at the end of training. In the main run it went from 0.0002 at step 34 to 0.000000015 at step 744.

## Expected calibration error (ECE)
How far a model's confidence is from its real accuracy, on average. Answers are put into bins by confidence (here 10), and the gap between mean confidence and accuracy in each bin is averaged, weighted by the size of the bin. 0 means perfectly calibrated.

## Calibration
How well a model's confidence matches how often it is right. See [expected calibration error](#expected-calibration-error-ece).

## Effective batch size
The number of examples behind one optimizer step: the batch size per forward pass times the gradient accumulation steps. Here 4 x 4 = 16.

## Gradient accumulation
Adding up the gradients of several small batches before one optimizer step, so a small GPU can train with a larger effective batch.

## Gradient norm (`grad_norm`)
The size of all gradients together, logged at every step. `nan` means the gradients overflowed and, with fp16 loss scaling, that step was skipped. See [stage 06](stage-06-qlora-training/README.md#why-this-works).

## Greedy decoding
At each step the model writes its most likely next token. No sampling, so the same input always gives the same answer. Used for every evaluation here.

## Label masking
Computing the loss only on the answer tokens, not on the prompt tokens. In TRL this is `completion_only_loss=True`. The model learns to produce the label, not to repeat the input.

## Label-source shift
A difference between train and test in who gave the labels. Here CNA scores are 16.0% of the final train file but 62.1% of the natural test file. See [label source](#label-source).

## Learning rate and warmup
The learning rate sets how big each update is. Warmup starts it at 0 and raises it over the first steps (here 30) so the first noisy gradients do not move the adapter too far.

## Loss scaling (fp16)
With fp16 mixed precision the loss is multiplied by a large number before the backward pass, so small gradients do not round to 0. The gradients are divided by it again before the update. If they overflow, the step is skipped and the scale is lowered.

## McNemar test
A paired test for two models on the same examples. It uses only the examples where exactly one model is right, and asks whether one model wins those clearly more often than a coin toss would.

## Mixed precision
Doing most of the math in 16-bit numbers (fp16 on a T4) for speed and memory, while keeping the weights that are trained, and the updates, in 32-bit float.

## NF4
NormalFloat4. A 4-bit number format whose 16 levels are spaced for weights that follow a bell-shaped spread. QLoRA stores the frozen base weights in NF4 and turns them back into 16 bits when they are used.

## Optimizer step
One update of the trainable weights. The main run had 744 (the plan said 750; TRL dropped 50 of 6,000 fully masked examples, confirmed; the cause is not confirmed).

## Paired test
A test that compares two models on the same examples, example by example, instead of comparing two overall scores. It removes the noise that both share. See [bootstrap](#bootstrap) and [McNemar test](#mcnemar-test).

## Parsing (of answers)
Turning the model's text into a label with a fixed rule. Here: the first whole word CRITICAL, HIGH, MEDIUM or LOW, or the first technique id like `T1566.001`. No match means unparseable, which counts as wrong.

## Precision and recall
Precision: of the answers "X", how many are right. Recall: of the true X examples, how many were found. F1 combines both. For LOW on the natural test file the fine-tuned model has recall 0.654 and precision 0.094.

## Rank (LoRA)
The size of the two thin matrices of a LoRA adapter. A layer with input size `d_in` and output size `d_out` gets `rank x (d_in + d_out)` trainable numbers. Here the rank is 16.

## Tokenization
Cutting text into tokens, the units a model reads and writes. The length limit (`max_length: 512`) counts tokens after the chat template is applied.

## Truncation
Cutting an example that is longer than the length limit. Here the end is cut, which removes the answer. 50 of the 6,000 training examples of the main run are longer than 512 tokens.

## Zero-shot and few-shot
Zero-shot: the model gets only the question. Few-shot: it also gets a few worked examples in the prompt (here 4). Neither changes the model's weights.
