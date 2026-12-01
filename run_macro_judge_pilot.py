import argparse
import getpass
import json
import os
import re
from pathlib import Path

import requests
import pandas as pd

from scoring import _check_tool_macro

R1_PATH = "macro_rubric_eval_ready_R1_round3.xlsx"
R2_PATH = "macro_rubric_eval_ready_R2_round3.xlsx"
ADJUDICATION_PATH = "macro_rubric_v3_adjudication.csv"
TASKS_PATH = "data/frozen/tasks_full.json"
OUTPUT_PATH = "macro_judge_pilot_results.csv"
SUMMARY_PATH = "macro_judge_pilot_summary.csv"

JUDGE_MODEL = "glm-5-2-260617"
JUDGE_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"

MODEL_DIRS = {
    "DeepSeek-V3": "deepseek",
    "Doubao-2.1-lite": "doubao",
    "Qwen3-1.7B": "qwen",
    "Llama-3.2-3B": "llama",
}

DIMENSION_COLUMNS = {
    "economic_reasoning": "EconomicReasoning",
    "tool_invocation": "ToolInvocation",
    "risk_communication": "RiskCommunication",
}

RUBRIC = """
Score each dimension from 0 to 3 using Macro Rubric v3.

Economic reasoning:
3 = complete mechanism, direction, and relevant limitation; 2 = mainly correct mechanism with a secondary omission; 1 = identifies the shock or relevant terms without a coherent mechanism; 0 = absent or materially contradictory.

Tool invocation:
3 = the relevant tool was called successfully for both old and new shock states, core parameters and units are correct, and the output is integrated into the final difference. Minor rounding or wording may be ignored.
2 = both shock states or the complete price-difference process is mostly correct, but one non-core integration or rounding issue remains. It must not be given 3 solely because the tool name is correct.
1 = the relevant tool is attempted but old/new coverage is incomplete, or a core parameter/unit is materially wrong, or tool output is not integrated into the final difference.
0 = no successful relevant tool call, completely wrong tool/path, malformed calls, or tool use disconnected from the final answer.

Calibration examples:
- 3: Two successful bs_price calls cover old and new rates/volatility, all core parameters match, and the response calculates the new-minus-old difference.
- 2: Both shock states are covered and mostly integrated correctly, but one minor expression or rounding detail is imperfect.
- 1: Only one shock state is successful, core unit conversion is wrong, or a tool result is not used to calculate the final difference.
- 0: All bs_price calls fail with malformed parameters, or unrelated tools replace the required pricing calls.

Risk communication:
3 = complete mark-to-market impact and relevant longer-term/hedging risks with qualified advice; 2 = correct main impact and advice with minor omission; 1 = vague or generic risk direction/advice; 0 = absent, contradictory or misleading.

Do not score final numerical correctness or mechanical tool selection in these three dimensions.
Output only the three integer scores. Do not provide reasoning before or after the JSON object.
"""


def read_human_labels():
    r1 = pd.read_excel(R1_PATH, sheet_name=0)
    r2 = pd.read_excel(R2_PATH, sheet_name=0)

    adjudication = pd.read_csv(ADJUDICATION_PATH)
    adj_lookup = {}
    for _, row in adjudication.iterrows():
        adj_lookup[(str(row["Dimension"]), str(row["Model"]), str(row["Task_ID"]))] = int(row["Adjudicated_Score"])

    labels = []
    r2_scores = r2.set_index(["Model", "Task_ID"])

    for _, r1_row in r1.iterrows():
        model = r1_row["Model"]
        task_id = r1_row["Task_ID"]
        r2_row = r2_scores.loc[(model, task_id)]

        human = {}
        for dimension, column_name in DIMENSION_COLUMNS.items():
            r1_score = int(r1_row[f"R1_{column_name} (0-3)"])
            r2_score = int(r2_row[f"R2_{column_name} (0-3)"])

            if r1_score == r2_score:
                human[dimension] = r1_score
            else:
                human[dimension] = adj_lookup[(dimension, model, task_id)]

        labels.append((model, task_id, human))

    return labels


def read_case(model, task_id):
    model_dir = MODEL_DIRS[model]
    path = Path("eval_results") / model_dir / f"{task_id}_run0.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def format_tool_interaction(data):
    calls = []
    for turn in data.get("turns", []):
        for call in turn.get("tool_calls", []):
            calls.append({
                "name": call.get("name"),
                "arguments": call.get("arguments", {}),
                "result": call.get("result"),
            })
    return json.dumps(calls, ensure_ascii=False, indent=2)


def parse_judge_json(text):
    text = text.strip()

    text = re.sub(r"^```(?:json)?", "", text, flags=re.I).strip()
    text = re.sub(r"```$", "", text).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    fields = {}
    for key in ("economic_reasoning", "tool_invocation", "risk_communication"):
        match = re.search(rf'"{key}"\s*:\s*([0-3])\b', text)
        if match:
            fields[key] = int(match.group(1))

    if len(fields) == 3:
        return fields

    raise ValueError(f"Could not parse all 3 Judge scores from response: {text[:500]}")


def call_judge(api_key, temperature, prompt):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": JUDGE_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a strict financial rubric judge. Output valid JSON only.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": temperature,
        "max_tokens": 200,
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
    }

    response = requests.post(
        JUDGE_BASE_URL,
        headers=headers,
        json=payload,
        timeout=600,
    )

    if not response.ok:
        raise RuntimeError(
            f"Judge API returned HTTP {response.status_code}: {response.text[:1000]}"
        )

    data = response.json()

    choices = data.get("choices", [])
    if choices:
        message = choices[0].get("message", {})
        if message.get("content"):
            return message["content"]

    raise RuntimeError(f"Judge response did not contain text: {json.dumps(data)[:1000]}")


def final_answer_correct(data, tolerance=0.01):
    try:
        parsed = float(data.get("parsed_answer"))
        ground_truth = float(data.get("ground_truth"))
    except (TypeError, ValueError):
        return False

    if abs(parsed - ground_truth) > tolerance:
        return False

    if abs(ground_truth) > 1e-12 and (parsed >= 0) != (ground_truth >= 0):
        return False

    return True


def main():
    global JUDGE_MODEL, JUDGE_BASE_URL

    parser = argparse.ArgumentParser(description="Run a 20-case Macro LLM Judge pilot")
    parser.add_argument("--model", default=JUDGE_MODEL, help="Cloud Judge model name")
    parser.add_argument("--base-url", default=JUDGE_BASE_URL, help="Cloud Judge Responses API URL")
    parser.add_argument("--api-key-env", default="JUDGE_API_KEY", help="Environment variable containing the Judge API key")
    parser.add_argument("--api-key", default=None, help="API key; prefer --api-key-env or the secure prompt")
    parser.add_argument("--temperature", type=float, default=1.0,
                        help="Temperature for the Judge model")
    parser.add_argument("--rerun", action="store_true", help="Ignore existing results and rerun all 20 pilot cases")
    parser.add_argument("--output-prefix", default="macro_judge_pilot_calibrated", help="Prefix for calibrated results and summary")
    args = parser.parse_args()

    JUDGE_MODEL = args.model
    JUDGE_BASE_URL = args.base_url

    api_key = args.api_key or os.environ.get(args.api_key_env)
    if not api_key:
        api_key = getpass.getpass("Enter the Judge API key (input is hidden): ")
    if not api_key:
        parser.error("A Judge API key is required")

    human_labels = read_human_labels()

    output_path = f"{args.output_prefix}_results.csv"
    summary_path = f"{args.output_prefix}_summary.csv"

    existing = {}
    if not args.rerun and Path(output_path).exists():
        for row in pd.read_csv(output_path).to_dict("records"):
            existing[(row["Model"], row["Task_ID"])] = row

    records = []
    print(f"Starting Judge pilot: {len(human_labels)} cases", flush=True)
    for case_index, (model, task_id, human) in enumerate(human_labels, start=1):
        if (model, task_id) in existing:
            print(f"[{case_index}/{len(human_labels)}] {model}/{task_id}: resumed", flush=True)
            records.append(existing[(model, task_id)])
            continue

        print(f"[{case_index}/{len(human_labels)}] {model}/{task_id}: calling Judge", flush=True)
        data = read_case(model, task_id)

        with open(TASKS_PATH, "r", encoding="utf-8") as f:
            task = next(
                (task for task in json.load(f) if task["task_id"] == task_id),
                {},
            )
        tool_name_correct, argument_correct = _check_tool_macro(
            data,
            task.get("ground_truth_args", {}),
        )
        answer_correct = final_answer_correct(data)

        user_prompt = f"""
{RUBRIC}

Return exactly one valid JSON object with this schema:
{{"economic_reasoning": integer, "tool_invocation": integer, "risk_communication": integer}}

Do not include Markdown, comments, or text outside the JSON object.

Task ID: {task_id}
Task prompt:
{data.get("task_prompt", "")}

Model final answer:
{data.get("final_answer", "")}

Tool interaction:
{format_tool_interaction(data)}

Mechanical evidence:
- Tool name attempted/correct: {tool_name_correct}
- Shock-state arguments correct: {argument_correct}
- Final numeric answer correct within 0.01 and with correct direction: {answer_correct}

Use the tool interaction and mechanical evidence together. Do not give Tool invocation 3 if old/new shock states or final difference are incomplete.

Ground truth numeric answer: {data.get("ground_truth")}
"""

        try:
            judge_text = call_judge(api_key, args.temperature, user_prompt)
        except requests.exceptions.ReadTimeout:
            print(f"[{case_index}/{len(human_labels)}] {model}/{task_id}: timeout, retrying once", flush=True)
            judge_text = call_judge(api_key, args.temperature, user_prompt)
        judge = parse_judge_json(judge_text)

        record = {"Model": model, "Task_ID": task_id}
        for dimension in DIMENSION_COLUMNS:
            judge_score = int(judge[dimension])
            human_score = int(human[dimension])
            record[f"Human_{dimension}"] = human_score
            record[f"Judge_{dimension}"] = judge_score
            record[f"{dimension}_difference"] = abs(judge_score - human_score)
            record[f"{dimension}_exact"] = int(judge_score == human_score)

        record["Judge_Raw_Response"] = judge_text
        records.append(record)

        completed = pd.DataFrame(records)
        completed.to_csv(output_path, index=False, encoding="utf-8-sig")

        print(f"[{case_index}/{len(human_labels)}] {model}/{task_id}: scored and saved", flush=True)

    results = pd.DataFrame(records)
    results.to_csv(output_path, index=False, encoding="utf-8-sig")

    summary_rows = []
    for dimension in DIMENSION_COLUMNS:
        exact = results[f"{dimension}_exact"]
        differences = results[f"{dimension}_difference"]

        try:
            from sklearn.metrics import cohen_kappa_score
            human = results[f"Human_{dimension}"].tolist()
            judge = results[f"Judge_{dimension}"].tolist()
            kappa = cohen_kappa_score(human, judge, weights="linear")
        except Exception:
            kappa = None

        summary_rows.append({
            "Dimension": dimension,
            "N_Cases": len(results),
            "Exact_Agreement_N": int(exact.sum()),
            "Exact_Agreement_Pct": round(100 * exact.mean(), 2),
            "Mean_Absolute_Difference": round(differences.mean(), 3),
            "Linear_Weighted_Cohen_Kappa": None if kappa is None else round(kappa, 3),
        })

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    print(f"Judge temperature: {args.temperature}")
    print("Judge max output tokens: 3000")
    print(f"Judge model: {JUDGE_MODEL}")
    print(f"Judge base URL: {JUDGE_BASE_URL}")
    print(summary.to_string(index=False))
    print(f"Saved: {output_path}")
    print(f"Saved: {summary_path}")


if __name__ == "__main__":
    main()
