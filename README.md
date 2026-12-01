# DerivBench

**A reproducible benchmark for evaluating LLM agents on derivatives tool-use: option pricing, Greeks / hedging and macroeconomic shock interpretation.**

HUANG Liangshuang (SID 21035747) - EMIA 4991 Interdisciplinary Capstone Project, The Hong Kong University of Science and Technology (project EMIA-DMCA-12).

DerivBench gives every model the same black-box toolkit (Black-Scholes, CRR American pricer, GARCH, a seeded delta-hedging simulator) and scores **the tool call**, not only the final number: tool-name selection, argument correctness, final-answer correctness and, for qualitative Macro tasks, a six-dimension rubric with inter-rater statistics and a calibrated LLM judge. Because hosted models sit at the accuracy ceiling, the project also ships a zero-cost *separation layer* (repeat stability, tolerance tightening, paired latency, call-behaviour fingerprints) that still ranks near-ceiling models.

## At a glance

| | |
| --- | --- |
| Task suite | 280 tasks: European 120, American 30, Hedging 100 (Delta 40 / Gamma 15 / Vega 15 / Theta 15 / dynamic 15), Macro 30 |
| Robustness suite | 45-task hard-distractor set (European / American / Hedging) for the hosted pair |
| Model ladder | DeepSeek-V3, Doubao-2.1-lite (hosted, k = 5); Qwen3-1.7B, Llama-3.2-3B via Ollama (local, k = 3) |
| Runs | 4,480 planned; every run logged as structured JSON (turns, tool calls, arguments, outputs, latency) |
| Ground truth | Closed-form Black-Scholes, CRR binomial tree (N = 200), seeded Monte Carlo (seed = 42) |
| Data | Frozen S&P 500 snapshot, 1970-01-02 to 2026-06-26 (14,243 closes) - no live API calls during evaluation |

## Repository layout

```
.
├── tools/                  black-box toolkit: bs_pricing, american_pricer, garch_forecast, hedging_sim
├── generate_tasks.py       parametric task generation -> data/frozen/tasks_full.json
├── generate_distractor_task.py
├── harness.py              ReAct-style agent loop, tool schemas, structured logging
├── run_eval.py             baseline evaluation (model, --k, --concurrency, resume support)
├── run_eval_with_distraction.py
├── scoring.py              frozen scoring rule -> eval_results/summary_report.csv
├── scoring_distraction.py
├── run_k3_sensitivity.py   fixed-rule k = 3 vs k = 5 check (Appendix D)
├── run_macro_judge_pilot.py / run_macro_judge_full.py   GLM judge, calibrated against human ratings
├── analyze_macro_rubric.py / rescore_macro_existing.py
├── hosted_separation/      repeat stability, tolerance tightening, call fingerprints, mac_0002 audit
├── data/frozen/            task JSON + frozen S&P 500 snapshot
├── eval_results/           frozen run logs per model + summary CSVs (the numbers in the report)
├── figures/                report figures (regenerate_figures.py)
├── demo/                   Streamlit demo reading only the frozen logs (no API keys)
├── tests/                  unit tests for the toolkit
├── research_package/       report drafts, rubric artefacts, analysis scripts
└── generate_final_report_pdf.py / generate_final_report_draft.py   report generators
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q tests          # 16 tests on the toolkit
```

**Reproduce the result tables from the frozen logs** (no model calls needed):

```bash
python scoring.py                               # Table 4 -> eval_results/summary_report.csv
python hosted_separation/analyze_hosted_separation.py
python run_k3_sensitivity.py
python regenerate_figures.py
```

**Streamlit demo** (reads CSV / JSON only):

```bash
pip install -r demo/requirements.txt
python -m streamlit run demo/app.py
```

**Run a live evaluation** (needs API keys; local models via [Ollama](https://ollama.com)):

```bash
export DEEPSEEK_API_KEY=...   # deepseek
export DOUBAO_API_KEY=...     # Volcano Ark
ollama pull qwen3:1.7b && ollama pull llama3.2:3b
python run_eval.py deepseek --k 5 --concurrency 5
python run_eval.py qwen --k 3 --concurrency 1
python run_eval_with_distraction.py deepseek
```

Run from the repository root: scripts use relative paths such as `data/frozen/tasks_full.json`.

## Scoring rule (frozen)

- **Tool Accuracy (strict)** = correct tool name **and** all extracted arguments within 1e-4 **and** the final answer correct.
- Macro tasks accept two `bs_price` calls (old and new state) as a valid path; argument correctness checks both states, unit conversion (e.g. 25 bp = 0.0025), unchanged inputs and the final price change within 0.01.
- MAPE is computed on valid outputs only; valid-run counts, failure rates and invalid-MAPE rates are reported alongside. Medians are reported next to means because near-zero references inflate percentage errors.
- All logs were rescored under this rule; no model was rerun for the revision.

## Rubric artefacts

`macro_rubric_v3.md` (anchored descriptors), `macro_rubric_v3_agreement_summary.csv` (human inter-rater kappa, 20 double-scored cases), `macro_judge_full_model_summary.csv` (judge scores for the full corpus). The judge prompt is embedded in `run_macro_judge_full.py`.

## Citation / report

The final report (`DerivBench_Final_Report_draft1.pdf`) is submitted separately with the course deliverables. If you reuse the benchmark, please cite the project and the benchmarks it draws on (FinBen, FinToolBench, TraderBench) listed in the report's reference list.
