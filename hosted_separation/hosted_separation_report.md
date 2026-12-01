# Hosted-Model Separation Analysis (zero-cost, log-only)

Three discriminators applied to existing k=5 logs; no new runs.

## 1. Repetition stability

| Model | Category | N_tasks | Tasks_with_inconsistent_answers | Inconsistent_pct | Mean_answer_std | Worst_single_run_rel_err_pct |
|---|---|---|---|---|---|---|
| DeepSeek-V3 | American | 30 | 0 | 0.0 | 0.0 | 1.275351 |
| DeepSeek-V3 | European | 120 | 0 | 0.0 | 0.0 | 2.162661 |
| DeepSeek-V3 | Hedging | 100 | 0 | 0.0 | 0.0 | 25.575592 |
| DeepSeek-V3 | Macro | 30 | 12 | 40.0 | 0.01744164 | 857.709669 |
| Doubao-2.1-lite | American | 30 | 0 | 0.0 | 0.0 | 1.275351 |
| Doubao-2.1-lite | European | 120 | 0 | 0.0 | 0.0 | 2.162661 |
| Doubao-2.1-lite | Hedging | 100 | 0 | 0.0 | 0.0 | 25.575592 |
| Doubao-2.1-lite | Macro | 30 | 13 | 43.33 | 4.01e-06 | 0.062079 |


## 2. Tolerance tightening

| Model | Category | Tolerance | Final_answer_pass_pct |
|---|---|---|---|
| DeepSeek-V3 | American | 0.01 | 100.0 |
| DeepSeek-V3 | European | 0.01 | 100.0 |
| DeepSeek-V3 | Hedging | 0.01 | 100.0 |
| DeepSeek-V3 | Macro | 0.01 | 98.67 |
| DeepSeek-V3 | American | 0.001 | 100.0 |
| DeepSeek-V3 | European | 0.001 | 100.0 |
| DeepSeek-V3 | Hedging | 0.001 | 100.0 |
| DeepSeek-V3 | Macro | 0.001 | 98.67 |
| DeepSeek-V3 | American | 0.0001 | 100.0 |
| DeepSeek-V3 | European | 0.0001 | 100.0 |
| DeepSeek-V3 | Hedging | 0.0001 | 100.0 |
| DeepSeek-V3 | Macro | 0.0001 | 98.67 |
| DeepSeek-V3 | American | arg 1e-6 | 100.0 |
| DeepSeek-V3 | European | arg 1e-6 | 100.0 |
| DeepSeek-V3 | Hedging | arg 1e-6 | 100.0 |
| DeepSeek-V3 | Macro | arg 1e-6 | 66.67 |
| Doubao-2.1-lite | American | 0.01 | 100.0 |
| Doubao-2.1-lite | European | 0.01 | 100.0 |
| Doubao-2.1-lite | Hedging | 0.01 | 100.0 |
| Doubao-2.1-lite | Macro | 0.01 | 100.0 |
| Doubao-2.1-lite | American | 0.001 | 100.0 |
| Doubao-2.1-lite | European | 0.001 | 100.0 |
| Doubao-2.1-lite | Hedging | 0.001 | 100.0 |
| Doubao-2.1-lite | Macro | 0.001 | 100.0 |
| Doubao-2.1-lite | American | 0.0001 | 100.0 |
| Doubao-2.1-lite | European | 0.0001 | 100.0 |
| Doubao-2.1-lite | Hedging | 0.0001 | 100.0 |
| Doubao-2.1-lite | Macro | 0.0001 | 100.0 |
| Doubao-2.1-lite | American | arg 1e-6 | 100.0 |
| Doubao-2.1-lite | European | arg 1e-6 | 100.0 |
| Doubao-2.1-lite | Hedging | arg 1e-6 | 99.46 |
| Doubao-2.1-lite | Macro | arg 1e-6 | 66.67 |


## 3. Call behaviour fingerprint

| Model | Category | Runs | Runs_with_malformed_call_pct | Mean_tool_calls_per_run | Tool_seq_variants | Latency_std_s |
|---|---|---|---|---|---|---|
| DeepSeek-V3 | American | 150 | 0.0 | 1.0 | 1 | 0.13 |
| DeepSeek-V3 | European | 600 | 0.0 | 1.0 | 1 | 0.57 |
| DeepSeek-V3 | Hedging | 500 | 0.0 | 1.0 | 5 | 1.01 |
| DeepSeek-V3 | Macro | 150 | 0.0 | 2.0 | 1 | 0.36 |
| Doubao-2.1-lite | American | 150 | 0.0 | 1.0 | 1 | 21.5 |
| Doubao-2.1-lite | European | 600 | 0.0 | 1.0 | 1 | 1.5 |
| Doubao-2.1-lite | Hedging | 500 | 1.0 | 1.01 | 8 | 7.11 |
| Doubao-2.1-lite | Macro | 150 | 0.67 | 2.01 | 2 | 7.15 |


Interpretation guidance: separation appears where the two models differ on any table above by a margin larger than run-to-run noise.
