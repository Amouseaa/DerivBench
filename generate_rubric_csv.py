# generate_rubric_csv.py — 修正版
import glob, json, os
import pandas as pd

MODELS = ["deepseek", "doubao", "qwen", "llama"]
SAMPLE_PER_MODEL = 5
BASE_DIR = "eval_results"
TASKS_PATH = "data/frozen/tasks_full.json"

MODEL_DISPLAY_NAMES = {
    "deepseek": "DeepSeek-V3",
    "doubao":   "Doubao-2.1-lite",
    "qwen":     "Qwen3-1.7B",
    "llama":    "Llama-3.2-3B",
}

def main():
    # ← 关键修复：加载 tasks_full.json，建 task_id → task 的索引
    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        tasks_list = json.load(f)
    task_meta = {t["task_id"]: t for t in tasks_list}

    rows = []
    for model in MODELS:
        model_dir = os.path.join(BASE_DIR, model)
        if not os.path.exists(model_dir):
            continue

        files = sorted(glob.glob(os.path.join(model_dir, "mac_*_run0.json")))
        picked = 0
        for f in files:
            with open(f, "r", encoding="utf-8") as fp:
                d = json.load(fp)

            # 跳过失败 / 无回答的 run（这些不适合拿去做 qualitative 打分）
            if not d.get("success", False) or not d.get("final_answer"):
                continue

            tid  = d.get("task_id")
            meta = task_meta.get(tid, {})

            rows.append({
                "Model":       MODEL_DISPLAY_NAMES.get(model, model),
                "Task_ID":     tid,
                "Difficulty":  meta.get("difficulty", "unknown"),          # ← 从 tasks_full 读
                "Subcategory": meta.get("subcategory", d.get("subcategory", "unknown")),
                "Prompt":      d.get("task_prompt"),
                "Final_Answer": d.get("final_answer"),
                "Numeric_Answer": d.get("parsed_answer"),
                "Ground_Truth":   d.get("ground_truth"),
                "MAPE_%":         d.get("mape_percent"),
                "R1_ToolSelection (0-1)":     "",
                "R1_ArgumentCorrectness (0-1)": "",
                "R1_FinalAnswer (0-1)":        "",
                "R1_EconomicReasoning (0-3)": "",
                "R1_ToolInvocation (0-3)":    "",
                "R1_RiskCommunication (0-3)": "",
                "R2_ToolSelection (0-1)":     "",
                "R2_ArgumentCorrectness (0-1)": "",
                "R2_FinalAnswer (0-1)":        "",
                "R2_EconomicReasoning (0-3)": "",
                "R2_ToolInvocation (0-3)":    "",
                "R2_RiskCommunication (0-3)": "",
            })
            picked += 1
            if picked >= SAMPLE_PER_MODEL:
                break

    if not rows:
        print("[!] No valid macro run0 files found.")
        return

    df = pd.DataFrame(rows)
    df.to_csv("macro_rubric_eval_ready.csv", index=False, encoding="utf-8-sig")
    df.to_excel("macro_rubric_eval_ready.xlsx", index=False, sheet_name="Macro Rubric")
    print(f"生成 macro_rubric_eval_ready.csv 和 macro_rubric_eval_ready.xlsx，共 {len(df)} 条")
    print("\n按 Difficulty 分布：")
    print(df.groupby(["Model", "Difficulty"]).size())
    print("\n按 Subcategory 分布：")
    print(df.groupby(["Model", "Subcategory"]).size())

if __name__ == "__main__":
    main()