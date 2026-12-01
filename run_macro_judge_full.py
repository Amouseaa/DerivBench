import argparse
import getpass
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests

from scoring import _check_tool_macro


JUDGE_MODEL = "glm-5-2-260617"
JUDGE_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"

TASKS_PATH = "data/frozen/tasks_full.json"
DETAIL_OUTPUT = "macro_judge_full_results.csv"
SUMMARY_OUTPUT = "macro_judge_full_summary.csv"

MODELS = {
    "deepseek": "DeepSeek-V3",
    "doubao": "Doubao-2.1-lite",
    "qwen": "Qwen3-1.7B",
    "llama": "Llama-3.2-3B",
}

RUBRIC = """
Score Macro model output with Macro Rubric v3.

Economic reasoning: 0-3
Tool invocation: 0-3
Risk communication: 0-3

Tool invocation must use the provided mechanical evidence and tool interaction.
A score of 3 requires successful old and new shock-state tool calls with complete parameters and correct integration.
A score of 2 allows one minor rounding or textual integration issue while the overall tool process is correct.
A score of 1 indicates a missing shock state, major unit/parameter error, or failure to integrate tool output.
A score of 0 indicates irrelevant, completely wrong, or malformed tool use.

Output exactly one valid JSON object:
{"economic_reasoning": integer, "tool_invocation": integer, "risk_communication": integer}
"""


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

    raise ValueError(f"Could not parse all 3 Judge scores: {text[:500]}")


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


def final_answer_correct(data, tolerance=0.01):
    try:
        parsed = float(data.get("parsed_answer"))
        ground_truth = float(data.get("ground_truth"))
    except (TypeError, ValueError):
        return False

    if abs(parsed - ground_truth) > tolerance:
        return False

    if abs(ground_truth) > 1e-12:
        if (parsed >= 0) != (ground_truth >= 0):
            return False

    return True


def call_judge(api_key, temperature, prompt, timeout):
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
        timeout=timeout,
    )
    if not response.ok:
        raise RuntimeError(
            f"Judge API returned HTTP {response.status_code}: {response.text[:1000]}"
        )

    data = response.json()
    choices = data.get("choices", [])
    if choices:
        content = choices[0].get("message", {}).get("content")
        if content:
            return content

    raise RuntimeError(f"Judge response did not contain text: {json.dumps(data)[:1000]}")


def load_macro_records():
    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        tasks = {task["task_id"]: task for task in json.load(f)}

    records = []
    for model_key, model_name in MODELS.items():
        model_dir = Path("eval_results") / model_key
        if not model_dir.exists():
            continue

        for path in sorted(model_dir.glob("mac_*_run*.json")):
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            task_id = data.get("task_id")
            task = tasks.get(task_id, {})
            if task.get("category") != "macro":
                continue

            if not data.get("success") or not data.get("final_answer"):
                records.append({
                    "Model": model_name,
                    "Task_ID": task_id,
                    "Run_Index": data.get("run_index", 0),
                    "Difficulty": task.get("difficulty", "unknown"),
                    "Subcategory": task.get("subcategory", "unknown"),
                    "Skipped_Reason": "missing_answer_or_failure",
                })
                continue

            records.append({
                "Model": model_name,
                "Task_ID": task_id,
                "Run_Index": data.get("run_index", 0),
                "Difficulty": task.get("difficulty", "unknown"),
                "Subcategory": task.get("subcategory", "unknown"),
                "Task_Prompt": data.get("task_prompt") or task.get("prompt"),
                "Final_Answer": data.get("final_answer"),
                "Ground_Truth": data.get("ground_truth"),
                "Tool_Interaction": format_tool_interaction(data),
                "Ground_Truth_Args": task.get("ground_truth_args", {}),
                "Data": data,
            })

    return records


def main():
    global JUDGE_MODEL, JUDGE_BASE_URL

    parser = argparse.ArgumentParser(description="Run full Macro qualitative Judge scoring")
    parser.add_argument("--model", default=JUDGE_MODEL)
    parser.add_argument("--base-url", default=JUDGE_BASE_URL)
    parser.add_argument("--api-key-env", default="JUDGE_API_KEY")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--limit", type=int, default=None, help="Optional number of successful runs for smoke testing")
    parser.add_argument("--rerun", action="store_true", help="Ignore existing full-score records")
    parser.add_argument("--detail-output", default=DETAIL_OUTPUT)
    parser.add_argument("--summary-output", default=SUMMARY_OUTPUT)
    args = parser.parse_args()

    JUDGE_MODEL = args.model
    JUDGE_BASE_URL = args.base_url

    api_key = args.api_key or os.environ.get(args.api_key_env)
    if not api_key:
        api_key = getpass.getpass("Enter the Judge API key (input is hidden): ")
    if not api_key:
        parser.error("A Judge API key is required")

    records = load_macro_records()
    eligible = [record for record in records if "Data" in record]
    failed = [record for record in records if "Data" not in record]

    if args.limit:
        eligible = eligible[:args.limit]

    existing = {}
    if not args.rerun and Path(args.detail_output).exists():
        for row in pd.read_csv(args.detail_output).to_dict("records"):
            existing[(row["Model"], row["Task_ID"], row["Run_Index"])] = row

    scored = []
    print(f"Starting full Macro Judge: {len(eligible)} eligible runs", flush=True)

    for index, record in enumerate(eligible, start=1):
        key = (record["Model"], record["Task_ID"], record["Run_Index"])
        if key in existing:
            scored.append(existing[key])
            print(f"[{index}/{len(eligible)}] {record['Model']}/{record['Task_ID']} run{record['Run_Index']}: resumed", flush=True)
            continue

        data = record["Data"]
        tool_name_correct, argument_correct = _check_tool_macro(
            data,
            record["Ground_Truth_Args"],
        )
        answer_correct = final_answer_correct(data)

        user_prompt = f"""
{RUBRIC}

Task prompt:
{record['Task_Prompt']}

Model final answer:
{record['Final_Answer']}

Tool interaction:
{record['Tool_Interaction']}

Mechanical evidence:
- Tool name attempted/correct: {tool_name_correct}
- Shock-state arguments correct: {argument_correct}
- Final numeric answer correct within 0.01 and with correct direction: {answer_correct}

Ground truth numeric answer: {record['Ground_Truth']}

Do not include explanations or text outside the JSON object.
"""

        judge_text = None
        for retry in range(2):
            try:
                judge_text = call_judge(api_key, args.temperature, user_prompt, args.timeout)
                judge = parse_judge_json(judge_text)
                break
            except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError, ValueError) as exc:
                print(f"[{index}/{len(eligible)}] {record['Model']}/{record['Task_ID']} retry {retry + 1}: {type(exc).__name__}", flush=True)
                time.sleep(2)
        else:
            judge = {"economic_reasoning": None, "tool_invocation": None, "risk_communication": None}

        row = {
            "Model": record["Model"],
            "Task_ID": record["Task_ID"],
            "Run_Index": record["Run_Index"],
            "Difficulty": record["Difficulty"],
            "Subcategory": record["Subcategory"],
            "Tool_Name_Correct": int(tool_name_correct),
            "Argument_Correctness": int(argument_correct),
            "Final_Answer_Correct": int(answer_correct),
            "Judge_Economic_Reasoning": judge["economic_reasoning"],
            "Judge_Tool_Invocation": judge["tool_invocation"],
            "Judge_Risk_Communication": judge["risk_communication"],
            "Judge_Raw_Response": judge_text,
        }
        scored.append(row)

        pd.DataFrame(scored).to_csv(args.detail_output, index=False, encoding="utf-8-sig")
        print(f"[{index}/{len(eligible)}] {record['Model']}/{record['Task_ID']} run{record['Run_Index']}: saved", flush=True)

    detail = pd.DataFrame(scored)

    for record in failed:
        row = {
            "Model": record["Model"],
            "Task_ID": record["Task_ID"],
            "Run_Index": record["Run_Index"],
            "Difficulty": record["Difficulty"],
            "Subcategory": record["Subcategory"],
            "Skipped_Reason": record["Skipped_Reason"],
        }
        detail = pd.concat([detail, pd.DataFrame([row])], ignore_index=True)

    detail.to_csv(args.detail_output, index=False, encoding="utf-8-sig")

    scored_detail = detail[detail["Judge_Economic_Reasoning"].notna()].copy()
    if scored_detail.empty:
        raise RuntimeError("No valid full Judge scores were produced")

    summary = scored_detail.groupby(
        ["Model", "Difficulty", "Subcategory"],
        as_index=False,
    ).agg(
        N_Scored_Runs=("Task_ID", "count"),
        Mean_Economic_Reasoning=("Judge_Economic_Reasoning", "mean"),
        Median_Economic_Reasoning=("Judge_Economic_Reasoning", "median"),
        Mean_Tool_Invocation=("Judge_Tool_Invocation", "mean"),
        Median_Tool_Invocation=("Judge_Tool_Invocation", "median"),
        Mean_Risk_Communication=("Judge_Risk_Communication", "mean"),
        Median_Risk_Communication=("Judge_Risk_Communication", "median"),
        Tool_Name_Correct_Rate=("Tool_Name_Correct", "mean"),
        Argument_Correct_Rate=("Argument_Correctness", "mean"),
        Final_Answer_Correct_Rate=("Final_Answer_Correct", "mean"),
    )

    for column in [
        "Tool_Name_Correct_Rate",
        "Argument_Correct_Rate",
        "Final_Answer_Correct_Rate",
    ]:
        summary[column] = (100 * summary[column]).round(2)

    summary.to_csv(args.summary_output, index=False, encoding="utf-8-sig")

    print(f"Saved: {args.detail_output}")
    print(f"Saved: {args.summary_output}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
