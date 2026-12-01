"""Hosted-model separation analysis: three zero-cost discriminators.

1. Repetition stability (k=5 logs): per-task answer consistency and variance.
2. Tolerance tightening: re-score final answers and arguments at tighter
   tolerances to find where near-ceiling models actually separate.
3. Call behaviour fingerprint: malformed-call rate, retry recovery,
   tool-call sequence patterns.

Reads only existing logs; no new runs are performed.
Usage:  .venv/bin/python analyze_hosted_separation.py
Output: hosted_separation/*.csv, hosted_separation/hosted_separation_report.md
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent.parent
OUT = Path(__file__).parent
OUT.mkdir(parents=True, exist_ok=True)

MODELS = {"deepseek": "DeepSeek-V3", "doubao": "Doubao-2.1-lite"}
CATS = {"eu": "European", "am": "American", "hg": "Hedging", "mac": "Macro"}


def load_tasks():
    tasks = {}
    for t in json.loads((ROOT / "data/frozen/tasks_full.json").read_text()):
        tasks[t["task_id"]] = t
    return tasks


def load_runs(model_key):
    rows = []
    for path in sorted((ROOT / "eval_results" / model_key).glob("*_run*.json")):
        d = json.loads(path.read_text())
        calls = []
        malformed = 0
        for turn in d.get("turns", []):
            for c in turn.get("tool_calls", []) or []:
                calls.append(c.get("name"))
                res = c.get("result")
                if isinstance(res, str) and ("ERROR" in res or "Could not parse" in res):
                    malformed += 1
        rows.append({
            "task_id": d["task_id"],
            "category": CATS.get(d["task_id"][:3], str(d.get("category", "")).capitalize()),
            "run_index": d.get("run_index"),
            "parsed": d.get("parsed_answer"),
            "gt": d.get("ground_truth"),
            "elapsed": d.get("elapsed_seconds"),
            "used_tools": "|".join(calls) if calls else "",
            "n_tool_calls": len(calls),
            "malformed_calls": malformed,
        })
    df = pd.DataFrame(rows)
    return df.drop_duplicates(subset=["task_id", "run_index"], keep="last")


# ---------------------------------------------------------------- 1. stability
def stability_table():
    out = []
    for key, disp in MODELS.items():
        df = load_runs(key)
        for cat, cdf in df.groupby("category"):
            per_task = cdf.groupby("task_id").agg(
                n_runs=("parsed", lambda s: s.notna().sum()),
                n_unique=("parsed", lambda s: s.dropna().round(6).nunique()),
                best_abs_err=("parsed", lambda s: np.nan),
            )
            # compute answer stats per task
            stds, worsts, inconsistent = [], [], 0
            for tid, g in cdf.groupby("task_id"):
                vals = g["parsed"].dropna()
                gt = g["gt"].iloc[0]
                if len(vals) >= 2 and pd.notna(gt):
                    abs_err = (vals - gt).abs()
                    rel = abs_err / max(abs(gt), 1e-12)
                    stds.append(vals.std())
                    worsts.append(rel.max())
                # count only differences above floating-point noise (rel spread > 1e-8);
                # identical computations can differ at the last bit of a float
                if len(vals) >= 2 and pd.notna(gt):
                    spread = (vals.max() - vals.min()) / max(abs(gt), 1e-12)
                    if spread > 1e-8:
                        inconsistent += 1
            n_tasks = cdf["task_id"].nunique()
            out.append({
                "Model": disp, "Category": cat, "N_tasks": n_tasks,
                "Tasks_with_inconsistent_answers": inconsistent,
                "Inconsistent_pct": round(100 * inconsistent / n_tasks, 2),
                "Mean_answer_std": round(np.mean(stds), 8) if stds else np.nan,
                "Worst_single_run_rel_err_pct": round(100 * np.nanmax(worsts), 6) if worsts else np.nan,
            })
    return pd.DataFrame(out)


# ------------------------------------------------------- 2. tolerance tightening
def tolerance_table(tolerances=(1e-2, 1e-3, 1e-4)):
    tasks = load_tasks()
    out = []
    for key, disp in MODELS.items():
        df = load_runs(key)
        # final-answer pass rate at each tolerance
        for tol in tolerances:
            for cat, cdf in df.groupby("category"):
                passed = n_total = 0
                for _, r in cdf.iterrows():
                    if pd.notna(r["parsed"]) and pd.notna(r["gt"]):
                        n_total += 1
                        if abs(r["parsed"] - r["gt"]) <= tol:
                            passed += 1
                out.append({
                    "Model": disp, "Category": cat, "Tolerance": tol,
                    "Final_answer_pass_pct": round(100 * passed / n_total, 2) if n_total else np.nan,
                })
        # argument-level exactness (one row per model-category)
        for cat, cdf in df.groupby("category"):
            ok = n_arg = 0
            for _, r in cdf.iterrows():
                t = tasks.get(r["task_id"])
                if not t or not t.get("ground_truth_args"):
                    continue
                # locate the matching tool call and compare numeric args
                path = None
                for p in (ROOT / "eval_results" / key).glob(
                    f"{r['task_id']}_run{r['run_index']}.json"):
                    path = p
                if path is None:
                    continue
                d = json.loads(path.read_text())
                for turn in d.get("turns", []):
                    for c in turn.get("tool_calls", []) or []:
                        if c.get("name") == t.get("expected_tool") and isinstance(c.get("arguments"), dict):
                            args = c["arguments"]
                            gt_args = t["ground_truth_args"]
                            for k, v in gt_args.items():
                                if isinstance(v, (int, float)):
                                    n_arg += 1
                                    av = args.get(k)
                                    if isinstance(av, (int, float)) and abs(av - v) <= 1e-6:
                                        ok += 1
                            break
            out.append({
                "Model": disp, "Category": cat, "Tolerance": "arg 1e-6",
                "Final_answer_pass_pct": round(100 * ok / n_arg, 2) if n_arg else np.nan,
            })
    return pd.DataFrame(out)


# ---------------------------------------------------- 3. call behaviour fingerprint
def behaviour_table():
    out = []
    for key, disp in MODELS.items():
        df = load_runs(key)
        for cat, cdf in df.groupby("category"):
            runs = len(cdf)
            out.append({
                "Model": disp, "Category": cat, "Runs": runs,
                "Runs_with_malformed_call_pct": round(100 * (cdf["malformed_calls"] > 0).mean(), 2),
                "Mean_tool_calls_per_run": round(cdf["n_tool_calls"].mean(), 2),
                "Tool_seq_variants": cdf["used_tools"].nunique(),
                "Latency_std_s": round(cdf["elapsed"].std(), 2),
            })
    return pd.DataFrame(out)


def main():
    stab = stability_table()
    stab.to_csv(OUT / "repetition_stability.csv", index=False)

    tol = tolerance_table()
    tol.to_csv(OUT / "tolerance_tightening.csv", index=False)

    beh = behaviour_table()
    beh.to_csv(OUT / "call_behaviour_fingerprint.csv", index=False)

    print("=== 1. Repetition stability (k=5) ===")
    print(stab.to_string(index=False))
    print("\n=== 2. Tolerance tightening (final-answer pass rate) ===")
    print(tol.to_string(index=False))
    print("\n=== 3. Call behaviour fingerprint ===")
    print(beh.to_string(index=False))

    def df_to_md(df):
        cols = list(df.columns)
        lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
        for _, row in df.iterrows():
            lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |")
        return "\n".join(lines)

    md = ["# Hosted-Model Separation Analysis (zero-cost, log-only)\n",
          "Three discriminators applied to existing k=5 logs; no new runs.\n",
          "## 1. Repetition stability\n", df_to_md(stab), "\n",
          "## 2. Tolerance tightening\n", df_to_md(tol), "\n",
          "## 3. Call behaviour fingerprint\n", df_to_md(beh), "\n",
          "Interpretation guidance: separation appears where the two models differ on "
          "any table above by a margin larger than run-to-run noise.\n"]
    (OUT / "hosted_separation_report.md").write_text("\n".join(str(x) for x in md))
    print(f"\nSaved 3 CSVs + report to {OUT}")


if __name__ == "__main__":
    main()
