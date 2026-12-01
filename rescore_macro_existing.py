import glob
import json

import pandas as pd

from scoring import _check_tool_macro


MODELS = {
    "deepseek": "DeepSeek-V3",
    "doubao": "Doubao-2.1-lite",
    "qwen": "Qwen3-1.7B",
    "llama": "Llama-3.2-3B",
}

TASKS_PATH = "data/frozen/tasks_full.json"
OUTPUT_DETAIL = "macro_rescore_existing_runs.csv"
OUTPUT_SUMMARY = "macro_rescore_existing_summary.csv"
FINAL_TOLERANCE = 0.01


def final_answer_correct(data):
    parsed = data.get("parsed_answer")
    ground_truth = data.get("ground_truth")

    if parsed is None or ground_truth is None:
        return False

    try:
        parsed = float(parsed)
        ground_truth = float(ground_truth)
    except (TypeError, ValueError):
        return False

    if abs(parsed - ground_truth) > FINAL_TOLERANCE:
        return False

    if abs(ground_truth) > 1e-12:
        if (parsed >= 0) != (ground_truth >= 0):
            return False

    return True


def main():
    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        tasks = {task["task_id"]: task for task in json.load(f)}

    records = []
    for model_key, model_name in MODELS.items():
        model_dir = f"eval_results/{model_key}"
        for path in sorted(glob.glob(f"{model_dir}/mac_*_run*.json")):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            task_id = data.get("task_id")
            task = tasks.get(task_id, {})
            ground_truth_args = task.get("ground_truth_args", {})
            tool_name_correct, argument_correct = _check_tool_macro(
                data,
                ground_truth_args,
            )
            answer_correct = final_answer_correct(data)

            records.append({
                "Model": model_name,
                "Task_ID": task_id,
                "Difficulty": task.get("difficulty", "unknown"),
                "Subcategory": task.get("subcategory", "unknown"),
                "Run_Index": data.get("run_index", 0),
                "Success": bool(data.get("success", False)),
                "Tool_Name_Correct": int(tool_name_correct),
                "Argument_Correctness": int(argument_correct),
                "Final_Answer_Correct": int(answer_correct),
                "Overall_Tool_Accuracy": int(
                    tool_name_correct and argument_correct and answer_correct
                ),
                "Parsed_Answer": data.get("parsed_answer"),
                "Ground_Truth": data.get("ground_truth"),
                "MAPE_Percent": data.get("mape_percent"),
                "Elapsed_Seconds": data.get("elapsed_seconds"),
                "Judge_Reasoning": data.get("judge_reasoning"),
                "Judge_ToolInvocation": data.get("judge_calculation"),
                "Judge_RiskCommunication": data.get("judge_communication"),
            })

    detail = pd.DataFrame(records)
    if detail.empty:
        raise RuntimeError("No Macro JSON logs found")

    detail.to_csv(OUTPUT_DETAIL, index=False, encoding="utf-8-sig")

    summary = detail.groupby(["Model", "Subcategory", "Difficulty"], as_index=False).agg(
        Expected_Runs=("Task_ID", "count"),
        Valid_Runs=("Success", "sum"),
        Tool_Name_Correct_Rate=("Tool_Name_Correct", "mean"),
        Argument_Correct_Rate=("Argument_Correctness", "mean"),
        Final_Answer_Correct_Rate=("Final_Answer_Correct", "mean"),
        Overall_Tool_Accuracy=("Overall_Tool_Accuracy", "mean"),
        Mean_MAPE=("MAPE_Percent", "mean"),
        Median_MAPE=("MAPE_Percent", "median"),
        Mean_Latency=("Elapsed_Seconds", "mean"),
    )

    for column in [
        "Tool_Name_Correct_Rate",
        "Argument_Correct_Rate",
        "Final_Answer_Correct_Rate",
        "Overall_Tool_Accuracy",
    ]:
        summary[column] = (100 * summary[column]).round(2)

    summary.to_csv(OUTPUT_SUMMARY, index=False, encoding="utf-8-sig")

    print(detail.to_string(index=False, max_rows=20))
    print("\nSaved:", OUTPUT_DETAIL)
    print("Saved:", OUTPUT_SUMMARY)


if __name__ == "__main__":
    main()
