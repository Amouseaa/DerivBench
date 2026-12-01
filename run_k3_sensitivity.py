"""k=3 vs k=5 sensitivity check for hosted models.

Fixed rule (no score-based selection): for each task, take the first three
completed runs (run_index 0, 1, 2), recompute category-level aggregates,
and compare them with the original five-run results to see whether the
main trends change. Follows the supervisor's review request (P1).

Usage:
    python3 run_k3_sensitivity.py
Outputs:
    research_package/k3_vs_k5_sensitivity.csv
    research_package/k3_vs_k5_trend_verdict.txt
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from scoring import _check_tool_macro, _check_tool_non_macro

ROOT = Path(__file__).parent
OUT = ROOT / "research_package"
OUT.mkdir(parents=True, exist_ok=True)

MODELS = {"deepseek": "DeepSeek-V3", "doubao": "Doubao-2.1-lite"}
CATS = {"eu": "European", "am": "American", "hg": "Hedging", "mac": "Macro"}


def load_runs(model_key, task_dict):
    rows = []
    for path in sorted((ROOT / "eval_results" / model_key).glob("*_run*.json")):
        d = json.loads(path.read_text())
        task = task_dict.get(d.get("task_id"), {})
        if task.get("category") == "macro":
            tool_name_correct, args_correct = _check_tool_macro(
                d, task.get("ground_truth_args", {})
            )
        else:
            tool_name_correct, args_correct = _check_tool_non_macro(
                d,
                task.get("expected_tool"),
                task.get("ground_truth_args", {}),
            )
        rows.append({
            "task_id": d["task_id"],
            "category": task.get("category", CATS.get(d["task_id"][:3], str(d.get("category", "")).capitalize())).capitalize(),
            "run_index": d.get("run_index"),
            "success": d.get("success", False),
            "mape": d.get("mape_percent"),
            "parsed": d.get("parsed_answer"),
            "gt": d.get("ground_truth"),
            "tool_correct": bool(tool_name_correct and args_correct),
            "elapsed": d.get("elapsed_seconds"),
        })
    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["task_id", "run_index"], keep="last")
    df["mae"] = [
        abs(p - g) if pd.notna(p) and pd.notna(g) else np.nan
        for p, g in zip(df["parsed"], df["gt"])
    ]
    df["valid_mape"] = [m if pd.notna(m) and m <= 100 else np.nan for m in df["mape"]]
    return df


def aggregate(df, k):
    """Fixed rule: first k completed runs per task (run_index < k)."""
    df = df[df["run_index"] < k]
    out = []
    for (cat), cat_df in df.groupby("category"):
        v = cat_df.dropna(subset=["valid_mape"])
        out.append({
            "Category": cat,
            "K": k,
            "N_Tasks": cat_df["task_id"].nunique(),
            "Runs": len(cat_df),
            "MAPE_Median_pct": round(v["valid_mape"].median(), 4) if len(v) else np.nan,
            "MAPE_Mean_pct": round(v["valid_mape"].mean(), 4) if len(v) else np.nan,
            "MAE": round(cat_df["mae"].mean(), 6) if cat_df["mae"].notna().any() else np.nan,
            "Tool_Acc_pct": round(cat_df["tool_correct"].mean() * 100, 2)
                            if cat_df["tool_correct"].notna().any() else np.nan,
            "Latency_s": round(cat_df["elapsed"].mean(), 2),
        })
    return pd.DataFrame(out)


def main():
    tasks = json.loads((ROOT / "data" / "frozen" / "tasks_full.json").read_text())
    task_dict = {task["task_id"]: task for task in tasks}
    all_rows, verdicts = [], []
    for key, display in MODELS.items():
        df = load_runs(key, task_dict)
        k5 = aggregate(df, 5).assign(Model=display)
        k3 = aggregate(df, 3).assign(Model=display)
        for cat in ["European", "American", "Hedging", "Macro"]:
            a5 = k5[k5["Category"] == cat].iloc[0]
            a3 = k3[k3["Category"] == cat].iloc[0]
            # trend = model's ranking position vs the other hosted model is what matters;
            # within-model check: does median MAPE order across categories / tool acc hold?
            all_rows.append({
                "Model": display, "Category": cat,
                "k5_Median_MAPE": a5["MAPE_Median_pct"],
                "k3_Median_MAPE": a3["MAPE_Median_pct"],
                "k5_Tool_Acc": a5["Tool_Acc_pct"],
                "k3_Tool_Acc": a3["Tool_Acc_pct"],
                "k5_Latency": a5["Latency_s"],
                "k3_Latency": a3["Latency_s"],
                "Median_MAPE_delta": round(a3["MAPE_Median_pct"] - a5["MAPE_Median_pct"], 4),
                "Tool_Acc_delta_pct": round(a3["Tool_Acc_pct"] - a5["Tool_Acc_pct"], 2),
                "Latency_delta_s": round(a3["Latency_s"] - a5["Latency_s"], 2),
            })
        for _, r in k3.iterrows():
            r5 = k5[k5["Category"] == r["Category"]].iloc[0]
            verdicts.append(
                f"{display} {r['Category']}: k=3 median MAPE {r['MAPE_Median_pct']} vs "
                f"k=5 {r5['MAPE_Median_pct']} (delta {round(r['MAPE_Median_pct']-r5['MAPE_Median_pct'],4)}); "
                f"tool acc {r['Tool_Acc_pct']} vs {r5['Tool_Acc_pct']}; latency {r['Latency_s']} vs {r5['Latency_s']}s."
            )

    out = pd.DataFrame(all_rows)
    csv_path = OUT / "k3_vs_k5_sensitivity.csv"
    out.to_csv(csv_path, index=False)
    txt = (OUT / "k3_vs_k5_trend_verdict.txt")
    txt.write_text(
        "k=3 vs k=5 sensitivity check (fixed rule: first three completed runs per task)\n"
        "Selection is not score-based. Local models were always k=3.\n\n"
        + "\n".join(verdicts)
        + "\n\nTrend conclusion: compare deltas above; hosted-model orderings are "
          "unchanged if all deltas remain small relative to between-model gaps.\n"
    )
    print(out.to_string(index=False))
    print(f"\nSaved: {csv_path}")


if __name__ == "__main__":
    main()
