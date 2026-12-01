# DerivBench Streamlit Demo

Interactive companion to the DerivBench report. It reads the frozen CSVs and JSON logs only:
no API keys, no live model calls, so a marker can reproduce every number on screen.

## Run locally

```bash
# from the repository root
python -m pip install -r demo/requirements.txt
python -m streamlit run demo/app.py
```

Opens on http://localhost:8501 by default.

## Pages

Six views, in sidebar order:

1. **Overview** - 280-task suite, 4,480 planned runs, model performance by family, valid-run coverage.
2. **Separation at the ceiling** - the four panels of the report's Section 3.1.3:
   - repetition stability (Macro, k = 5, temperature 0.3);
   - tolerance tightening (final answers 1e-2 to 1e-4; arguments at 1e-6);
   - paired latency over 150 Macro run pairs;
   - call-behaviour fingerprint (malformed calls, tool-sequence variants, latency dispersion).
3. **Audit: mac_0002** - the single audited DeepSeek conversion error, with the `r` value each run actually passed to `bs_price`.
4. **Hosted comparison** - baseline versus the 45-task hard distractor suite, by family.
5. **Macro qualitative analysis** - GLM-assisted rubric scores, with the calibration caveat.
6. **Interaction traces** - prompt, tool calls, arguments, outputs and final answer for any logged run.

Any view can be opened directly, e.g. `http://localhost:8501/?view=Audit:%20mac_0002`, which is the form used for the report and presentation screenshots.

## Definitions used on screen

- **Repetition stability**: a task counts as discrepant when the relative spread across its
  five runs exceeds `1e-8`. Two further Doubao Macro tasks differ only in the last bit of a float
  (relative spread below `1e-8`) and are not counted, which is why the table reads 13/30 rather
  than 15/30.
- **Tolerance**: `Final_answer_pass_pct` is the share of runs within the relative tolerance;
  the `arg 1e-6` rows re-check tool arguments rather than final answers.
- **Paired latency**: DeepSeek and Doubao runs are paired by (task, run index) over the 30 Macro
  tasks x 5 runs. The reported ratio is the median of per-pair ratios.

## Data sources

| What | Where |
| --- | --- |
| Baseline summary (Table 4) | `eval_results/summary_report.csv` |
| Stability / tolerance / fingerprint | `hosted_separation/*.csv` |
| mac_0002 audit | `hosted_separation/deepseek_macro_inconsistency_audit.csv` + `eval_results/deepseek/mac_0002_run*.json` |
| Hard distractor suite | `eval_results/hosted_model_performance_with_distraction/*.csv` |
| Macro rubric | `macro_judge_full_model_summary.csv`, `macro_full_coverage_table.csv` |
| All logs | `eval_results/{deepseek,doubao,qwen,llama}/*.json` |

Regenerate the separation tables with:

```bash
python hosted_separation/analyze_hosted_separation.py
```
