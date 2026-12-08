# Error analysis template

A short, repeatable way to look at the mistakes of a model. It uses 30 sampled mistakes. Thirty examples are enough to find kinds of mistakes. They are not enough to measure how common each kind is.

Home: [README](../README.md) | Docs index: [README](README.md) | Roadmap: [roadmap-advanced.md](roadmap-advanced.md)

## Steps

1. Run the sampler (it picks 30 wrong answers with a fixed seed):

   ```
   python src/make_error_sample.py --predictions results/finetuned_05b_probs_predictions.jsonl --test-file severity_test --name finetuned_05b
   ```

2. Open `results/error_analysis_finetuned_05b_severity_test.csv`. Each row has the CVE id, the label source, the gold label, the predicted label, the level gap, the raw output and the description.
3. Read the description and fill the `category` column with ONE category from the table below. Use `notes` for anything unclear.
4. Count the categories:

   ```
   python src/make_error_sample.py --summarize results/error_analysis_finetuned_05b_severity_test.csv
   ```

5. Write the counts in the results of the run (not in this template). Repeat for `severity_test_balanced` if wanted.

## Fixed categories

| Category (write exactly this) | Meaning |
|---|---|
| `adjacent` | Predicted one level away from the gold label (for example HIGH instead of CRITICAL) |
| `far` | Predicted two or more levels away from the gold label |
| `unparseable` | The output has no severity word |
| `text_too_vague` | The description does not contain enough information to decide |
| `likely_label_noise` | After reading the description, the gold label looks wrong or very debatable |
| `cna_style` | The gold label comes from a CNA and follows a scoring habit that the text does not show |
| `other` | None of the above (explain in `notes`) |

Order of the severity levels: LOW, MEDIUM, HIGH, CRITICAL.

## Rules

- One category per row. If two fit, take the first one in the table order and note the other.
- Decide from the description only. Do not look at the model's confidence while sorting.
- Do not change the categories between runs, or the counts cannot be compared.
- The sample has 30 mistakes from one test file. Say "of 30 sampled mistakes", never "of all mistakes".
