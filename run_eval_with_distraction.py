# run_eval_hard.py
"""
Run the HARD distractor sub-suite for hosted models.
Reuses run_eval.run_single for the actual agent loop.
"""
import argparse
import json
import os
import time
import getpass
from concurrent.futures import ThreadPoolExecutor, as_completed

from run_eval import MODEL_CONFIGS, run_single

HOSTED_MODELS = ["deepseek", "doubao"]
BASE_OUT = "eval_results/hosted_model_performance_with_distraction"
TASKS_PATH = "data/frozen/tasks_distractor.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", nargs="?", choices=HOSTED_MODELS)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    if not args.model:
        print("Select hosted model:")
        for i, m in enumerate(HOSTED_MODELS, 1):
            print(f"  {i}. {m}")
        while True:
            try:
                args.model = HOSTED_MODELS[int(input("Choice: ")) - 1]
                break
            except (ValueError, IndexError):
                print("Invalid.")

    if not os.path.exists(TASKS_PATH):
        print(f"Error: {TASKS_PATH} missing. Run generate_distractor_tasks_hard.py first.")
        return

    cfg = MODEL_CONFIGS[args.model].copy()
    if cfg.get("api_key_env"):
        api_key = os.environ.get(cfg["api_key_env"])
        if not api_key:
            api_key = getpass.getpass(f"Enter {args.model.upper()} API Key: ")
            if not api_key:
                raise ValueError("API Key required.")
        cfg["api_key"] = api_key
    else:
        cfg["api_key"] = "ollama"

    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    output_dir = os.path.join(BASE_OUT, args.model)
    os.makedirs(output_dir, exist_ok=True)
    jobs = [(task, r) for task in tasks for r in range(args.k)]

    print("=" * 70)
    print(f"Hard distractor sub-suite")
    print(f"  Model:       {cfg['model']}")
    print(f"  Tasks:       {len(tasks)}")
    print(f"  Runs/task:   {args.k}")
    print(f"  Total calls: {len(jobs)}")
    print(f"  Output:      {output_dir}")
    print("=" * 70)

    t0 = time.time()
    counts = {"ok": 0, "failed": 0, "skipped": 0}
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futures = {ex.submit(run_single, cfg, t, r, output_dir, not args.quiet): (t["task_id"], r)
                   for t, r in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                status, _, _ = fut.result()
                counts[status] += 1
            except Exception as e:
                counts["failed"] += 1
                if not args.quiet:
                    print(f"  !! worker error: {e}")
            if i % 25 == 0 or i == len(jobs):
                el = time.time() - t0
                rate = i / el if el else 0
                eta = (len(jobs) - i) / rate if rate else 0
                print(f"--- {i}/{len(jobs)} | ok={counts['ok']} failed={counts['failed']} "
                      f"skipped={counts['skipped']} | {el:.0f}s | ETA={eta:.0f}s ---")

    print("=" * 70)
    print(f"Done in {time.time() - t0:.1f}s")
    print(f"  ok={counts['ok']}  failed={counts['failed']}  skipped={counts['skipped']}")
    print(f"Results: {output_dir}")


if __name__ == "__main__":
    main()