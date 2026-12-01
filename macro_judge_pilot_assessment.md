# Macro LLM Judge Pilot Assessment

## Judge setup

- Judge model: `glm-5-2-260617`
- API endpoint: `https://ark.cn-beijing.volces.com/api/v3/chat/completions`
- Pilot cases: 20
- Temperature: 1.0
- Max output tokens: 200
- JSON format: `response_format.type = json_object`
- Human reference: third-round blind ratings with adjudicated labels for disagreements

## Results

| Dimension | Exact agreement | Mean absolute difference | Linear weighted Cohen's kappa |
|---|---:|---:|---:|
| Economic reasoning | 80.0% | 0.25 | 0.816 |
| Tool invocation | 55.0% | 0.50 | 0.609 |
| Risk communication | 80.0% | 0.20 | 0.855 |

The complete case-level comparison is in `macro_judge_pilot_results.csv`. The 17 discrepancies are in `macro_judge_pilot_disagreements.csv`.

## Decision

### Usable with caution

- Economic reasoning: 80% exact agreement and weighted kappa 0.816.
- Risk communication: 80% exact agreement and weighted kappa 0.855.

These dimensions show strong agreement in this pilot and may be used for auxiliary full-corpus qualitative scoring, but all scores should remain validated against human adjudication.

### Not yet usable without validation

- Tool invocation: 55% exact agreement and weighted kappa 0.609.

The GLM Judge systematically over-scored several Doubao and Qwen cases and under-scored several Llama cases. Nine disagreements remain. Tool invocation should not replace the human rubric or the existing mechanical tool scores until an improved pilot passes the agreement threshold.

## Pilot threshold interpretation

At the proposed pilot threshold of at least 70% exact agreement and 0.60 weighted kappa:

- Economic reasoning passes.
- Risk communication passes.
- Tool invocation passes the kappa threshold barely but fails the 70% exact-agreement threshold and still contains systematic bias patterns.

## Calibrated pilot result

A calibrated rerun was performed with explicit mechanical Tool invocation evidence, stricter 0-3 descriptors, and independent output files.

| Dimension | Original exact agreement | Calibrated exact agreement | Original kappa | Calibrated kappa |
|---|---:|---:|---:|---:|
| Economic reasoning | 80.0% | 90.0% | 0.816 | 0.926 |
| Tool invocation | 55.0% | 60.0% | 0.609 | 0.689 |
| Risk communication | 80.0% | 80.0% | 0.855 | 0.819 |

The calibrated rerun improved Economic reasoning and Tool invocation agreement, but Tool invocation remains below the 70% exact-agreement threshold. It therefore still cannot replace human Tool invocation labels.

## Full-scope recommendation

Do not use the current GLM Judge as the sole source of final Macro qualitative labels.

A pragmatic full-scoring workflow is:

1. Use calibrated GLM labels for Economic reasoning and Risk communication as auxiliary full-corpus labels.
2. Do not use GLM Tool invocation labels as final labels until exact agreement reaches at least 70% in a pilot.
3. Keep mechanical Macro labels for Tool selection, Argument correctness, and Final-answer correctness.
4. For full runs, retain GLM raw responses and calibrated scores as an audit trail.
5. Human-review a stratified sample of full-run Tool invocation outputs and all remaining high-disagreement categories.

The calibrated pilot supports limited full-corpus use of two qualitative dimensions, but it does not support claiming that all three dimensions are reliably judged by GLM.
