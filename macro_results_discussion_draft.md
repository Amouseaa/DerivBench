# Macro Results and Discussion Draft

## Results

### 1. Overall model performance

Macro tasks were evaluated using both mechanical correctness measures and three GLM qualitative rubric dimensions. Across 477 successful runs with complete Judge scores, DeepSeek and Doubao achieved nearly perfect mechanical and qualitative performance, while Qwen and especially Llama showed substantially lower effectiveness.

| Model | Scored runs | Economic reasoning | Tool invocation | Risk communication | Argument accuracy | Final-answer accuracy |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek-V3 | 150 | 2.947 | 2.973 | 2.993 | 98.67% | 98.67% |
| Doubao-2.1-lite | 150 | 2.873 | 2.987 | 2.933 | 100.00% | 100.00% |
| Qwen3-1.7B | 87 | 1.287 | 1.966 | 1.184 | 67.82% | 52.87% |
| Llama-3.2-3B | 90 | 0.278 | 0.022 | 0.356 | 0.00% | 0.00% |

DeepSeek and Doubao achieved median qualitative scores of 3.0 in every dimension. Doubao had argument and final-answer accuracy of 100%. DeepSeek had 98.67% accuracy on both mechanical dimensions.

Qwen's median economic and risk scores were 1.0, while its tool-invocation median was 3.0. Its argument and final-answer correctness were 67.82% and 52.87%, respectively. This difference indicates that the model can sometimes invoke a tool, but may still fail to select the correct old/new shock parameters or integrate the final price difference.

Llama scored near zero on every GLM qualitative dimension and achieved 0% argument and final-answer correctness. Its high mechanical and Judge failures were concentrated in malformed tool arguments, incorrect parameters and missing or incorrect final price differences.

### 2. Performance by shock type and difficulty

The full summary should report rate and volatility shock tasks separately and divide them into explicit and semi-explicit prompts.

DeepSeek and Doubao remained above 2.8 for every qualitative dimension across rate/volatility and explicit/semi-explicit combinations. Their weakest observed category is Doubao semi-explicit volatility: mean economic reasoning and risk communication both equal 2.92, while tool invocation remains 3.0.

Qwen showed lower and more variable performance. In semi-explicit rate tasks, mean argument and final-answer correctness were 21.74% and 17.39%, respectively. In explicit volatility tasks, its qualitative mean was lower than DeepSeek and Doubao but remained above the Llama level.

Llama remained close to zero across all four difficulty/subcategory combinations. The largest single consistent result is that no Llama task group achieved nonzero argument or final-answer correctness.

### 3. Run coverage

DeepSeek and Doubao had all 150 expected Macro runs with complete Judge scores. Llama had all 90 expected runs scored. Qwen had 87 scored runs and three missing/failure runs:

- `mac_0021`, run 1
- `mac_0025`, run 2
- `mac_0030`, run 1

The missing Qwen runs should be reported separately rather than assigned zero Judge scores.

### 4. Judge-versus-mechanical comparison

The full-run comparison found strong agreement between GLM qualitative Tool invocation scores and mechanical overall correctness for DeepSeek and Doubao:

- DeepSeek: 98.67% overall mechanical correctness; mean Judge tool invocation 2.973.
- Doubao: 100.00% overall mechanical correctness; mean Judge tool invocation 2.987.
- Qwen: 52.87% final-answer correctness and 67.82% argument correctness; mean Judge tool invocation 1.966.
- Llama: 0.00% mechanical correctness; mean Judge tool invocation 0.022.

The qualitative and mechanical results therefore separate models consistently. However, the calibrated 20-case judge pilot reached only 60% exact agreement for Tool invocation, so full-run GLM Tool invocation scores should be interpreted as auxiliary labels rather than a replacement for mechanical verification.

## Discussion

### Hosted-model performance

DeepSeek and Doubao showed almost identical Macro numerical and qualitative performance. The apparent difference was small: Doubao obtained slightly lower economic and risk means, while DeepSeek had slightly lower argument and final-answer averages in some semi-explicit rate cases. These differences should not be presented as evidence of a major capability gap without statistical testing.

The more important hosted-model finding is that both models produced complete old/new state tool calls and integrated correct price differences for nearly all Macro tasks. This suggests that, under the tested Kimi/Doubao-style Macro prompts, hosted models are currently much more reliable than the local lightweight models in parameter extraction and result integration.

### Local-model performance

Qwen was able to select the correct tool in many cases, but its argument and final-answer accuracy declined substantially in semi-explicit rate and volatility tasks. This pattern should be described as incomplete shock-state parameter extraction or result integration, not as a general inability to understand finance.

Llama's failure pattern was more severe. It frequently passed string zero values or incomplete values to `bs_price`, received tool errors, mixed old and new parameters, or produced an absolute price instead of a price difference. The lack of argument and final-answer correctness is supported by the existing interaction logs rather than inferred solely from aggregate MAPE.

### Qualitative versus quantitative performance

The GLM Judge scores show that quantitative failures do not always eliminate economic reasoning or risk communication. For example, several DeepSeek runs with argument failures still received strong economic reasoning and risk scores, because the macroeconomic narrative remained coherent even though the calculation was wrong.

Conversely, Llama often received low Tool invocation and low Economic/Risk scores at the same time. This indicates simultaneous failure at computation and qualitative integration, rather than one isolated numerical mistake.

### Judge limitations

The calibrated GLM Judge pilot achieved 90% exact agreement for economic reasoning, 60% for tool invocation and 80% for risk communication. Tool invocation was therefore not sufficiently reliable for final independent labels. Full-run economic reasoning and risk communication may be reported as GLM-assisted qualitative results, while Tool invocation should be anchored to the mechanical `tool_name_correct`, `argument_correct`, and final-answer checks.

## Limitations

1. The 20-case GLM judge pilot is not a full human validation of all 480 Macro runs.
2. Tool invocation pilot agreement remains below the proposed 70% exact-agreement threshold.
3. Missing Qwen runs are reported rather than assigned zero scores.
4. The model comparison combines model size, model family, quantization, API/local deployment and runtime configuration; these factors should not be isolated from the hardware and deployment context.
5. The GLM Judge prompt, model version and temperature are experimental and should be explicitly reported.

## Report-ready interpretation

A defensible summary is:

> In the Macro suite, DeepSeek and Doubao showed near-perfect mechanical and qualitative performance, with argument and final-answer correctness above 98% and mean qualitative scores above 2.8 for all dimensions. Qwen retained partial tool-use capability but showed substantially lower parameter extraction and final-answer accuracy, particularly in semi-explicit tasks. Llama showed near-zero mechanical and qualitative performance across rate and volatility shocks. GLM qualitative Judge scores are useful as an auxiliary description of economic reasoning and risk communication, but Tool invocation should remain anchored to the independently measured tool and argument correctness until human validation improves.
