"""Audit DeepSeek Macro cross-run inconsistency: 12 tasks flagged in repetition_stability.csv.

For each inconsistent task, dump per-run parsed answers, ground truth, the
r/shock arguments actually passed to bs_price, and classify the error mode.
Output: hosted_separation/deepseek_macro_inconsistency_audit.csv + .md
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
OUT = Path(__file__).parent

TASKS = {t["task_id"]: t for t in json.loads((ROOT / "data/frozen/tasks_full.json").read_text())}


def runs(model, tid):
    return [json.loads(p.read_text()) for p in
            sorted((ROOT / "eval_results" / model).glob(f"{tid}_run*.json"))]


def get_shock_args(d):
    """Extract r (or sigma) values from all bs_price calls in a run."""
    vals = []
    for turn in d.get("turns", []):
        for c in turn.get("tool_calls", []) or []:
            if c.get("name") == "bs_price" and isinstance(c.get("arguments"), dict):
                a = c["arguments"]
                vals.append({k: a.get(k) for k in ("r", "sigma", "S", "K", "T")})
    return vals


def classify(tid, rows):
    """Classify the error mode of the out-of-family runs."""
    task = TASKS[tid]
    prompt = task.get("prompt", "")
    gt = task.get("ground_truth_value")
    gt_args = task.get("ground_truth_args", {})
    gt_r = gt_args.get("r")
    gt_sigma = gt_args.get("sigma")
    majority = None
    bad = []
    for d in rows:
        pa = d.get("parsed_answer")
        if pa is None:
            bad.append((d["run_index"], "no parsed answer"))
            continue
        if majority is None:
            majority = pa
        elif abs(pa - majority) > 1e-3 and pa != majority:
            bad.append((d["run_index"], pa))
    # shock type from prompt
    is_rate = "rate" in prompt.lower() or "basis point" in prompt.lower() or "bp" in prompt
    is_vol = "volatil" in prompt.lower() and not is_rate
    mode = []
    for rid, pa in bad:
        d = rows[rid] if isinstance(rid, int) and rid < len(rows) else None
        # find the run's r values
    return majority, bad, is_rate, is_vol, gt_r, gt_sigma, gt


def main():
    # recompute the inconsistent tasks the same way as the stability script
    rows_out = []
    deep = {}
    for p in (ROOT / "eval_results/deepseek").glob("mac_*_run*.json"):
        d = json.loads(p.read_text())
        deep.setdefault(d["task_id"], []).append(d)
    inconsistent = []
    for tid, ds in sorted(deep.items()):
        vals = [d["parsed_answer"] for d in sorted(ds, key=lambda x: x["run_index"])]
        if len(vals) >= 2:
            uniq = pd.Series([v for v in vals if v is not None]).round(6).nunique()
            if uniq > 1:
                inconsistent.append(tid)

    print(f"Recomputed inconsistent tasks: {len(inconsistent)} -> {inconsistent}")

    detail_rows = []
    for tid in inconsistent:
        ds = sorted(deep[tid], key=lambda x: x["run_index"])
        task = TASKS[tid]
        prompt = task.get("prompt", "")
        gt = task.get("ground_truth_value")
        gt_args = task.get("ground_truth_args", {})
        # which parameter is shocked: compare old/new from prompt keywords
        subcat = next((x for x in ("rate", "vol") if x in str(task.get("category", ""))), "")
        answers = [d.get("parsed_answer") for d in ds]
        # majority answer
        import collections
        counter = collections.Counter(round(a, 6) for a in answers if a is not None)
        majority, n_major = counter.most_common(1)[0]
        # per-run deviation & shock args
        per_run = []
        for d in ds:
            a = d.get("parsed_answer")
            dev = abs(a - gt) if a is not None else None
            args = get_shock_args(d)
            per_run.append({
                "run": d["run_index"], "answer": a, "dev_from_gt": dev,
                "r_values": [x.get("r") for x in args],
                "sigma_values": [x.get("sigma") for x in args],
                "mape": d.get("mape_percent"),
            })
        # classify: majority vs gt
        majority_dev = abs(majority - gt) if majority is not None else None
        minority_runs = [r for r in per_run if r["answer"] is not None and abs(r["answer"] - majority) > 1e-3]
        # error mode hypothesis: compare minority run r values with majority run r values
        mode = ""
        if minority_runs:
            m0 = minority_runs[0]
            maj = next(r for r in per_run if abs((r["answer"] or 0) - majority) <= 1e-3)
            r_diff = [a for a in (m0["r_values"] or []) if a not in (maj["r_values"] or [])]
            s_diff = [a for a in (m0["sigma_values"] or []) if a not in (maj["sigma_values"] or [])]
            if r_diff:
                mode = f"r differs ({r_diff}) vs majority {maj['r_values']}"
            elif s_diff:
                mode = f"sigma differs ({s_diff})"
            else:
                mode = "args match majority; divergence in arithmetic/answer-form"
        detail_rows.append({
            "task_id": tid,
            "prompt_head": prompt[:110].replace("\n", " "),
            "ground_truth": gt,
            "majority_answer": majority,
            "majority_dev": majority_dev,
            "n_minority_runs": len(minority_runs),
            "minority_answers": [r["answer"] for r in minority_runs],
            "minority_run_indices": [r["run"] for r in minority_runs],
            "minority_r_values": [r["r_values"] for r in minority_runs],
            "majority_r_values": maj["r_values"] if minority_runs else None,
            "suspected_mode": mode,
            "all_answers": answers,
        })

    df = pd.DataFrame(detail_rows)
    df.to_csv(OUT / "deepseek_macro_inconsistency_audit.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 60)
    print(df[["task_id", "ground_truth", "majority_answer", "n_minority_runs",
              "minority_answers", "suspected_mode"]].to_string(index=False))


if __name__ == "__main__":
    main()
