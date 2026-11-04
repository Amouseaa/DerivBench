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
# 模型别名映射（让表格更漂亮）
# ============================================================
MODEL_DISPLAY_NAMES = {
    "deepseek": "DeepSeek-V3",
    "doubao": "Doubao-2.1-lite",
    "qwen": "Qwen3-1.7B",
    "llama": "Llama-3.2-3B",
}

# 这里把 task_dict 传进来
def calculate_score(model_dir, model_name, task_dict):
    """Read all JSONs for one model and aggregate metrics."""
    records = []
    
    # Find all json files
    json_files = glob.glob(os.path.join(model_dir, "*.json"))
    
    for file_path in json_files:
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue
                
            if "task_id" not in data:
                continue
            
            task_id = data.get("task_id")
            category = data.get("category")
            expected_tool = data.get("expected_tool")
            
            # --- 从原始题库里拿到真正的标准参数 ---
            original_task = task_dict.get(task_id, {})
            gt_args = original_task.get("ground_truth_args", {})
            
            used_tools = data.get("used_tools", [])
            
            args_correct = False
            tool_name_correct = False
            
            # 遍历 Agent 所有的工具调用记录
            for turn in data.get("turns", []):
                for tc in turn.get("tool_calls", []):
                    actual_name = tc.get("name")
                    actual_args = tc.get("arguments", {})
                    
                    # 1. 检查工具名字对不对
                    if actual_name == expected_tool or (category == "macro" and actual_name == "bs_price"):
                        tool_name_correct = True
                        
                        # 2. 严格检查参数
                        check_keys = ['S', 'K', 'T', 'sigma'] if category == "macro" else ['S', 'K', 'T', 'r', 'sigma']
                        match = True
                        for k in check_keys:
                            if k in gt_args:
                                # 允许极小的浮点误差 (1e-4)
                                if k in actual_args and abs(float(actual_args[k]) - float(gt_args[k])) <= 1e-4:
                                    pass
                                else:
                                    match = False
                                    break
                        if match:
                            args_correct = True
                            break
                if args_correct:
                    break
            
            # 综合判定：名字对 且 参数对，Tool Correct 才是 True
            final_tool_correct = tool_name_correct and args_correct

            records.append({
                "task_id": task_id,
                "category": category,
                "mape_percent": data.get("mape_percent"),
                "parsed_answer": data.get("parsed_answer"),  # <-- 新增这行
                "ground_truth": data.get("ground_truth"), # <-- 新增这行
                "tool_correct": final_tool_correct,
                "elapsed_seconds": data.get("elapsed_seconds"),
                "success": data.get("success", False),
                "run_index": data.get("run_index", 0)
            })
            
    if not records:
        return None
        
    df = pd.DataFrame(records)
    # --- 新增：去重，防止断点续跑导致的重复文件 ---
     # 1. 确定当前的 k 值
    k_value = 5 if model_name in ["deepseek", "doubao"] else 3
    
    # 2. 剔除超出 k 值的多余运行（比如跑崩溃留下的 run3, run4）
    df = df[df["run_index"] < k_value]
    
    # 3. 去重
    df = df.drop_duplicates(subset=["task_id", "run_index"], keep="last")
    #新增，为了算出mae
    df["mae"] = df.apply(
        lambda x: abs(x["parsed_answer"] - x["ground_truth"]) 
        if pd.notna(x["parsed_answer"]) and pd.notna(x["ground_truth"]) 
        else np.nan, 
        axis=1
    )
    
    # 1. 过滤异常值：如果 MAPE 超过 100%
    df["valid_mape"] = df["mape_percent"].apply(lambda x: x if (x is not None and x <= 100) else np.nan)
    
    # 2. 按类别聚合
    summary = []
    categories = df["category"].dropna().unique()
    
    for cat in categories:
        cat_df = df[df["category"] == cat]
        
        # --- 补丁：提取有效数据 ---
        valid_df = cat_df.dropna(subset=["valid_mape"])
        
        # 中位数与 P90（展现长尾误差分布）
        median_mape = valid_df["valid_mape"].median() if not valid_df.empty else np.nan
        p90_mape = valid_df["valid_mape"].quantile(0.90) if not valid_df.empty else np.nan
        
        # 计算预期运行次数与失败率
        # (注意：k=5 时 150 题是 750 次，k=3 时是 450 次)
        #k_value = 5 if model_name in ["deepseek", "doubao"] else 3
        unique_tasks_in_cat = cat_df["task_id"].nunique()
        expected_runs = unique_tasks_in_cat * k_value
        
        total_runs = len(cat_df)
        valid_runs = len(valid_df)
        failure_rate = (total_runs - valid_runs) / total_runs * 100 if total_runs > 0 else 0.0
        
        # 平均 MAPE 与 MAE
        mean_mape = valid_df["valid_mape"].mean()
        mean_mae = valid_df["mae"].mean()
        
        # 跨 k 次运行的方差
        task_means = valid_df.groupby("task_id")["valid_mape"].mean()
        std_mape = task_means.std()
        
        # 严格 Tool 准确率
        cat_tool_df = cat_df[cat_df["tool_correct"].notna()]
        cat_tool_acc = cat_tool_df["tool_correct"].mean() * 100 if not cat_tool_df.empty else 0.0
        
        # 耗时
        mean_latency = cat_df["elapsed_seconds"].mean()
        
        summary.append({
            "Model": MODEL_DISPLAY_NAMES.get(model_name, model_name),
            "Category": cat.capitalize(),
            "Valid Runs": f"{valid_runs}/{expected_runs}",
            "Failure Rate (%)": round(failure_rate, 2),
            "MAPE Mean (%)": round(mean_mape, 4) if not pd.isna(mean_mape) else "N/A",
            "MAPE Median (%)": round(median_mape, 4) if not pd.isna(median_mape) else "N/A",
            "MAPE P90 (%)": round(p90_mape, 4) if not pd.isna(p90_mape) else "N/A",
            "MAE": round(mean_mae, 4) if not pd.isna(mean_mae) else "N/A",
            "Std MAPE (±)": round(std_mape, 4) if not pd.isna(std_mape) else "N/A",
            "Tool Acc (%)": round(cat_tool_acc, 2),
            "Latency (s)": round(mean_latency, 2) if not pd.isna(mean_latency) else "N/A"
        })
        
    return pd.DataFrame(summary)

def main():
    # 1. 加载原始题库（包含标准参数）
    with open("data/frozen/tasks_full.json", "r", encoding="utf-8") as f:
        tasks_list = json.load(f)
    task_dict = {t["task_id"]: t for t in tasks_list}

    base_dir = "eval_results"
    if not os.path.exists(base_dir):
        print("Error: eval_results/ directory not found.")
        return
        
    all_summaries = []
    
    # 遍历 4 个模型的文件夹
    for model in ["deepseek", "doubao", "qwen", "llama"]:
        model_dir = os.path.join(base_dir, model)
        if os.path.exists(model_dir):
            print(f"Scoring {model}...")
            # 这里把 task_dict 传进去
            summary_df = calculate_score(model_dir, model, task_dict)
            if summary_df is not None:
                all_summaries.append(summary_df)
                
    if not all_summaries:
        print("No data found.")
        return
        
    # 合并所有结果
    final_df = pd.concat(all_summaries, ignore_index=True)
    
    # 排序：按模型，再按 Category
    cat_order = {"European": 0, "American": 1, "Hedging": 2, "Macro": 3}
    final_df["cat_order"] = final_df["Category"].map(cat_order).fillna(99)
    final_df = final_df.sort_values(by=["Model", "cat_order"]).drop("cat_order", axis=1)
    
    # 保存
    out_csv = os.path.join(base_dir, "summary_report.csv")
    final_df.to_csv(out_csv, index=False)
    
    # 打印到控制台
    print("\n" + "="*80)
    print("FINAL SCORING RESULTS")
    print("="*80)
    print(final_df.to_string(index=False))
    print("="*80)
    print(f"Results saved to: {out_csv}")

if __name__ == "__main__":
    main()