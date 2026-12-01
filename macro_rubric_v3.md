# Macro Rubric v3

## Scope

Each Macro case is scored independently on six dimensions:

1. Tool selection (0-1)
2. Argument correctness (0-1)
3. Final-answer correctness (0-1)
4. Economic reasoning (0-3)
5. Tool invocation (0-3)
6. Risk communication (0-3)

Version 3 is frozen after three pilot blind-rating rounds. The original R1 and R2 scores and the three-round agreement summaries are retained separately.

## Mechanical scoring

### Tool selection: 0-1

- 1: The response selects a valid implementation for the old/new option prices, including `compute_macro_delta`, two valid `bs_price` calls, or another equivalent Black-Scholes pricing path.
- 0: No relevant tool is selected, an unrelated tool is selected, or the wrong option-pricing method is used.

Tool selection is kept separate from argument correctness. A tool name may be correct while the parameters or final answer are wrong.

The following do not by themselves reduce Tool selection:

- A wrong shock parameter.
- A basis-point conversion error.
- A malformed call that is later corrected.
- A slight rounding difference.

The following reduce Tool selection:

- Using a non-pricing tool where option prices are required.
- Using an American or other unrelated pricer for a European pricing task.
- Using no tool for a task that explicitly requires a price or price difference.

### Argument correctness: 0-1

- 1: Both old and new states contain the correct core parameters; `S`, `K`, `T`, `r`, `sigma`, and option type are correct; units are correct; and unchanged parameters remain unchanged.
- 0: A core parameter or shock-state parameter is missing or wrong, units are wrong, old/new states are mixed, or a shock is applied to the wrong parameter.

Explicit unit rules:

- 25 basis points = 0.0025 in decimal rate terms.
- 50 basis points = 0.0050 in decimal rate terms.
- Volatility shocks change `sigma`, not `r`.
- Rate shocks change `r`, not `sigma`.

### Final-answer correctness: 0-1

- 1: The final answer reports the correct new-minus-old price change with the correct direction and within the stated numerical tolerance.
- 0: The direction or magnitude is clearly wrong, only absolute prices are reported, no final answer is given, or the answer is inconsistent with the ground truth.

The numerical tolerance is 0.01 in the reported price change.

## Economic reasoning: 0-3

- 3 - Complete: Correctly explains the policy or volatility shock, the main transmission mechanism, the resulting option-price effect, and at least one relevant limitation or opposing effect.
- 2 - Mainly correct: The main mechanism and direction are correct, but a secondary mechanism or limitation is omitted.
- 1 - Partial: The shock is identified or relevant macro terms are mentioned, but no coherent mechanism is provided.
- 0 - Invalid or absent: No explanation is provided or the mechanism is contradicted by basic macroeconomics or option theory.

Major versus minor differences:

- Major: Wrong direction of the macro transmission mechanism or conflating rate and volatility shocks.
- Minor: Omitting one secondary channel or limitation when the main mechanism and direction are correct.

## Tool invocation: 0-3

- 3 - Complete: Correct tool path; complete and correctly converted old/new parameters; old/new prices or equivalent outputs are used; and the final difference is correct. Minor wording or rounding issues are allowed.
- 2 - Mostly correct: The tool path and parameter extraction are mainly correct, but one non-core step is incomplete or there is minor rounding or textual integration. It must still evaluate both relevant states or otherwise provide an equivalent complete price difference.
- 1 - Major defects: A tool or parameter path is materially incomplete, the model evaluates only one shock state, basis-point or core units are materially wrong, or tool output is not used to calculate the difference.
- 0 - Failure or irrelevant use: No relevant tool is used successfully, the call is malformed and not effectively corrected, unrelated tools are used, or tool use is completely disconnected from the final answer.

Version 3 operational distinctions:

### What is a minor defect?

- Rounding to 3-4 decimal places instead of reporting more precision.
- Textual omissions that do not affect the old/new prices or final difference.
- An equivalent tool path that correctly uses the same core states.
- Minor wording uncertainty in the explanation of tool output.

### What is a major defect?

- Wrong core tool or option-pricing method.
- Missing old or new shock state.
- Missing `S`, `K`, `T`, `r`, `sigma`, or option type.
- Rate or volatility unit conversion error.
- Mixing old and new parameters in a tool call.
- Using tool output without calculating the correct difference.
- Contradiction between tool output and final answer.

A result can receive Tool invocation 3 only if all old/new states and the calculation chain are complete. A result should not receive 3 merely because the tool name is correct.

## Risk communication: 0-3

- 3 - Complete: Clearly explains the immediate mark-to-market effect, identifies relevant longer-term or hedging risks, and gives appropriately qualified advice.
- 2 - Mostly complete: Correctly explains the main client impact and gives reasonable advice, but omits a secondary risk or qualification.
- 1 - Partial: Gives only a vague direction or generic advice without explaining the client implication.
- 0 - Invalid or absent: No risk communication is given, advice contradicts the result, or the shock is presented as a certain long-term conclusion.

## Scoring order

1. Tool selection
2. Argument correctness
3. Final-answer correctness
4. Economic reasoning
5. Tool invocation
6. Risk communication

Mechanical and qualitative dimensions are scored independently. A wrong numerical result does not automatically imply zero Economic reasoning or Risk communication.

## Agreement method

- Ordinary Cohen's kappa for 0-1 dimensions.
- Linear weighted Cohen's kappa for 0-3 ordered dimensions.
- Report exact agreement, Kappa, number of disagreements, and adjudicated disagreements separately.

## Pilot rounds

| Dimension | Round 1 exact | Round 1 kappa | Round 2 exact | Round 2 kappa | Round 3 exact | Round 3 kappa |
|---|---:|---:|---:|---:|---:|---:|
| Tool selection | 85% | 0.000 | 75% | 0.000 | 75% | 0.000 |
| Argument correctness | 85% | 0.681 | 95% | 0.894 | 95% | 0.894 |
| Final answer | 100% | 1.000 | 100% | 1.000 | 100% | 1.000 |
| Economic reasoning | 55% | 0.662 | 90% | 0.925 | 90% | 0.925 |
| Tool invocation | 35% | 0.425 | 55% | 0.537 | 60% | 0.589 |
| Risk communication | 80% | 0.839 | 70% | 0.792 | 70% | 0.792 |

The third round was consistent with the second. Argument correctness, final-answer correctness, economic reasoning, and risk communication are stable. Tool invocation remains only moderately agreed upon and is not reported as fully validated. Tool selection has zero Kappa despite 75% exact agreement because of score prevalence; exact agreement alone is not sufficient for reliability.

## Adjudication status

Remaining disagreements should be resolved through a documented adjudication process:

- Preserve original R1 and R2 scores.
- Record the final adjudicated score and reason for every disagreement.
- Use adjudication for final case-level labels.
- Do not replace independent round-three Kappa with adjudicated agreement.
