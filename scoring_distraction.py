# scoring_hard.py
"""
Aggregate results from the HARD distractor sub-suite.
"""
import glob
import json
import os

import numpy as np
import pandas as pd

from scoring import MODEL_DISPLAY_NAMES, _check_tool_non_macro

BASE_OUT = "eval_results/hosted_model_performance_with_distraction"
TASKS_PATH = "data/frozen/tasks_distractor.json"
K_VALUE = 5


def calculate_score(model_dir, model_name, task_dict):
    records = []
    for path in glob.glob(os.path.join(model_dir, "*.json")):
        with open(path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue
        if "task_id" not in data:
            continue
        task_id = data.get("task_id")
        original = task_dict.get(task_id, {})
        gt_args = original.get("ground_truth_args", {})
        expected_tool = data.get("expected_tool")

        tnc, ac = _check_tool_non_macro(data, expected_tool, gt_args)
        final_tc = tnc and ac

        records.append({
            "task_id": task_id,
            "category": data.get("category"),
            "distractor_type": original.get("distractor_type"),
            "mape_percent": data.get("mape_percent"),
            "parsed_answer": data.get("parsed_answer"),
            "ground_truth": data.get("ground_truth"),
            "tool_correct": final_tc,
            "elapsed_seconds": data.get("elapsed_seconds"),
            "run_index": data.get("run_index", 0),
        })

    if not records:
        return None
    df = pd.DataFrame(records)
    df = df[df["run_index"] < K_VALUE]
    df = df.drop_duplicates(subset=["task_id", "run_index"], keep="last")
    df["mae"] = df.apply(
        lambda x: abs(x["parsed_answer"] - x["ground_truth"])
        if pd.notna(x["parsed_answer"]) and pd.notna(x["ground_truth"]) else np.nan,
        axis=1,
    )
    df["valid_mape"] = df["mape_percent"].apply(
        lambda x: x if (pd.notna(x) and x <= 100) else np.nan
    )
    return df


def _agg(df, model_name, group_cols, key_values):
    rows = []
    for key in key_values:
        if isinstance(key, tuple):
            sub = df.copy()
            for c, v in zip(group_cols, key):
                sub = sub[sub[c] == v]
        else:
            sub = df[df[group_cols[0]] == key]
        if sub.empty:
            continue
        valid = sub.dropna(subset=["valid_mape"])
        n_tasks = sub["task_id"].nunique()
        row = {"Model": MODEL_DISPLAY_NAMES.get(model_name, model_name)}
        if isinstance(key, tuple):
            for c, v in zip(group_cols, key):
                row[c.capitalize()] = str(v).capitalize() if isinstance(v, str) else v
        else:
            row[group_cols[0].capitalize()] = str(key).capitalize() if isinstance(key, str) else key
        row.update({
            "N Tasks": n_tasks,
            "Valid Runs": f"{len(valid)}/{n_tasks * K_VALUE}",
            "MAPE Mean (%)": round(valid["valid_mape"].mean(), 4) if not valid.empty else "N/A",
            "MAPE Median (%)": round(valid["valid_mape"].median(), 4) if not valid.empty else "N/A",
            "MAE": round(valid["mae"].mean(), 4) if not valid.empty else "N/A",
            "Tool Acc (%)": round(sub["tool_correct"].mean() * 100, 2),
            "Latency (s)": round(sub["elapsed_seconds"].mean(), 2)
                            if sub["elapsed_seconds"].notna().any() else "N/A",
        })
        rows.append(row)
    return pd.DataFrame(rows) if rows else None


def main():
    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        tasks_list = json.load(f)
    task_dict = {t["task_id"]: t for t in tasks_list}

    if not os.path.exists(BASE_OUT):
        print(f"Error: {BASE_OUT} not found.")
        return

    main_rows, type_rows = [], []
    cats = ["european", "american", "hedging"]
    dtypes = ["compound_units", "implicit_rate_from_bond",
              "implicit_time_expression", "spot_from_return",
              "strike_from_moneyness", "cached_vs_live",
              "greek_from_requirement", "vol_in_bps", "bid_ask_plus_stale"]

    for model in ["deepseek", "doubao"]:
        model_dir = os.path.join(BASE_OUT, model)
        if not os.path.exists(model_dir):
            print(f"[!] skip {model}")
            continue
        print(f"Scoring {model}...")
        df = calculate_score(model_dir, model, task_dict)
        if df is None or df.empty:
            continue

        agg_main = _agg(df, model, ["category"], cats)
        if agg_main is not None:
            main_rows.append(agg_main)

        combos = [(c, d) for c in cats for d in dtypes]
        agg_type = _agg(df, model, ["category", "distractor_type"], combos)
        if agg_type is not None:
            type_rows.append(agg_type)

    if not main_rows:
        print("No data.")
        return

    final_main = pd.concat(main_rows, ignore_index=True)
    cat_order = {"European": 0, "American": 1, "Hedging": 2}
    final_main["_o"] = final_main["Category"].map(cat_order).fillna(99)
    final_main = final_main.sort_values(by=["Model", "_o"]).drop(columns=["_o"])
    out_main = os.path.join(BASE_OUT, "summary_distraction.csv")
    final_main.to_csv(out_main, index=False)
    print("\n" + "=" * 90)
    print("HARD DISTRACTOR — MAIN TABLE")
    print("=" * 90)
    print(final_main.to_string(index=False))
    print(f"\nSaved: {out_main}")

    if type_rows:
        final_type = pd.concat(type_rows, ignore_index=True)
        final_type["_c"] = final_type["Category"].map(cat_order).fillna(99)
        final_type = final_type.sort_values(by=["Model", "_c", "Distractor_type"])
        out_type = os.path.join(BASE_OUT, "summary_distraction_by_type.csv")
        final_type.to_csv(out_type, index=False)
        print("\n" + "=" * 90)
        print("HARD DISTRACTOR — BY TYPE")
        print("=" * 90)
        print(final_type.to_string(index=False))
        print(f"\nSaved: {out_type}")


if __name__ == "__main__":
    main()