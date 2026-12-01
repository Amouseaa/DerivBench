# scoring.py
"""
DerivBench Scoring Engine.
Aggregates raw JSON results from eval_results/ into a final summary table.
"""
import json
import os
import glob
import pandas as pd
import numpy as np

# ============================================================
# 模型别名映射
# ============================================================
MODEL_DISPLAY_NAMES = {
    "deepseek": "DeepSeek-V3",
    "doubao": "Doubao-2.1-lite",
    "qwen": "Qwen3-1.7B",
    "llama": "Llama-3.2-3B",
}


# ============================================================
# 工具函数：判断一次 tool_call 是否成功执行
# ============================================================
def _is_tool_error(tc):
    """
    execute_tool 在失败时返回以 'ERROR' 开头的字符串。
    成功时返回 float / list / dict / 嵌套结构。
    这里只把 str 且以 'ERROR' 开头的判为失败；其余视为成功。
    """
    result = tc.get("result")
    return isinstance(result, str) and result.startswith("ERROR")


def _num_match(actual, gt_v, tol=1e-4):
    """
    数值相等：要求 actual 是 int / float（bool 除外），且 |actual - gt_v| <= tol。
    故意不接受 str，避免 Llama 的 '105.48' 被 float() 洗白。
    """
    if isinstance(actual, bool) or not isinstance(actual, (int, float)):
        return False
    try:
        return abs(float(actual) - float(gt_v)) <= tol
    except (TypeError, ValueError):
        return False


# ============================================================
# Tool 正确性检查（macro / 非 macro 分开）
# ============================================================
def _check_tool_non_macro(data, expected_tool, gt_args):
    """
    非 macro 类别：任一 tool_call 满足
      - name == expected_tool
      - tool 执行成功（result 不是 ERROR 字符串）
      - 所有数值参数类型正确且 |Δ| <= 1e-4
      - 所有字符串参数严格相等（如 option_type）
    返回 (tool_name_correct, args_correct)。
    """
    tool_name_correct = False
    args_correct = False

    for turn in data.get("turns", []):
        for tc in turn.get("tool_calls", []):
            if tc.get("name") != expected_tool:
                continue
            tool_name_correct = True

            if _is_tool_error(tc):
                continue
            if not gt_args:
                continue

            actual_args = tc.get("arguments", {}) or {}
            match = True
            for k, gt_v in gt_args.items():
                if isinstance(gt_v, bool):
                    if bool(actual_args.get(k)) != gt_v:
                        match = False
                        break
                elif isinstance(gt_v, (int, float)):
                    if not _num_match(actual_args.get(k), gt_v):
                        match = False
                        break
                elif isinstance(gt_v, str):
                    if actual_args.get(k) != gt_v:
                        match = False
                        break
            if match:
                args_correct = True
                return tool_name_correct, args_correct

    return tool_name_correct, args_correct


def _check_tool_macro(data, gt_args):
    """
    Macro 类别：
      - 至少 1 次 bs_price 调用（tool_name_correct）；
      - 至少 2 次 bs_price 调用成功（result 不是 ERROR）；
      - 成功调用中，找出 S/K/T/option_type 均匹配 gt、
        且 shock 之外的固定参数也匹配（rate shock 检查 sigma，
        vol shock 检查 r）的"合法调用"；
      - 合法调用中必须同时覆盖 old 和 new 的 shock 参数。
    返回 (tool_name_correct, args_correct)。
    """
    bs_price_attempts = 0
    bs_price_success = []

    for turn in data.get("turns", []):
        for tc in turn.get("tool_calls", []):
            if tc.get("name") != "bs_price":
                continue
            bs_price_attempts += 1
            if _is_tool_error(tc):
                continue
            bs_price_success.append(tc.get("arguments", {}) or {})

    tool_name_correct = bs_price_attempts > 0
    if not tool_name_correct:
        return False, False
    if not gt_args or len(bs_price_success) < 2:
        return tool_name_correct, False

    # 判断 shock 类型
    is_rate_shock = ("r_old" in gt_args and "r_new" in gt_args)
    is_vol_shock  = ("sigma_old" in gt_args and "sigma_new" in gt_args)

    # ---- 过滤"合法调用"：S/K/T + option_type + 固定参数均匹配 ----
    valid_calls = []
    for c in bs_price_success:
        ok = True
        for k in ("S", "K", "T"):
            if k not in c or not _num_match(c.get(k), gt_args.get(k)):
                ok = False
                break
        if ok and c.get("option_type") != gt_args.get("option_type"):
            ok = False
        # [FIX] rate shock 下 sigma 是固定参数，必须匹配
        if ok and is_rate_shock and "sigma" in gt_args:
            if not _num_match(c.get("sigma"), gt_args["sigma"]):
                ok = False
        # [FIX] vol shock 下 r 是固定参数，必须匹配
        if ok and is_vol_shock and "r" in gt_args:
            if not _num_match(c.get("r"), gt_args["r"]):
                ok = False
        if ok:
            valid_calls.append(c)

    if len(valid_calls) < 2:
        return tool_name_correct, False

    # ---- old / new 覆盖检查 ----
    if is_rate_shock:
        old_ok = any(_num_match(c.get("r"), gt_args["r_old"]) for c in valid_calls)
        new_ok = any(_num_match(c.get("r"), gt_args["r_new"]) for c in valid_calls)
    elif is_vol_shock:
        old_ok = any(_num_match(c.get("sigma"), gt_args["sigma_old"]) for c in valid_calls)
        new_ok = any(_num_match(c.get("sigma"), gt_args["sigma_new"]) for c in valid_calls)
    else:
        old_ok = new_ok = False

    return tool_name_correct, (old_ok and new_ok)


# ============================================================
# 主聚合函数
# ============================================================
def calculate_score(model_dir, model_name, task_dict, return_detail=False):
    """
    Read all JSONs for one model and aggregate metrics.

    If return_detail=True, returns (summary_df, detail_df)，
    detail_df 是逐 run 的明细，供后续按 difficulty / subcategory 做二次聚合。
    """
    records = []
    json_files = glob.glob(os.path.join(model_dir, "*.json"))

    for file_path in json_files:
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue

            if "task_id" not in data:
                continue

            task_id       = data.get("task_id")
            category      = data.get("category")
            expected_tool = data.get("expected_tool")

            original_task = task_dict.get(task_id, {})
            gt_args       = original_task.get("ground_truth_args", {})
            difficulty    = original_task.get("difficulty")
            subcategory   = original_task.get("subcategory")

            if category == "macro":
                tool_name_correct, args_correct = _check_tool_macro(data, gt_args)
            else:
                tool_name_correct, args_correct = _check_tool_non_macro(
                    data, expected_tool, gt_args
                )

            final_tool_correct = tool_name_correct and args_correct

            records.append({
                "task_id": task_id,
                "category": category,
                "subcategory": subcategory,
                "difficulty": difficulty,
                "mape_percent": data.get("mape_percent"),
                "parsed_answer": data.get("parsed_answer"),
                "ground_truth": data.get("ground_truth"),
                "tool_name_correct": tool_name_correct,
                "args_correct": args_correct,
                "tool_correct": final_tool_correct,
                "elapsed_seconds": data.get("elapsed_seconds"),
                "success": data.get("success", False),
                "run_index": data.get("run_index", 0),
                "rubric_reasoning": data.get("judge_reasoning"),
                "rubric_communication": data.get("judge_communication"),
                "rubric_calculation": data.get("judge_calculation"),
            })

    if not records:
        return (None, None) if return_detail else None

    df = pd.DataFrame(records)

    k_value = 5 if model_name in ["deepseek", "doubao"] else 3
    df = df[df["run_index"] < k_value]
    df = df.drop_duplicates(subset=["task_id", "run_index"], keep="last")

    df["mae"] = df.apply(
        lambda x: abs(x["parsed_answer"] - x["ground_truth"])
        if pd.notna(x["parsed_answer"]) and pd.notna(x["ground_truth"])
        else np.nan,
        axis=1,
    )
    df["valid_mape"] = df["mape_percent"].apply(
        lambda x: x if (pd.notna(x) and x <= 100) else np.nan
    )

    # ---- 按类别聚合（主表）----
    summary = []
    for cat in df["category"].dropna().unique():
        cat_df   = df[df["category"] == cat]
        valid_df = cat_df.dropna(subset=["valid_mape"])

        median_mape = valid_df["valid_mape"].median() if not valid_df.empty else np.nan
        p90_mape    = valid_df["valid_mape"].quantile(0.90) if not valid_df.empty else np.nan

        n_tasks       = cat_df["task_id"].nunique()
        expected_runs = n_tasks * k_value
        total_runs    = len(cat_df)
        valid_runs    = len(valid_df)
 
        parse_failure_rate = cat_df["parsed_answer"].isna().sum() / total_runs * 100
        invalid_mape_rate  = (total_runs - valid_runs) / total_runs * 100

        mean_mape = valid_df["valid_mape"].mean()
        mean_mae  = valid_df["mae"].mean()
        std_mape  = valid_df.groupby("task_id")["valid_mape"].mean().std()

        cat_tool_df  = cat_df[cat_df["tool_correct"].notna()]
        cat_tool_acc = cat_tool_df["tool_correct"].mean() * 100 if not cat_tool_df.empty else 0.0

        mean_latency = cat_df["elapsed_seconds"].mean()

        if cat == "macro":
            r_reason = cat_df["rubric_reasoning"].mean()
            r_comm   = cat_df["rubric_communication"].mean()
            r_calc   = cat_df["rubric_calculation"].mean()
            # [FIX] 用 task 数而不是行数
            r_n = int(cat_df.loc[
                cat_df["rubric_reasoning"].notna(), "task_id"
            ].nunique())
        else:
            r_reason = r_comm = r_calc = np.nan
            r_n = 0

        summary.append({
            "Model": MODEL_DISPLAY_NAMES.get(model_name, model_name),
            "Category": cat.capitalize(),
            "N Tasks": n_tasks,
            "Valid Runs": f"{valid_runs}/{expected_runs}",
            "Failure Rate (%)":     round(parse_failure_rate, 2),    # [FIX]
            "Invalid MAPE Rate (%)": round(invalid_mape_rate, 2),    # [FIX]
            "MAPE Mean (%)":   round(mean_mape,   4) if not pd.isna(mean_mape)   else "N/A",
            "MAPE Median (%)": round(median_mape, 4) if not pd.isna(median_mape) else "N/A",
            "MAPE P90 (%)":    round(p90_mape,    4) if not pd.isna(p90_mape)    else "N/A",
            "MAE":             round(mean_mae,    4) if not pd.isna(mean_mae)    else "N/A",
            "Std MAPE (±)":    round(std_mape,    4) if not pd.isna(std_mape)    else "N/A",
            "Tool Acc (%)":    round(cat_tool_acc, 2),
            "Latency (s)":     round(mean_latency, 2) if not pd.isna(mean_latency) else "N/A",
            "Rubric Reasoning (mean/3)":     round(r_reason, 2) if pd.notna(r_reason) else "N/A",
            "Rubric Communication (mean/3)": round(r_comm,   2) if pd.notna(r_comm)   else "N/A",
            "Rubric Calculation (mean/3)":   round(r_calc,   2) if pd.notna(r_calc)   else "N/A",
            "Rubric N": r_n,
        })

    summary_df = pd.DataFrame(summary)
    if return_detail:
        return summary_df, df
    return summary_df

# ============================================================
# Macro 按 difficulty 拆表
# ============================================================
def _agg_macro_by_difficulty(detail_df, model_name, k_value):
    mac = detail_df[detail_df["category"] == "macro"].copy()
    if mac.empty:
        return None

    n_missing = mac["difficulty"].isna().sum()
    if n_missing > 0:
        print(f"  [!] {model_name}: {n_missing} 条 macro 明细缺 difficulty 字段，已剔除。")
    mac = mac[mac["difficulty"].notna()]
    if mac.empty:
        return None

    rows = []
    for diff in ["explicit", "semi_explicit"]:
        sub = mac[mac["difficulty"] == diff]
        if sub.empty:
            continue

        valid = sub.dropna(subset=["valid_mape"])
        n_tasks      = sub["task_id"].nunique()
        expected_runs = n_tasks * k_value
        total_runs   = len(sub)
        valid_runs   = len(valid)
        failure_rate = (total_runs - valid_runs) / total_runs * 100 if total_runs > 0 else 0.0

        mean_mape   = valid["valid_mape"].mean()
        median_mape = valid["valid_mape"].median() if not valid.empty else np.nan
        p90_mape    = valid["valid_mape"].quantile(0.90) if not valid.empty else np.nan
        mean_mae    = valid["mae"].mean()
        std_mape    = valid.groupby("task_id")["valid_mape"].mean().std()

        tool_df  = sub[sub["tool_correct"].notna()]
        tool_acc = tool_df["tool_correct"].mean() * 100 if not tool_df.empty else 0.0

        latency = sub["elapsed_seconds"].mean()

        r_r    = sub["rubric_reasoning"].mean()
        r_c    = sub["rubric_communication"].mean()
        r_calc = sub["rubric_calculation"].mean()
        # [FIX] 用 task 数而不是行数
        r_n = int(sub.loc[sub["rubric_reasoning"].notna(), "task_id"].nunique())

        rows.append({
            "Model": MODEL_DISPLAY_NAMES.get(model_name, model_name),
            "Category": f"Macro ({diff})",
            "N Tasks": n_tasks,
            "Valid Runs": f"{valid_runs}/{expected_runs}",
            "Failure Rate (%)": round(failure_rate, 2),
            "MAPE Mean (%)":   round(mean_mape,   4) if not pd.isna(mean_mape)   else "N/A",
            "MAPE Median (%)": round(median_mape, 4) if not pd.isna(median_mape) else "N/A",
            "MAPE P90 (%)":    round(p90_mape,    4) if not pd.isna(p90_mape)    else "N/A",
            "MAE":             round(mean_mae,    4) if not pd.isna(mean_mae)    else "N/A",
            "Std MAPE (±)":    round(std_mape,    4) if not pd.isna(std_mape)    else "N/A",
            "Tool Acc (%)":    round(tool_acc, 2),
            "Latency (s)":     round(latency, 2) if not pd.isna(latency) else "N/A",
            "Rubric Reasoning (mean/3)":     round(r_r,    2) if pd.notna(r_r)    else "N/A",
            "Rubric Communication (mean/3)": round(r_c,    2) if pd.notna(r_c)    else "N/A",
            "Rubric Calculation (mean/3)":   round(r_calc, 2) if pd.notna(r_calc) else "N/A",
            "Rubric N": r_n,
        })

def _agg_hedging_by_subcategory(detail_df, model_name, k_value):
    hed = detail_df[detail_df["category"] == "hedging"].copy()
    if hed.empty:
        return None

    rows = []
    for sub in ["delta", "gamma", "vega", "theta", "dynamic"]:
        sub_df = hed[hed["subcategory"] == sub]
        if sub_df.empty:
            continue
        valid = sub_df.dropna(subset=["valid_mape"])
        rows.append({
            "Model": MODEL_DISPLAY_NAMES.get(model_name, model_name),
            "Subcategory": sub,
            "N Tasks": sub_df["task_id"].nunique(),
            "Valid Runs": f"{len(valid)}/{len(sub_df)}",
            "MAPE Mean (%)":  round(valid["valid_mape"].mean(), 4) if not valid.empty else "N/A",
            "Tool Acc (%)":   round(sub_df["tool_correct"].mean() * 100, 2),
        })
    return pd.DataFrame(rows) if rows else None



# ============================================================
# 入口
# ============================================================
def main():
    with open("data/frozen/tasks_full.json", "r", encoding="utf-8") as f:
        tasks_list = json.load(f)
    task_dict = {t["task_id"]: t for t in tasks_list}

    base_dir = "eval_results"
    if not os.path.exists(base_dir):
        print("Error: eval_results/ directory not found.")
        return

    all_summaries = []
    all_details   = []

    for model in ["deepseek", "doubao", "qwen", "llama"]:
        model_dir = os.path.join(base_dir, model)
        if not os.path.exists(model_dir):
            continue
        print(f"Scoring {model}...")
        summary_df, detail_df = calculate_score(
            model_dir, model, task_dict, return_detail=True
        )
        if summary_df is not None:
            all_summaries.append(summary_df)
        if detail_df is not None and not detail_df.empty:
            all_details.append((model, detail_df))

    if not all_summaries:
        print("No data found.")
        return

    # ---- 主表 ----
    final_df = pd.concat(all_summaries, ignore_index=True)
    cat_order = {"European": 0, "American": 1, "Hedging": 2, "Macro": 3}
    final_df["cat_order"] = final_df["Category"].map(cat_order).fillna(99)
    final_df = final_df.sort_values(by=["Model", "cat_order"]).drop("cat_order", axis=1)

    out_csv = os.path.join(base_dir, "summary_report.csv")
    final_df.to_csv(out_csv, index=False)
    print("\n" + "=" * 80)
    print("FINAL SCORING RESULTS (main table)")
    print("=" * 80)
    print(final_df.to_string(index=False))
    print("=" * 80)
    print(f"Results saved to: {out_csv}")

    # ---- 副表：Macro by difficulty ----
    diff_rows = []
    for model, detail_df in all_details:
        k_value = 5 if model in ["deepseek", "doubao"] else 3
        mac_diff_df = _agg_macro_by_difficulty(detail_df, model, k_value)
        if mac_diff_df is not None:
            diff_rows.append(mac_diff_df)

    if diff_rows:
        diff_final = pd.concat(diff_rows, ignore_index=True)
        diff_order = {"Macro (explicit)": 0, "Macro (semi_explicit)": 1}
        diff_final["_ord"] = diff_final["Category"].map(diff_order).fillna(99)
        diff_final = diff_final.sort_values(by=["Model", "_ord"]).drop("_ord", axis=1)

        diff_out = os.path.join(base_dir, "summary_report_macro_by_difficulty.csv")
        diff_final.to_csv(diff_out, index=False)
        print("\n" + "=" * 80)
        print("MACRO RESULTS BY DIFFICULTY")
        print("=" * 80)
        print(diff_final.to_string(index=False))
        print("=" * 80)
        print(f"Results saved to: {diff_out}")
    else:
        print("\n[!] No macro records with difficulty field — "
              "make sure the new task suite has been run.")

    # ---- 副表 2：Hedging by subcategory ----  ← 新增
    hed_rows = []
    for model, detail_df in all_details:
        k_value = 5 if model in ["deepseek", "doubao"] else 3
        hed_sub_df = _agg_hedging_by_subcategory(detail_df, model, k_value)
        if hed_sub_df is not None:
            hed_rows.append(hed_sub_df)

    if hed_rows:
        hed_final = pd.concat(hed_rows, ignore_index=True)
        sub_order = {"delta": 0, "gamma": 1, "vega": 2, "theta": 3, "dynamic": 4}
        hed_final["_ord"] = hed_final["Subcategory"].map(sub_order).fillna(99)
        hed_final = hed_final.sort_values(by=["Model", "_ord"]).drop("_ord", axis=1)

        hed_out = os.path.join(base_dir, "summary_report_hedging_by_subcategory.csv")
        hed_final.to_csv(hed_out, index=False)
        print("\n" + "=" * 80)
        print("HEDGING RESULTS BY SUBCATEGORY")
        print("=" * 80)
        print(hed_final.to_string(index=False))
        print("=" * 80)
        print(f"Results saved to: {hed_out}")
    else:
        print("\n[!] No hedging records with subcategory field — "
              "make sure the new task suite (with theta / dynamic) has been run.")


if __name__ == "__main__":
    main()